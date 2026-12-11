"""Development-only gate. Never reuse this token as a user identity."""
import secrets
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DevGate:
    token: str = field(default="", repr=False)
    enabled: bool = False

    def permits(self, authorization: str | None) -> bool:
        if not self.enabled or len(self.token) < 32 or authorization is None:
            return False
        scheme, separator, supplied = authorization.partition(" ")
        return (
            bool(separator)
            and scheme.lower() == "bearer"
            and secrets.compare_digest(supplied.encode(), self.token.encode())
        )
