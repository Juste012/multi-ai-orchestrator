#!/usr/bin/env python3
"""Muse entry point: prints one JSON object on stdout."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from mai import config, context, router  # noqa: E402
from mai.engine import Engine  # noqa: E402
from mai.errors import ConfigError, OrchestratorError  # noqa: E402
from mai.providers import REGISTRY  # noqa: E402

NAMES = sorted(REGISTRY)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="orchestrator")
    sub = root.add_subparsers(dest="command", required=True)

    def command(name, prompt=True):
        p = sub.add_parser(name)
        if prompt:
            p.add_argument("--prompt-file", required=True, help="UTF-8 file, or - for stdin")
            p.add_argument("--file", action="append", default=[], help="attachment (repeatable)")
        return p

    p = command("ask")
    p.add_argument("--provider", required=True, choices=NAMES)
    p.add_argument("--conversation")
    p = command("auto")
    p.add_argument("--task", choices=["code", "reasoning", "writing", "summary", "translation", "general"])
    p.add_argument("--conversation")
    p = command("parallel")
    p.add_argument("--providers", nargs="+", choices=NAMES, default=[])
    p = command("chain")
    p.add_argument("--step", action="append", required=True, help="provider:instruction")
    p = command("consensus")
    p.add_argument("--providers", nargs="+", choices=NAMES, default=[])
    p.add_argument("--synthesizer", choices=NAMES)
    p = command("review")
    p.add_argument("--reviewer", required=True, choices=NAMES)
    p.add_argument("--author", choices=NAMES)
    p.add_argument("--answer-file")
    p = command("models", False)
    p.add_argument("provider", choices=NAMES)
    p = command("set-model", False)
    p.add_argument("provider", choices=NAMES)
    p.add_argument("model")
    for name in ("enable", "disable"):
        command(name, False).add_argument("provider", choices=NAMES)
    command("status", False)
    p = command("history", False)
    p.add_argument("action", choices=["list", "clear", "on", "off"])
    p.add_argument("--conversation")
    p.add_argument("--yes", action="store_true", help="confirm deletion")
    return root


def read(path: str) -> str:
    try:
        text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise OrchestratorError(f"cannot read {path}: {type(exc).__name__}", "file") from None
    if not text.strip():
        raise OrchestratorError("the prompt is empty", "usage")
    return text


def parse_steps(values):
    steps = []
    for value in values:
        name, sep, instruction = value.partition(":")
        if not sep or name not in REGISTRY or not instruction.strip():
            raise ConfigError(f"invalid --step '{value}', expected provider:instruction")
        steps.append((name, instruction.strip()))
    return steps


def run(args, engine: Engine) -> dict:
    cfg = engine.cfg
    cmd = args.command
    if cmd == "status":
        return {"providers": cfg["providers"], "ready": router.available(cfg),
                "history_enabled": cfg["history"]["enabled"], "config": str(config.config_path())}
    if cmd == "models":
        return {"provider": args.provider, "models": engine.providers[args.provider].list_models()}
    if cmd == "set-model":
        cfg["providers"][args.provider]["model"] = args.model
        config.save(cfg)
        return {"provider": args.provider, "model": args.model}
    if cmd in ("enable", "disable"):
        cfg["providers"][args.provider]["enabled"] = cmd == "enable"
        config.save(cfg)
        return {"provider": args.provider, "enabled": cmd == "enable"}
    if cmd == "history":
        if args.action == "list":
            return {"conversations": context.list_ids()}
        if args.action == "clear":
            if not args.yes:
                raise OrchestratorError("deletion needs --yes after the user confirms", "confirm")
            return {"deleted": context.clear(args.conversation)}
        cfg["history"]["enabled"] = args.action == "on"
        config.save(cfg)
        return {"history_enabled": cfg["history"]["enabled"]}

    prompt = read(args.prompt_file)
    if cmd == "ask":
        out = engine.chat(args.provider, prompt, args.file, args.conversation)
    elif cmd == "auto":
        out = engine.auto(prompt, args.task, args.file, args.conversation)
    elif cmd == "parallel":
        out = {"answers": engine.parallel(args.providers, prompt, args.file)}
    elif cmd == "chain":
        out = engine.chain(parse_steps(args.step), prompt, args.file)
    elif cmd == "consensus":
        out = engine.consensus(args.providers, prompt, args.file, args.synthesizer)
    else:
        answer = read(args.answer_file) if args.answer_file else None
        out = engine.review(args.reviewer, prompt, args.author, answer, args.file)
    return {"mode": cmd, **out}


def succeeded(out: dict) -> bool:
    if "ok" in out:
        return out["ok"]
    if out.get("mode") == "parallel":
        return any(a["ok"] for a in out["answers"])
    if out.get("mode") == "chain":
        return out["final"] is not None
    if out.get("mode") == "consensus":
        return bool(out["synthesis"] and out["synthesis"]["ok"])
    if out.get("mode") == "review":
        return bool(out["review"] and out["review"]["ok"])
    return True


def main(argv=None) -> int:
    args = parser().parse_args(argv)
    try:
        out = run(args, Engine(config.load()))
        code = 0 if succeeded(out) else 1
    except OrchestratorError as exc:
        out, code = {"error": {"kind": exc.kind, "message": str(exc)}}, 2
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
