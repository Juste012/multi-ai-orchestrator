"""Credentials.

On Muse: the bundled helper returns a surrogate (hsurr:*); the runtime swaps it
for the real key only on approved egress. This code never sees the key.
Outside Muse: falls back to environment variables.
"""
import os
import sys
import urllib.parse

from .errors import AuthError

HELPER_PATH = "/opt/hatch/skills/skill-creator/bin"
ENV_VARS = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
}


def _helper():
    if not os.path.isfile(os.path.join(HELPER_PATH, "dynamic_credentials.py")):
        return None
    if HELPER_PATH not in sys.path:
        sys.path.insert(0, HELPER_PATH)
    import dynamic_credentials  # provided by the Muse runtime
    return dynamic_credentials


def secret_for(provider: str, url: str, host: str) -> str:
    """Return the value to put in the auth header for `url`."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != host:
        raise AuthError(f"refusing to authenticate a request to {parsed.hostname}")
    helper = _helper()
    if helper:
        try:
            helper.ensure_allowed_url(url, allowed_hosts=(host,))
            return helper.dynamic_credential_entry(f"custom.{provider}")["surrogate"]
        except (helper.DynamicCredentialError, KeyError) as exc:
            raise AuthError(
                f"{provider} not connected: collect the API key with "
                f"credentials.request_api_access as custom.{provider} (host {host})"
            ) from exc
    value = os.environ.get(ENV_VARS[provider], "").strip()
    if not value:
        raise AuthError(f"missing API key: set {ENV_VARS[provider]}")
    return value


def is_muse() -> bool:
    return os.path.isfile(os.path.join(HELPER_PATH, "dynamic_credentials.py"))
