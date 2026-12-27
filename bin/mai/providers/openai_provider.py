from .base import Provider, Reply


class OpenAIProvider(Provider):
    name = "openai"
    host = "api.openai.com"
    base = "https://api.openai.com/v1"
    supports = frozenset({"text", "image"})
    token_field = "max_completion_tokens"

    def build(self, model, messages, system, max_tokens, attachments):
        msgs = [dict(m) for m in messages]
        if attachments:
            parts = [{"type": "text", "text": msgs[-1]["content"]}]
            parts += [{"type": "image_url", "image_url": {
                "url": f"data:{a['mime']};base64,{a['data']}"}} for a in attachments]
            msgs[-1]["content"] = parts
        if system:
            msgs.insert(0, {"role": "system", "content": system})
        return f"{self.base}/chat/completions", {
            "model": model, "messages": msgs, self.token_field: max_tokens}

    def parse(self, data):
        choice = data["choices"][0]
        usage = data.get("usage") or {}
        return Reply(choice["message"]["content"], usage.get("prompt_tokens"),
                     usage.get("completion_tokens"), choice.get("finish_reason") == "length")

    def list_models(self):
        return sorted(m["id"] for m in self.call(f"{self.base}/models")["data"])
