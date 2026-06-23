from __future__ import annotations

import subprocess
from pathlib import Path

from app.utils.external_tools import find_tool


class VTracerRunner:
    def __init__(self, executable: Path | None = None) -> None:
        self.executable = find_tool("vtracer", executable)

    @property
    def available(self) -> bool:
        return self.executable is not None

    def trace(
        self,
        image_path: Path,
        svg_path: Path,
        *,
        filter_speckle: int = 4,
        corner_threshold: int = 60,
        segment_length: float = 4.0,
        splice_threshold: int = 45,
        path_precision: int = 8,
    ) -> Path:
        if not self.executable:
            raise FileNotFoundError(
                "vtracer was not found. Install it and add vtracer.exe to PATH."
            )
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            str(self.executable),
            "--input",
            str(image_path),
            "--output",
            str(svg_path),
            "--colormode",
            "color",
            "--hierarchical",
            "stacked",
            "--mode",
            "spline",
            "--filter_speckle",
            str(max(0, int(filter_speckle))),
            "--corner_threshold",
            str(max(0, int(corner_threshold))),
            "--segment_length",
            str(max(0.0, float(segment_length))),
            "--splice_threshold",
            str(max(0, int(splice_threshold))),
            "--path_precision",
            str(max(1, int(path_precision))),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=str(svg_path.parent),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=180,
        )
        if completed.returncode != 0 or not svg_path.exists():
            detail = completed.stderr.strip() or completed.stdout.strip()
            raise RuntimeError(f"vtracer failed: {detail or 'no SVG was produced'}")
        return svg_path
