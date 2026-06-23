from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AppSettings:
    project_root: Path
    inkscape_path: Path | None = None
    potrace_path: Path | None = None
    vtracer_path: Path | None = None

    @classmethod
    def default(cls) -> "AppSettings":
        return cls(project_root=Path.home() / "Vectorator Projects")
