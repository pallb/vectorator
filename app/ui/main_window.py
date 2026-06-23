from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject, QSettings, Qt, QThread, Signal, Slot
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from app.models.candidate import Candidate, CandidatePreset
from app.models.settings import AppSettings
from app.processing.workflows import WorkflowEngine, default_presets
from app.ui.candidate_grid import CandidateGrid, FullWindowPreview
from app.ui.parameter_panel import ParameterPanel
from app.utils.external_tools import open_in_inkscape, tool_status
from app.utils.file_utils import copy_export, create_session_folder, save_manifest


class BatchWorker(QObject):
    candidate_ready = Signal(object)
    progress = Signal(str)
    finished = Signal()

    def __init__(
        self,
        engine: WorkflowEngine,
        source: Path,
        session_folder: Path,
        presets: list[CandidatePreset],
    ) -> None:
        super().__init__()
        self.engine = engine
        self.source = source
        self.session_folder = session_folder
        self.presets = presets

    @Slot()
    def run(self) -> None:
        for index, preset in enumerate(self.presets, start=1):
            self.progress.emit(
                f"Generating {index}/{len(self.presets)}: {preset.label}"
            )
            self.candidate_ready.emit(
                self.engine.generate(self.source, self.session_folder, preset)
            )
        self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Vectorator - Local Raster to SVG")
        self.resize(1380, 860)
        self.setAcceptDrops(True)

        self.qt_settings = QSettings()
        project_root = Path(
            self.qt_settings.value(
                "project_root", str(AppSettings.default().project_root)
            )
        )
        self.settings = AppSettings(project_root=project_root)
        self.settings.project_root.mkdir(parents=True, exist_ok=True)

        self.source_path: Path | None = None
        self.session_folder: Path | None = None
        self.candidates: list[Candidate] = []
        self.selected_candidate: Candidate | None = None
        self.worker_thread: QThread | None = None
        self.worker: BatchWorker | None = None

        self._build_ui()
        self._show_tool_status()

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        toolbar = QHBoxLayout()
        open_button = QPushButton("Open image")
        open_button.clicked.connect(self.open_image)
        self.generate_button = QPushButton("Generate presets")
        self.generate_button.clicked.connect(self.generate_presets)
        self.generate_button.setEnabled(False)
        export_svg = QPushButton("Export selected SVG")
        export_svg.clicked.connect(self.export_svg)
        export_png = QPushButton("Export cleaned PNG")
        export_png.clicked.connect(self.export_png)
        inkscape = QPushButton("Open in Inkscape")
        inkscape.clicked.connect(self.open_selected_in_inkscape)
        toolbar.addWidget(open_button)
        toolbar.addWidget(self.generate_button)
        toolbar.addStretch(1)
        toolbar.addWidget(export_png)
        toolbar.addWidget(export_svg)
        toolbar.addWidget(inkscape)
        root.addLayout(toolbar)

        splitter = QSplitter()
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.addWidget(QLabel("Original"))
        self.original_preview = QLabel(
            "Drop a PNG, JPG, BMP, TIFF, or WebP image here"
        )
        self.original_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.original_preview.setMinimumSize(320, 260)
        self.original_preview.setStyleSheet(
            "background: #252525; color: #ddd; border: 1px dashed #777;"
        )
        left_layout.addWidget(self.original_preview)
        self.parameter_panel = ParameterPanel()
        self.parameter_panel.regenerate_requested.connect(self.generate_custom)
        left_layout.addWidget(self.parameter_panel)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.addWidget(QLabel("SVG candidates"))
        self.candidate_grid = CandidateGrid()
        self.candidate_grid.candidate_selected.connect(self.select_candidate)
        self.candidate_grid.preview_requested.connect(self.show_candidate_preview)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.candidate_grid)
        right_layout.addWidget(scroll)
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([380, 1000])
        root.addWidget(splitter)
        self.setCentralWidget(central)
        self.setStatusBar(QStatusBar())

    def _show_tool_status(self) -> None:
        self.statusBar().showMessage(
            "Potrace: "
            + tool_status("potrace", self.settings.potrace_path)
            + " | vtracer: "
            + tool_status("vtracer", self.settings.vtracer_path)
            + " | Inkscape: "
            + tool_status("inkscape", self.settings.inkscape_path)
        )

    @Slot()
    def open_image(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open raster artwork",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp *.ppm)",
        )
        if filename:
            self.load_source(Path(filename))

    def load_source(self, source: Path) -> None:
        if not source.exists():
            self._error(f"Image does not exist: {source}")
            return
        pixmap = QPixmap(str(source))
        if pixmap.isNull():
            self._error("The selected file could not be opened as an image.")
            return
        self.source_path = source
        self.session_folder = create_session_folder(self.settings.project_root, source)
        self.candidates.clear()
        self.selected_candidate = None
        self.candidate_grid.clear()
        self.original_preview.setPixmap(
            pixmap.scaled(
                340,
                300,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self.generate_button.setEnabled(True)
        self.statusBar().showMessage(f"Session: {self.session_folder}")
        self.generate_presets()

    @Slot()
    def generate_presets(self) -> None:
        self._start_generation(default_presets())

    @Slot(str, dict)
    def generate_custom(self, workflow: str, parameters: dict) -> None:
        self._start_generation(
            [CandidatePreset(workflow, f"Custom {workflow}", parameters)],
            append=True,
        )

    def _start_generation(
        self, presets: list[CandidatePreset], append: bool = False
    ) -> None:
        if not self.source_path or not self.session_folder:
            self._error("Open an image first.")
            return
        if self.worker_thread and self.worker_thread.isRunning():
            self._error("Candidate generation is already running.")
            return
        if not append:
            self.candidates.clear()
            self.selected_candidate = None
            self.candidate_grid.clear()

        engine = WorkflowEngine(
            self.settings.potrace_path, self.settings.vtracer_path
        )
        thread = QThread(self)
        worker = BatchWorker(
            engine, self.source_path, self.session_folder, presets
        )
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.candidate_ready.connect(self._add_candidate)
        worker.progress.connect(self.statusBar().showMessage)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._generation_finished)
        self.worker_thread = thread
        self.worker = worker
        self.generate_button.setEnabled(False)
        thread.start()

    @Slot(object)
    def _add_candidate(self, candidate: Candidate) -> None:
        self.candidates.append(candidate)
        self.candidate_grid.set_candidates(self.candidates)
        if self.source_path and self.session_folder:
            save_manifest(self.session_folder, self.source_path, self.candidates)

    @Slot()
    def _generation_finished(self) -> None:
        self.generate_button.setEnabled(self.source_path is not None)
        self.worker_thread = None
        self.worker = None
        vector_count = sum(candidate.is_vectorized for candidate in self.candidates)
        self.statusBar().showMessage(
            f"Generated {len(self.candidates)} candidates; "
            f"{vector_count} SVG files available."
        )

    @Slot(str)
    def select_candidate(self, candidate_id: str) -> None:
        self.selected_candidate = next(
            (
                candidate
                for candidate in self.candidates
                if candidate.candidate_id == candidate_id
            ),
            None,
        )
        if self.selected_candidate:
            self.parameter_panel.set_from_candidate(
                self.selected_candidate.workflow,
                self.selected_candidate.parameters,
            )

    @Slot(str)
    def show_candidate_preview(self, candidate_id: str) -> None:
        candidate = next(
            (
                item
                for item in self.candidates
                if item.candidate_id == candidate_id
            ),
            None,
        )
        if not candidate or not candidate.preview_image:
            self._error("This candidate does not have a preview image.")
            return
        preview = FullWindowPreview(
            candidate.preview_image, candidate.label, self
        )
        preview.exec()

    @Slot()
    def export_svg(self) -> None:
        candidate = self._require_candidate(require_svg=True)
        if not candidate or not candidate.svg_path:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export SVG", candidate.svg_path.name, "SVG (*.svg)"
        )
        if filename:
            copy_export(candidate.svg_path, Path(filename))
            self.statusBar().showMessage(f"Exported SVG: {filename}")

    @Slot()
    def export_png(self) -> None:
        candidate = self._require_candidate()
        if not candidate:
            return
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export cleaned PNG",
            candidate.intermediate_png.name,
            "PNG (*.png)",
        )
        if filename:
            copy_export(candidate.intermediate_png, Path(filename))
            self.statusBar().showMessage(f"Exported PNG: {filename}")

    @Slot()
    def open_selected_in_inkscape(self) -> None:
        candidate = self.selected_candidate
        artwork = (
            candidate.svg_path
            if candidate and candidate.is_vectorized
            else candidate.intermediate_png
            if candidate
            else self.source_path
        )
        if not artwork:
            self._error("Open an image or select a candidate first.")
            return
        try:
            open_in_inkscape(artwork, self.settings.inkscape_path)
        except Exception as exc:
            self._error(str(exc))

    def _require_candidate(self, require_svg: bool = False) -> Candidate | None:
        if not self.selected_candidate:
            self._error("Select a candidate first.")
            return None
        if require_svg and not self.selected_candidate.is_vectorized:
            message = self.selected_candidate.error or "This candidate has no SVG."
            self._error(message)
            return None
        return self.selected_candidate

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if urls and urls[0].isLocalFile():
            self.load_source(Path(urls[0].toLocalFile()))
            event.acceptProposedAction()

    def _error(self, message: str) -> None:
        QMessageBox.critical(self, "Vectorator", message)
