"""Shared discovery contract. Framework probes live in adapters."""

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Observation:
    capability: str
    path: str
    confidence: str


@dataclass(frozen=True)
class Discovery:
    framework: str
    status: str
    observations: tuple[Observation, ...]
    warnings: tuple[str, ...]
    schema_version: str = "1.0"


class DiscoveryAdapter(Protocol):
    def discover(self, root: Path) -> Discovery:
        """Return local evidence without writing to or executing the checkout."""
