import os
from dataclasses import dataclass, field

from redai.auth import DevGate


@dataclass(frozen=True)
class Settings:
    gate: DevGate = field(default_factory=DevGate, repr=False)
    database_url: str = field(default="", repr=False)
    redis_url: str = field(default="", repr=False)
    identity_origin: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            gate=DevGate(
                token=os.getenv("REDAI_DEV_MCP_TOKEN", ""),
                enabled=os.getenv("REDAI_DEV_MCP_ENABLED", "") == "true",
            ),
            database_url=os.getenv("DATABASE_URL", ""),
            redis_url=os.getenv("REDIS_URL", ""),
            identity_origin=os.getenv("REDAI_IDENTITY_ORIGIN", ""),
        )
