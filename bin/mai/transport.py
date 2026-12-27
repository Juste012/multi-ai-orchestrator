import json
import re
import socket
import time
import urllib.error
import urllib.request

from .errors import OrchestratorError

RETRYABLE = {429, 500, 502, 503, 504, 529}
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-*]{6,}|AIza[A-Za-z0-9_\-]{10,}|hsurr:\S+)")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: the auth header must not travel elsewhere."""
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def redact(text: str) -> str:
    return SECRET_RE.sub("[redacted]", text)


def request_json(url, headers, body=None, timeout=90, retries=2, sleep=time.sleep) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "muse-multi-ai/0.1", **headers}
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers,
                                     method="GET" if data is None else "POST")
        try:
            with _OPENER.open(req, timeout=timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code in RETRYABLE and attempt < retries:
                sleep(2 ** attempt)
                continue
            detail = redact(exc.read().decode("utf-8", "replace"))[:300]
            kind = "auth" if exc.code in (401, 403) else "quota" if exc.code == 429 else "http"
            raise OrchestratorError(f"HTTP {exc.code}: {detail}", kind) from None
        except (socket.timeout, TimeoutError):
            # Not retried: the provider may already be billing the first call.
            raise OrchestratorError(f"no answer within {timeout}s", "timeout") from None
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, (socket.timeout, TimeoutError)):
                raise OrchestratorError(f"no answer within {timeout}s", "timeout") from None
            if attempt < retries:
                sleep(2 ** attempt)
                continue
            raise OrchestratorError(f"network error: {exc.reason}", "network") from None
        try:
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                raise ValueError
            return parsed
        except ValueError:
            raise OrchestratorError("response is not valid JSON", "bad_response") from None
    raise OrchestratorError("retries exhausted", "network")
