import re
import unicodedata

from .errors import ConfigError

# Order matters: the first match wins.
KEYWORDS = {
    "translation": r"\b(tradui\w*|traduction|translat\w*)\b",
    "code": r"\b(code|bug|debug\w*|python|javascript|fonction|script|sql|api|refactor\w*|compil\w*)\b",
    "summary": r"\b(resum\w*|synthes\w*|summar\w*|tl;?dr)\b",
    "reasoning": r"\b(math\w*|calcul\w*|equation|prouv\w*|demontr\w*|raisonn\w*|logique|proof)\b",
    "writing": r"\b(redig\w*|ecri\w*|histoire|poeme|article|slogan|write|story|creati\w*)\b",
}


def classify(prompt: str) -> str:
    plain = unicodedata.normalize("NFKD", prompt.lower()).encode("ascii", "ignore").decode()
    for task, pattern in KEYWORDS.items():
        if re.search(pattern, plain):
            return task
    return "general"


def available(cfg: dict) -> list[str]:
    return [n for n, p in cfg["providers"].items() if p["enabled"] and p["model"]]


def pick(task: str, cfg: dict) -> str:
    ready = available(cfg)
    for name in cfg["routing"].get(task, []) + cfg["routing"]["general"]:
        if name in ready:
            return name
    if ready:
        return ready[0]
    raise ConfigError("no provider ready: enable one and set its model (set-model)")
