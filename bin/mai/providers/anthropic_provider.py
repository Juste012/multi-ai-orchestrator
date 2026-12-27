from .base import Provider, Reply


class AnthropicProvider(Provider):
    name = "anthropic"
    host = "api.anthropic.com"
    base = "https://api.anthropic.com/v1"
    supports = frozenset({"text", "image", "pdf"})

    def headers(self, secret):
        return {"x-api-key": secret, "anthropic-version": "2023-06-01"}

    def build(self, model, messages, system, max_tokens, attachments):
        msgs = [dict(m) for m in messages]
        if attachments:
            blocks = [{"type": "document" if a["type"] == "pdf" else "image",
                       "source": {"type": "base64", "media_type": a["mime"], "data": a["data"]}}
                      for a in attachments]
            msgs[-1]["content"] = blocks + [{"type": "text", "text": msgs[-1]["content"]}]
        body = {"model": model, "max_tokens": max_tokens, "messages": msgs}
        if system:
            body["system"] = system
        return f"{self.base}/messages", body

    def parse(self, data):
        text = "".join(b["text"] for b in data["content"] if b.get("type") == "text")
        usage = data.get("usage") or {}
        return Reply(text, usage.get("input_tokens"), usage.get("output_tokens"),
                     data.get("stop_reason") == "max_tokens")

    def list_models(self):
        return sorted(m["id"] for m in self.call(f"{self.base}/models?limit=1000")["data"])
