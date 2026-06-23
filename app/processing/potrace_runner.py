from __future__ import annotations

import subprocess
from pathlib import Path

from app.utils.external_tools import find_tool


class PotraceRunner:
    def __init__(self, executable: Path | None = None) -> None:
        self.executable = find_tool("potrace", executable)

    @property
    def available(self) -> bool:
        return self.executable is not None

    def trace(
        self,
        bitmap_path: Path,
        svg_path: Path,
        *,
        despeckle: int = 2,
        corner_threshold: float = 1.0,
        curve_tolerance: float = 0.2,
    ) -> Path:
        if not self.executable:
            raise FileNotFoundError(
                "Potrace was not found. Install Potrace and add potrace.exe to PATH."
            )
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            str(self.executable),
            str(bitmap_path),
            "--svg",
            "--output",
            str(svg_path),
            "--turdsize",
            str(max(0, int(despeckle))),
            "--alphamax",
            str(max(0.0, float(corner_threshold))),
            "--opttolerance",
            str(max(0.0, float(curve_tolerance))),
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=str(svg_path.parent),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=120,
        )
        if completed.returncode != 0 or not svg_path.exists():
            detail = completed.stderr.strip() or completed.stdout.strip()
            raise RuntimeError(f"Potrace failed: {detail or 'no SVG was produced'}")
        return svg_path
