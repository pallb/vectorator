from __future__ import annotations

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.processing.workflows import WORKFLOW_COLOR, WORKFLOW_LINE_ART, WORKFLOW_THRESHOLD


class ParameterPanel(QWidget):
    regenerate_requested = Signal(str, dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        group = QGroupBox("Candidate settings")
        form = QFormLayout(group)

        self.workflow = QComboBox()
        self.workflow.addItems([WORKFLOW_THRESHOLD, WORKFLOW_LINE_ART, WORKFLOW_COLOR])
        self.method = QComboBox()
        self.method.addItems(["adaptive", "canny"])
        self.threshold = _spin(0, 255, 128)
        self.invert = QCheckBox()
        self.blur = _spin(0, 15, 1)
        self.despeckle = _spin(0, 15, 2)
        self.morph_open = _spin(0, 15, 0)
        self.morph_close = _spin(0, 15, 1)
        self.color_count = _spin(2, 64, 8)
        self.contrast = QDoubleSpinBox()
        self.contrast.setRange(0.5, 5.0)
        self.contrast.setSingleStep(0.1)
        self.contrast.setValue(1.8)
        self.corner_threshold = QDoubleSpinBox()
        self.corner_threshold.setRange(0.0, 2.0)
        self.corner_threshold.setSingleStep(0.1)
        self.corner_threshold.setValue(1.0)
        self.curve_tolerance = QDoubleSpinBox()
        self.curve_tolerance.setRange(0.0, 1.0)
        self.curve_tolerance.setSingleStep(0.05)
        self.curve_tolerance.setValue(0.2)
        self.color_corner_threshold = _spin(0, 180, 60)
        self.path_precision = _spin(1, 16, 8)

        form.addRow("Workflow", self.workflow)
        form.addRow("Line method", self.method)
        form.addRow("Threshold", self.threshold)
        form.addRow("Invert", self.invert)
        form.addRow("Blur / denoise", self.blur)
        form.addRow("Despeckle size", self.despeckle)
        form.addRow("Morphology open", self.morph_open)
        form.addRow("Morphology close", self.morph_close)
        form.addRow("Color count", self.color_count)
        form.addRow("Contrast", self.contrast)
        form.addRow("Corner smoothing", self.corner_threshold)
        form.addRow("Curve tolerance", self.curve_tolerance)
        form.addRow("Color corner threshold", self.color_corner_threshold)
        form.addRow("Color path precision", self.path_precision)
        layout.addWidget(group)

        regenerate = QPushButton("Generate custom candidate")
        regenerate.clicked.connect(self._emit_parameters)
        layout.addWidget(regenerate)
        layout.addStretch(1)
        self.workflow.currentTextChanged.connect(self._update_enabled)
        self._update_enabled(self.workflow.currentText())

    def set_from_candidate(self, workflow: str, parameters: dict[str, Any]) -> None:
        self.workflow.setCurrentText(workflow)
        widgets = {
            "method": self.method,
            "threshold": self.threshold,
            "invert": self.invert,
            "blur": self.blur,
            "despeckle": self.despeckle,
            "morph_open": self.morph_open,
            "morph_close": self.morph_close,
            "color_count": self.color_count,
            "contrast": self.contrast,
            "corner_threshold": self.corner_threshold,
            "curve_tolerance": self.curve_tolerance,
            "color_corner_threshold": self.color_corner_threshold,
            "path_precision": self.path_precision,
        }
        for key, value in parameters.items():
            widget = widgets.get(key)
            if isinstance(widget, QComboBox):
                widget.setCurrentText(str(value))
            elif isinstance(widget, QCheckBox):
                widget.setChecked(bool(value))
            elif widget is not None and hasattr(widget, "setValue"):
                widget.setValue(value)

    def _emit_parameters(self) -> None:
        parameters = {
            "method": self.method.currentText(),
            "threshold": self.threshold.value(),
            "invert": self.invert.isChecked(),
            "blur": self.blur.value(),
            "despeckle": self.despeckle.value(),
            "morph_open": self.morph_open.value(),
            "morph_close": self.morph_close.value(),
            "color_count": self.color_count.value(),
            "contrast": self.contrast.value(),
            "corner_threshold": self.corner_threshold.value(),
            "curve_tolerance": self.curve_tolerance.value(),
            "color_corner_threshold": self.color_corner_threshold.value(),
            "path_precision": self.path_precision.value(),
        }
        self.regenerate_requested.emit(self.workflow.currentText(), parameters)

    def _update_enabled(self, workflow: str) -> None:
        is_line = workflow == WORKFLOW_LINE_ART
        is_color = workflow == WORKFLOW_COLOR
        self.method.setEnabled(is_line)
        self.threshold.setEnabled(workflow == WORKFLOW_THRESHOLD)
        self.color_count.setEnabled(is_color)
        self.color_corner_threshold.setEnabled(is_color)
        self.path_precision.setEnabled(is_color)
        self.contrast.setEnabled(is_line)
        self.invert.setEnabled(not is_color)
        self.corner_threshold.setEnabled(not is_color)
        self.curve_tolerance.setEnabled(not is_color)


def _spin(minimum: int, maximum: int, value: int) -> QSpinBox:
    widget = QSpinBox()
    widget.setRange(minimum, maximum)
    widget.setValue(value)
    return widget
