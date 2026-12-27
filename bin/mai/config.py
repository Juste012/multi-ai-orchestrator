import copy
import json
import os
from pathlib import Path

from .errors import ConfigError

PROVIDER_NAMES = ("openai", "anthropic", "gemini", "deepseek")
SKILL_DIR = Path(__file__).resolve().parents[2]

DEFAULTS = {
    "providers": {n: {"enabled": True, "model": "", "price_input_per_mtok": None,
                      "price_output_per_mtok": None} for n in PROVIDER_NAMES},
    # Preference order per task. Not a quality ranking: edit it as you like.
    "routing": {
        "code": ["anthropic", "openai", "deepseek", "gemini"],
        "reasoning": ["openai", "deepseek", "anthropic", "gemini"],
        "writing": ["anthropic", "openai", "gemini", "deepseek"],
        "summary": ["gemini", "anthropic", "openai", "deepseek"],
        "translation": ["openai", "gemini", "anthropic", "deepseek"],
        "general": ["openai", "anthropic", "gemini", "deepseek"],
    },
    "timeout_seconds": 90,
    "max_retries": 2,
    "max_output_tokens": 2048,
    "max_cost_usd_per_request": None,
    "history": {"enabled": True, "max_chars": 40000, "keep_recent_messages": 6},
}


def data_dir() -> Path:
    """Kept outside the skill folder so updates never erase user data."""
    return Path(os.environ.get("MAI_DATA_DIR", "~/workspace/multi-ai-data")).expanduser()


def config_path() -> Path:
    return data_dir() / "config.json"


def _merge(base: dict, extra: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load(path: Path | None = None) -> dict:
    path = path or config_path()
    if not path.exists():
        return copy.deepcopy(DEFAULTS)
    try:
        user = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(user, dict):
            raise ValueError("top level must be an object")
    except (ValueError, OSError) as exc:
        raise ConfigError(f"invalid config {path}: {exc}") from exc
    return _merge(DEFAULTS, user)


def save(cfg: dict, path: Path | None = None) -> Path:
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return path
