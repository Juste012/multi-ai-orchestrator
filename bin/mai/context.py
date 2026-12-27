"""Local conversation history: one JSON file per conversation id."""
import json
import os
import re

from . import config
from .errors import OrchestratorError


def _path(cid: str):
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,64}", cid):
        raise OrchestratorError("conversation id: letters, digits, - and _ only", "context")
    return config.data_dir() / "history" / f"{cid}.json"


def load(cid: str) -> dict:
    path = _path(cid)
    if not path.exists():
        return {"summary": "", "messages": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {"summary": str(data["summary"]), "messages": list(data["messages"])}
    except (ValueError, KeyError, TypeError, OSError):
        raise OrchestratorError(f"history file is damaged: {path.name}", "context") from None


def save(cid: str, state: dict) -> None:
    path = _path(cid)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False)
    os.replace(tmp, path)


def size(state: dict) -> int:
    return len(state["summary"]) + sum(len(m["content"]) for m in state["messages"])


def compact(state: dict, settings: dict, summarize) -> dict:
    """Summarize older turns; if that fails, drop them (and stay under the limit)."""
    limit, keep = settings["max_chars"], settings["keep_recent_messages"]
    if size(state) <= limit:
        return state
    keep -= keep % 2
    older = state["messages"][:-keep] if keep else state["messages"]
    recent = state["messages"][-keep:] if keep else []
    if older:
        transcript = state["summary"] + "\n" + "\n".join(f"{m['role']}: {m['content']}" for m in older)
        try:
            state = {"summary": summarize(transcript[-limit:])[:limit // 2], "messages": recent}
        except OrchestratorError:
            state = {"summary": state["summary"], "messages": recent}
    while size(state) > limit and len(state["messages"]) >= 2:
        state["messages"] = state["messages"][2:]
    state["summary"] = state["summary"][:limit]
    return state


def list_ids() -> list[str]:
    return sorted(p.stem for p in (config.data_dir() / "history").glob("*.json"))


def clear(cid: str | None) -> int:
    ids = [cid] if cid else list_ids()
    count = 0
    for item in ids:
        path = _path(item)
        if path.exists():
            path.unlink()
            count += 1
    return count
