from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from app.models.candidate import Candidate


def safe_stem(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return cleaned or "image"


def create_session_folder(root: Path, source: Path) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = root / f"{safe_stem(source.stem)}_{timestamp}"
    (folder / "source").mkdir(parents=True, exist_ok=True)
    (folder / "intermediate").mkdir(exist_ok=True)
    (folder / "svg").mkdir(exist_ok=True)
    (folder / "previews").mkdir(exist_ok=True)
    shutil.copy2(source, folder / "source" / source.name)
    return folder


def save_manifest(session_folder: Path, source: Path, candidates: list[Candidate]) -> None:
    manifest = {
        "source": str(source),
        "session_folder": str(session_folder),
        "candidates": [candidate.to_dict() for candidate in candidates],
    }
    (session_folder / "session.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )


def copy_export(source: Path, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return destination
