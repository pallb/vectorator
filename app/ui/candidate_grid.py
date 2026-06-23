from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeyEvent, QMouseEvent, QPixmap, QResizeEvent
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGridLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.models.candidate import Candidate


class ClickablePreview(QLabel):
    clicked = Signal()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class FullWindowPreview(QDialog):
    def __init__(
        self, image_path: Path, title: str, parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{title} - Preview")
        self.setModal(True)
        self.setStyleSheet("background: #202020;")
        self._pixmap = QPixmap(str(image_path))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.image)
        self._scale_preview()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.showMaximized()
        self._scale_preview()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._scale_preview()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def _scale_preview(self) -> None:
        if self._pixmap.isNull():
            self.image.setText("Preview unavailable")
            return
        available = self.size()
        available.setWidth(max(100, available.width() - 24))
        available.setHeight(max(100, available.height() - 24))
        self.image.setPixmap(
            self._pixmap.scaled(
                available,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )


class CandidateCard(QFrame):
    clicked = Signal(str)
    preview_requested = Signal(str)

    def __init__(self, candidate: Candidate, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.candidate = candidate
        self.setObjectName("candidateCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        self.preview = ClickablePreview("Preview unavailable")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedWidth(230)
        self.preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview.setToolTip("Click to open a full-window preview")
        self.preview.setStyleSheet("background: white; color: #777;")
        self.preview.clicked.connect(self._preview_clicked)
        layout.addWidget(self.preview)

        title = QLabel(candidate.label)
        title.setStyleSheet("font-weight: 600;")
        layout.addWidget(title)

        details = _parameter_summary(candidate.parameters)
        subtitle = QLabel(f"{candidate.workflow}\n{details}")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #555;")
        layout.addWidget(subtitle)

        if candidate.error:
            error = QLabel(candidate.error)
            error.setWordWrap(True)
            error.setToolTip(candidate.error)
            error.setStyleSheet("color: #a33;")
            layout.addWidget(error)

        if candidate.preview_image:
            self._load_preview(candidate.preview_image)
        self.set_selected(False)

    def _load_preview(self, path: Path) -> None:
        pixmap = QPixmap(str(path))
        if not pixmap.isNull():
            thumbnail = pixmap.scaledToWidth(
                230, Qt.TransformationMode.SmoothTransformation
            )
            self.preview.setFixedSize(thumbnail.size())
            self.preview.setPixmap(thumbnail)

    def set_selected(self, selected: bool) -> None:
        border = "#2878d0" if selected else "#c9c9c9"
        width = 3 if selected else 1
        self.setStyleSheet(
            f"QFrame#candidateCard {{ border: {width}px solid {border}; "
            "border-radius: 6px; background: #f7f7f7; }}"
        )

    def _preview_clicked(self) -> None:
        self.clicked.emit(self.candidate.candidate_id)
        self.preview_requested.emit(self.candidate.candidate_id)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.candidate.candidate_id)
        super().mousePressEvent(event)


class CandidateGrid(QWidget):
    candidate_selected = Signal(str)
    preview_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.layout = QGridLayout(self)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.cards: dict[str, CandidateCard] = {}
        self.columns = 3

    def clear(self) -> None:
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.cards.clear()

    def set_candidates(self, candidates: list[Candidate]) -> None:
        self.clear()
        for index, candidate in enumerate(candidates):
            card = CandidateCard(candidate)
            card.clicked.connect(self._select)
            card.preview_requested.connect(self.preview_requested)
            self.cards[candidate.candidate_id] = card
            self.layout.addWidget(card, index // self.columns, index % self.columns)

    def _select(self, candidate_id: str) -> None:
        for card_id, card in self.cards.items():
            card.set_selected(card_id == candidate_id)
        self.candidate_selected.emit(candidate_id)


def _parameter_summary(parameters: dict[str, object]) -> str:
    preferred = (
        "threshold",
        "invert",
        "method",
        "color_count",
        "blur",
        "despeckle",
        "morph_open",
        "morph_close",
    )
    parts = [
        f"{key.replace('_', ' ')}: {parameters[key]}"
        for key in preferred
        if key in parameters
    ]
    return " | ".join(parts) if parts else "Default parameters"
