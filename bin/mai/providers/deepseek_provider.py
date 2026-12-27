from .openai_provider import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    """OpenAI-compatible API, text only."""
    name = "deepseek"
    host = "api.deepseek.com"
    base = "https://api.deepseek.com"
    supports = frozenset({"text"})
    token_field = "max_tokens"
