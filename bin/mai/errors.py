class OrchestratorError(Exception):
    """Base error. `kind` is stable and machine readable."""
    kind = "error"

    def __init__(self, message: str, kind: str | None = None):
        super().__init__(message)
        if kind:
            self.kind = kind


class ConfigError(OrchestratorError):
    kind = "config"


class AuthError(OrchestratorError):
    kind = "auth"
