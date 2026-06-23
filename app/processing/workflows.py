from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from app.models.candidate import Candidate, CandidatePreset
from app.processing.potrace_runner import PotraceRunner
from app.processing.preprocess import (
    line_art_mask,
    save_potrace_bitmap,
    simplify_colors,
    threshold_mask,
)
from app.processing.svg_preview import render_svg_preview
from app.processing.vtracer_runner import VTracerRunner


WORKFLOW_THRESHOLD = "Black/white threshold"
WORKFLOW_LINE_ART = "Edge / line art"
WORKFLOW_COLOR = "Color simplification"


def default_presets() -> list[CandidatePreset]:
    return [
        CandidatePreset(
            WORKFLOW_THRESHOLD,
            "Threshold 96",
            {"threshold": 96, "blur": 1, "despeckle": 2, "morph_close": 1},
        ),
        CandidatePreset(
            WORKFLOW_THRESHOLD,
            "Threshold 128",
            {"threshold": 128, "blur": 1, "despeckle": 2},
        ),
        CandidatePreset(
            WORKFLOW_THRESHOLD,
            "Threshold 160",
            {"threshold": 160, "blur": 3, "despeckle": 3, "morph_open": 1},
        ),
        CandidatePreset(
            WORKFLOW_THRESHOLD,
            "Inverted silhouette",
            {"threshold": 128, "invert": True, "despeckle": 3},
        ),
        CandidatePreset(
            WORKFLOW_LINE_ART,
            "Adaptive line art",
            {"method": "adaptive", "contrast": 1.8, "morph_close": 2},
        ),
        CandidatePreset(
            WORKFLOW_LINE_ART,
            "Canny edges",
            {
                "method": "canny",
                "contrast": 1.5,
                "canny_low": 50,
                "canny_high": 150,
                "edge_width": 2,
                "morph_close": 2,
            },
        ),
        CandidatePreset(
            WORKFLOW_COLOR,
            "4 colors",
            {"color_count": 4, "filter_speckle": 4},
        ),
        CandidatePreset(
            WORKFLOW_COLOR,
            "8 colors",
            {"color_count": 8, "filter_speckle": 4},
        ),
        CandidatePreset(
            WORKFLOW_COLOR,
            "16 colors",
            {"color_count": 16, "filter_speckle": 2, "path_precision": 8},
        ),
    ]


class WorkflowEngine:
    def __init__(
        self,
        potrace_path: Path | None = None,
        vtracer_path: Path | None = None,
    ) -> None:
        self.potrace = PotraceRunner(potrace_path)
        self.vtracer = VTracerRunner(vtracer_path)

    def generate(
        self,
        source: Path,
        session_folder: Path,
        preset: CandidatePreset,
    ) -> Candidate:
        candidate_id = uuid.uuid4().hex[:10]
        stem = f"{candidate_id}_{_slug(preset.label)}"
        intermediate = session_folder / "intermediate" / f"{stem}.png"
        svg_path = session_folder / "svg" / f"{stem}.svg"
        preview = session_folder / "previews" / f"{stem}.png"
        params = dict(preset.parameters)
        error: str | None = None

        try:
            if preset.workflow == WORKFLOW_THRESHOLD:
                image = threshold_mask(
                    source,
                    threshold=params.get("threshold", 128),
                    invert=params.get("invert", False),
                    blur=params.get("blur", 0),
                    despeckle=params.get("despeckle", 0),
                    morph_open=params.get("morph_open", 0),
                    morph_close=params.get("morph_close", 0),
                )
                image.save(intermediate)
                bitmap = save_potrace_bitmap(
                    image, session_folder / "intermediate" / f"{stem}.bmp"
                )
                self.potrace.trace(
                    bitmap,
                    svg_path,
                    despeckle=params.get("despeckle", 2),
                    corner_threshold=params.get("corner_threshold", 1.0),
                    curve_tolerance=params.get("curve_tolerance", 0.2),
                )
            elif preset.workflow == WORKFLOW_LINE_ART:
                image = line_art_mask(
                    source,
                    method=params.get("method", "adaptive"),
                    contrast=params.get("contrast", 1.8),
                    invert=params.get("invert", False),
                    blur=params.get("blur", 1),
                    canny_low=params.get("canny_low", 60),
                    canny_high=params.get("canny_high", 160),
                    edge_width=params.get("edge_width", 2),
                    morph_open=params.get("morph_open", 0),
                    morph_close=params.get("morph_close", 2),
                )
                image.save(intermediate)
                bitmap = save_potrace_bitmap(
                    image, session_folder / "intermediate" / f"{stem}.bmp"
                )
                self.potrace.trace(
                    bitmap,
                    svg_path,
                    despeckle=params.get("despeckle", 2),
                    corner_threshold=params.get("corner_threshold", 1.0),
                    curve_tolerance=params.get("curve_tolerance", 0.2),
                )
            elif preset.workflow == WORKFLOW_COLOR:
                image = simplify_colors(
                    source,
                    color_count=params.get("color_count", 8),
                    blur=params.get("blur", 0),
                )
                image.save(intermediate)
                self.vtracer.trace(
                    intermediate,
                    svg_path,
                    filter_speckle=params.get("filter_speckle", 4),
                    corner_threshold=params.get("color_corner_threshold", 60),
                    segment_length=params.get("segment_length", 4.0),
                    splice_threshold=params.get("splice_threshold", 45),
                    path_precision=params.get("path_precision", 8),
                )
            else:
                raise ValueError(f"Unknown workflow: {preset.workflow}")

            render_svg_preview(svg_path, preview)
        except Exception as exc:
            error = str(exc)
            svg_path = None
            preview = intermediate if intermediate.exists() else None

        return Candidate(
            candidate_id=candidate_id,
            workflow=preset.workflow,
            label=preset.label,
            parameters=params,
            intermediate_png=intermediate,
            svg_path=svg_path,
            preview_image=preview,
            error=error,
        )


def _slug(value: str) -> str:
    return "".join(character.lower() if character.isalnum() else "_" for character in value).strip("_")
