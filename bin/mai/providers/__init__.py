from .anthropic_provider import AnthropicProvider
from .deepseek_provider import DeepSeekProvider
from .gemini_provider import GeminiProvider
from .openai_provider import OpenAIProvider

REGISTRY = {c.name: c for c in (OpenAIProvider, AnthropicProvider,
                                GeminiProvider, DeepSeekProvider)}
