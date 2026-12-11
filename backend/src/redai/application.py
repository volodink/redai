"""Transport-independent foundation use cases."""
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class FoundationInfo:
    name: str = "RedAI"
    stage: Literal["foundation"] = "foundation"
    product_data_available: bool = False


def foundation_info() -> FoundationInfo:
    return FoundationInfo()
