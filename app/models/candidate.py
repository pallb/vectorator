from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class Candidate:
    candidate_id: str
    workflow: str
    label: str
    parameters: dict[str, Any]
    intermediate_png: Path
    svg_path: Path | None = None
    preview_image: Path | None = None
    error: str | None = None

    @property
    def is_vectorized(self) -> bool:
        return self.svg_path is not None and self.svg_path.exists()

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        for key in ("intermediate_png", "svg_path", "preview_image"):
            if data[key] is not None:
                data[key] = str(data[key])
        return data


@dataclass(slots=True)
class CandidatePreset:
    workflow: str
    label: str
    parameters: dict[str, Any] = field(default_factory=dict)
