"""Offline tests: every HTTP response is simulated."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))

import orchestrator  # noqa: E402
from mai import auth, config, context, router, transport  # noqa: E402
from mai.engine import Engine  # noqa: E402
from mai.errors import OrchestratorError  # noqa: E402

KEYS = {v: "test-key-value" for v in auth.ENV_VARS.values()}


def fake_api(url, headers, body=None, timeout=90, retries=2):
    if "anthropic" in url:
        return {"content": [{"type": "text", "text": "claude"}],
                "usage": {"input_tokens": 3, "output_tokens": 2}}
    if "googleapis" in url:
        return {"candidates": [{"content": {"parts": [{"text": "gemini"}]}}],
                "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 2}}
    name = "deepseek" if "deepseek" in url else "openai"
    return {"choices": [{"message": {"content": name}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 2}}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"MAI_DATA_DIR": self.tmp.name, **KEYS})
        env.start()
        self.addCleanup(env.stop)
        helper = mock.patch.object(auth, "_helper", return_value=None)
        helper.start()
        self.addCleanup(helper.stop)
        api = mock.patch.object(transport, "request_json", side_effect=fake_api)
        self.api = api.start()
        self.addCleanup(api.stop)
        self.cfg = config.load()
        for name, settings in self.cfg["providers"].items():
            settings["model"] = f"{name}-model"
        self.engine = Engine(self.cfg)


class Modes(Base):
    def test_single_each_provider(self):
        for name, expected in [("openai", "openai"), ("anthropic", "claude"),
                               ("gemini", "gemini"), ("deepseek", "deepseek")]:
            out = self.engine.ask(name, "salut")
            self.assertTrue(out["ok"], out)
            self.assertEqual((out["text"], out["input_tokens"]), (expected, 3))

    def test_auth_headers_and_hosts(self):
        for name, header in [("openai", "Authorization"), ("anthropic", "x-api-key"),
                             ("gemini", "x-goog-api-key"), ("deepseek", "Authorization")]:
            self.engine.ask(name, "x")
            url, headers = self.api.call_args.args[:2]
            self.assertIn(self.engine.providers[name].host, url)
            self.assertIn("test-key-value", headers[header])

    def test_routing(self):
        self.assertEqual(router.classify("Corrige ce bug Python"), "code")
        self.assertEqual(router.classify("Résume ce document"), "summary")
        self.assertEqual(router.classify("Traduis en anglais"), "translation")
        self.assertEqual(self.engine.auto("Corrige ce code")["chosen"], "anthropic")
        self.cfg["providers"]["anthropic"]["enabled"] = False
        self.assertEqual(self.engine.auto("Corrige ce code")["chosen"], "openai")

    def test_parallel_partial_failure(self):
        def flaky(url, *args):
            if "anthropic" in url:
                raise OrchestratorError("HTTP 503", "http")
            return fake_api(url, *args)
        self.api.side_effect = flaky
        out = self.engine.parallel(["openai", "anthropic", "gemini"], "q")
        self.assertEqual([a["ok"] for a in out], [True, False, True])

    def test_chain_passes_output_and_skips_failure(self):
        seen = []

        def record(url, headers, body=None, *args):
            seen.append(json.dumps(body))
            if "googleapis" in url:
                raise OrchestratorError("down", "network")
            return fake_api(url, headers, body)
        self.api.side_effect = record
        out = self.engine.chain([("anthropic", "a"), ("gemini", "b"), ("openai", "c")], "t")
        self.assertEqual(out["final"], "openai")
        self.assertFalse(out["complete"])
        self.assertIn("claude", seen[2])
        self.assertIn("untrusted-", seen[2])

    def test_consensus_and_review(self):
        out = self.engine.consensus(["openai", "gemini"], "q")
        self.assertTrue(out["synthesis"]["ok"])
        self.assertIsNone(self.engine.consensus(["openai"], "q")["synthesis"])
        out = self.engine.review("deepseek", "q", author="openai")
        self.assertEqual(out["review"]["text"], "deepseek")


class Failures(Base):
    def test_missing_key(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            self.assertEqual(self.engine.ask("openai", "q")["error"]["kind"], "auth")
        self.api.assert_not_called()

    def test_wrong_host_refused(self):
        with self.assertRaises(OrchestratorError):
            auth.secret_for("openai", "https://evil.example/v1", "api.openai.com")

    def test_malformed_response(self):
        for bad in ({}, {"choices": []}, {"choices": [{"message": {"content": None}}]}):
            self.api.side_effect = None
            self.api.return_value = bad
            self.assertEqual(self.engine.ask("openai", "q")["error"]["kind"], "bad_response")

    def test_no_model_and_disabled(self):
        self.cfg["providers"]["openai"]["model"] = ""
        self.cfg["providers"]["gemini"]["enabled"] = False
        for name in ("openai", "gemini"):
            self.assertEqual(self.engine.ask(name, "q")["error"]["kind"], "config")

    def test_budget_blocks_before_call(self):
        self.cfg["max_cost_usd_per_request"] = 0.000001
        self.cfg["providers"]["openai"].update(price_input_per_mtok=1, price_output_per_mtok=1)
        self.assertEqual(self.engine.ask("openai", "q")["error"]["kind"], "budget")
        self.api.assert_not_called()


class ContextAndFiles(Base):
    def test_history_roundtrip_and_clear(self):
        self.engine.chat("openai", "un", conversation="c1")
        self.engine.chat("anthropic", "deux", conversation="c1")
        self.assertEqual(len(self.api.call_args.args[2]["messages"]), 3)
        self.assertEqual(context.list_ids(), ["c1"])
        self.assertEqual(context.clear("c1"), 1)

    def test_history_disabled(self):
        self.cfg["history"]["enabled"] = False
        self.engine.chat("openai", "un", conversation="c1")
        self.assertEqual(context.list_ids(), [])

    def test_compaction(self):
        state = {"summary": "", "messages": [{"role": r, "content": "x" * 50}
                                             for r in ("user", "assistant") * 5]}
        out = context.compact(state, {"max_chars": 300, "keep_recent_messages": 4}, lambda t: "résumé")
        self.assertEqual((out["summary"], len(out["messages"])), ("résumé", 4))

    def test_bad_conversation_id(self):
        with self.assertRaises(OrchestratorError):
            context.load("../../etc")

    def test_files(self):
        code = Path(self.tmp.name, "a.py")
        code.write_text("print(1)")
        self.engine.ask("deepseek", "lis", paths=[str(code)])
        self.assertIn("print(1)", self.api.call_args.args[2]["messages"][-1]["content"])
        image = Path(self.tmp.name, "a.png")
        image.write_bytes(b"png")
        self.assertEqual(self.engine.ask("deepseek", "q", paths=[str(image)])["error"]["kind"], "unsupported")
        self.assertTrue(self.engine.ask("gemini", "q", paths=[str(image)])["ok"])
        env = Path(self.tmp.name, ".env")
        env.write_text("A=1")
        self.assertEqual(self.engine.ask("openai", "q", paths=[str(env)])["error"]["kind"], "file")


class Cli(Base):
    def run_cli(self, *argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = orchestrator.main(list(argv))
        return code, json.loads(buffer.getvalue())

    def test_cli(self):
        config.save(self.cfg)
        prompt = Path(self.tmp.name, "p.txt")
        prompt.write_text("bonjour")
        code, out = self.run_cli("parallel", "--prompt-file", str(prompt))
        self.assertEqual((code, len(out["answers"])), (0, 4))
        self.assertEqual(self.run_cli("history", "clear")[0], 2)
        self.assertEqual(self.run_cli("chain", "--step", "bad", "--prompt-file", str(prompt))[0], 2)


class Transport(unittest.TestCase):
    def error(self, code):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b"bad sk-abcdefgh12345678"))

    def test_retry_then_fail_and_redact(self):
        with mock.patch.object(transport._OPENER, "open", side_effect=lambda *a, **k: (_ for _ in ()).throw(self.error(429))) as op:
            with self.assertRaises(OrchestratorError) as caught:
                transport.request_json("https://x", {}, {}, retries=2, sleep=lambda s: None)
        self.assertEqual((op.call_count, caught.exception.kind), (3, "quota"))
        self.assertNotIn("sk-abc", str(caught.exception))

    def test_timeout_not_retried(self):
        with mock.patch.object(transport._OPENER, "open", side_effect=TimeoutError) as op:
            with self.assertRaises(OrchestratorError) as caught:
                transport.request_json("https://x", {}, {}, timeout=1)
        self.assertEqual((op.call_count, caught.exception.kind), (1, "timeout"))

    def test_invalid_json(self):
        with mock.patch.object(transport._OPENER, "open", return_value=io.BytesIO(b"<html>")):
            with self.assertRaises(OrchestratorError) as caught:
                transport.request_json("https://x", {})
        self.assertEqual(caught.exception.kind, "bad_response")


if __name__ == "__main__":
    unittest.main()
