import abc
from dataclasses import dataclass

from .. import auth, transport
from ..errors import OrchestratorError


@dataclass
class Reply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    truncated: bool = False


class Provider(abc.ABC):
    """To add a provider: subclass, implement the 3 methods, register it."""
    name = ""
    host = ""
    supports = frozenset({"text"})   # text, image, pdf

    def __init__(self, timeout=90, retries=2):
        self.timeout, self.retries = timeout, retries

    def headers(self, secret: str) -> dict:
        return {"Authorization": f"Bearer {secret}"}

    def call(self, url: str, body: dict | None = None) -> dict:
        secret = auth.secret_for(self.name, url, self.host)
        return transport.request_json(url, self.headers(secret), body,
                                      self.timeout, self.retries)

    def chat(self, model, messages, system, max_tokens, attachments=()) -> Reply:
        for item in attachments:
            if item["type"] not in self.supports:
                raise OrchestratorError(
                    f"{self.name} does not accept {item['type']} files here", "unsupported")
        url, body = self.build(model, messages, system, max_tokens, list(attachments))
        data = self.call(url, body)
        try:
            reply = self.parse(data)
        except (KeyError, IndexError, TypeError, AttributeError):
            raise OrchestratorError("unexpected response format", "bad_response") from None
        if not isinstance(reply.text, str) or not reply.text.strip():
            raise OrchestratorError("empty answer (filtered, or token limit too low)",
                                    "bad_response")
        return reply

    @abc.abstractmethod
    def build(self, model, messages, system, max_tokens, attachments) -> tuple[str, dict]: ...

    @abc.abstractmethod
    def parse(self, data: dict) -> Reply: ...

    @abc.abstractmethod
    def list_models(self) -> list[str]: ...
