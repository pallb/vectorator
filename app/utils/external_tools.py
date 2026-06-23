from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path


COMMON_WINDOWS_PATHS = {
    "inkscape": [
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "Inkscape/bin/inkscape.exe",
        Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        / "Inkscape/inkscape.exe",
    ],
    "potrace": [
        Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Potrace/potrace.exe",
    ],
    "vtracer": [],
}


def find_tool(name: str, configured_path: Path | None = None) -> Path | None:
    if configured_path and configured_path.exists():
        return configured_path
    found = shutil.which(name) or shutil.which(f"{name}.exe")
    if found:
        return Path(found)
    for candidate in COMMON_WINDOWS_PATHS.get(name, []):
        if candidate.exists():
            return candidate
    return None


def tool_status(name: str, configured_path: Path | None = None) -> str:
    path = find_tool(name, configured_path)
    return str(path) if path else "Not found"


def open_in_inkscape(artwork_path: Path, configured_path: Path | None = None) -> None:
    inkscape = find_tool("inkscape", configured_path)
    if not inkscape:
        raise FileNotFoundError(
            "Inkscape was not found. Install it or add inkscape.exe to PATH."
        )
    subprocess.Popen(
        [str(inkscape), str(artwork_path)],
        cwd=str(artwork_path.parent),
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
