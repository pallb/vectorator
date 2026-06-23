from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class AICleanupProvider(ABC):
    """Plug-in boundary for future local background and mask models."""

    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    @property
    def available(self) -> bool:
        return False

    @abstractmethod
    def process(self, source: Path, destination: Path, **options: object) -> Path:
        raise NotImplementedError


class DisabledAICleanupProvider(AICleanupProvider):
    @property
    def name(self) -> str:
        return "None"

    def process(self, source: Path, destination: Path, **options: object) -> Path:
        raise RuntimeError("AI cleanup is not enabled in this MVP.")
