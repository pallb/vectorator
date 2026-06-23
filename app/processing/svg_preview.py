from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def render_svg_preview(
    svg_path: Path, destination: Path, size: QSize = QSize(480, 360)
) -> Path:
    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        raise ValueError(f"Could not render SVG preview: {svg_path}")
    source_size = renderer.defaultSize()
    preview_size = source_size.scaled(size, Qt.AspectRatioMode.KeepAspectRatio)
    if preview_size.isEmpty():
        preview_size = size
    image = QImage(preview_size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor("white"))
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not image.save(str(destination), "PNG"):
        raise OSError(f"Could not save preview: {destination}")
    return destination
