import re
import urllib.parse

from ..errors import ConfigError
from .base import Provider, Reply


class GeminiProvider(Provider):
    name = "gemini"
    host = "generativelanguage.googleapis.com"
    base = "https://generativelanguage.googleapis.com/v1beta"
    supports = frozenset({"text", "image", "pdf"})

    def headers(self, secret):
        return {"x-goog-api-key": secret}

    def build(self, model, messages, system, max_tokens, attachments):
        model = model.removeprefix("models/")
        if not re.fullmatch(r"[A-Za-z0-9._\-]+", model):
            raise ConfigError("invalid Gemini model name")
        contents = [{"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["content"]}]} for m in messages]
        contents[-1]["parts"] += [{"inline_data": {"mime_type": a["mime"], "data": a["data"]}}
                                  for a in attachments]
        body = {"contents": contents, "generationConfig": {"maxOutputTokens": max_tokens}}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        return f"{self.base}/models/{urllib.parse.quote(model)}:generateContent", body

    def parse(self, data):
        candidate = data["candidates"][0]
        text = "".join(p.get("text", "") for p in candidate["content"]["parts"]
                       if not p.get("thought"))
        usage = data.get("usageMetadata") or {}
        out = usage.get("candidatesTokenCount")
        if out is not None:
            out += usage.get("thoughtsTokenCount", 0)
        return Reply(text, usage.get("promptTokenCount"), out,
                     candidate.get("finishReason") == "MAX_TOKENS")

    def list_models(self):
        data = self.call(f"{self.base}/models?pageSize=1000")
        return sorted(m["name"].removeprefix("models/") for m in data["models"]
                      if "generateContent" in m.get("supportedGenerationMethods", []))
