from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QSlider,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)

from src.core.events import DetectedEvent, export_events_to_csv, export_events_to_json
from src.core.media import VideoMetadata, probe_video_metadata
from src.core.worker import AnalysisRequest, AnalysisWorker


SUPPORTED_TYPES = "Video Files (*.mp4 *.mov *.mkv)"
EVENT_TYPES = ["Clap", "Punch / Impact", "Footsteps", "General Hit / Transient"]


class MainWindow(QMainWindow):
    run_analysis = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Audio Event Detection Tool")
        self.resize(900, 650)

        self._video_path: str | None = None
        self._events: list[DetectedEvent] = []

        self._build_ui()
        self._init_worker()

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setSpacing(12)

        controls = QGroupBox("Analysis")
        controls_layout = QGridLayout(controls)

        self.upload_btn = QPushButton("Upload Video")
        self.upload_btn.clicked.connect(self._choose_video)
        controls_layout.addWidget(self.upload_btn, 0, 0)

        self.file_label = QLabel("No file selected")
        controls_layout.addWidget(self.file_label, 0, 1)

        self.meta_label = QLabel("Duration: - | Resolution: - | Size: -")
        controls_layout.addWidget(self.meta_label, 1, 0, 1, 2)

        self.event_checks: list[QCheckBox] = []
        event_box = QHBoxLayout()
        for name in EVENT_TYPES:
            checkbox = QCheckBox(name)
            checkbox.setChecked(name in {"Clap", "Punch / Impact"})
            event_box.addWidget(checkbox)
            self.event_checks.append(checkbox)
        controls_layout.addLayout(event_box, 2, 0, 1, 2)

        threshold_row = QHBoxLayout()
        threshold_row.addWidget(QLabel("Confidence Threshold"))
        self.threshold_slider = QSlider()
        self.threshold_slider.setOrientation(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(10, 99)
        self.threshold_slider.setValue(70)
        self.threshold_slider.valueChanged.connect(self._on_threshold_change)
        threshold_row.addWidget(self.threshold_slider)
        self.threshold_value_label = QLabel("0.70")
        threshold_row.addWidget(self.threshold_value_label)
        controls_layout.addLayout(threshold_row, 3, 0, 1, 2)

        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.clicked.connect(self._start_analysis)
        controls_layout.addWidget(self.analyze_btn, 4, 0)

        self.status_label = QLabel("Idle")
        controls_layout.addWidget(self.status_label, 4, 1)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        controls_layout.addWidget(self.progress, 5, 0, 1, 2)

        output = QGroupBox("Detected Timestamps")
        output_layout = QVBoxLayout(output)
        self.output_list = QListWidget()
        output_layout.addWidget(self.output_list)

        export_row = QHBoxLayout()
        self.export_csv_btn = QPushButton("Export CSV")
        self.export_csv_btn.clicked.connect(lambda: self._export("csv"))
        self.export_json_btn = QPushButton("Export JSON")
        self.export_json_btn.clicked.connect(lambda: self._export("json"))
        export_row.addWidget(self.export_csv_btn)
        export_row.addWidget(self.export_json_btn)
        output_layout.addLayout(export_row)

        layout.addWidget(controls)
        layout.addWidget(output)
        self.setCentralWidget(root)

    def _init_worker(self) -> None:
        self.worker_thread = QThread(self)
        self.worker = AnalysisWorker()
        self.worker.moveToThread(self.worker_thread)

        self.run_analysis.connect(self.worker.run)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.status.connect(self.status_label.setText)
        self.worker.finished.connect(self._on_analysis_done)
        self.worker.failed.connect(self._on_analysis_failed)

        self.worker_thread.start()

    def _on_threshold_change(self, value: int) -> None:
        self.threshold_value_label.setText(f"{value / 100:.2f}")

    def _choose_video(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Video", "", SUPPORTED_TYPES)
        if not file_path:
            return

        self._video_path = file_path
        self.file_label.setText(Path(file_path).name)
        try:
            metadata = probe_video_metadata(file_path)
            self._render_metadata(metadata)
        except Exception as exc:  # noqa: BLE001
            self.meta_label.setText("Failed to read metadata.")
            QMessageBox.warning(self, "Metadata Error", str(exc))

    def _render_metadata(self, metadata: VideoMetadata) -> None:
        size_mb = metadata.size_bytes / (1024 * 1024) if metadata.size_bytes else 0.0
        self.meta_label.setText(
            f"Duration: {metadata.duration_seconds:.2f}s | "
            f"Resolution: {metadata.width}x{metadata.height} | "
            f"Size: {size_mb:.2f} MB"
        )

    def _start_analysis(self) -> None:
        if not self._video_path:
            QMessageBox.information(self, "Missing File", "Please upload a video file first.")
            return

        selected = [c.text() for c in self.event_checks if c.isChecked()]
        if not selected:
            QMessageBox.information(self, "Missing Sound Type", "Select at least one sound type.")
            return

        self.output_list.clear()
        self._events = []
        self.progress.setValue(0)
        self.status_label.setText("Starting analysis...")
        self.analyze_btn.setEnabled(False)
        request = AnalysisRequest(
            video_path=self._video_path,
            selected_event_types=selected,
            threshold=self.threshold_slider.value() / 100,
        )
        self.run_analysis.emit(request)

    def _on_analysis_done(self, events: list[DetectedEvent]) -> None:
        self._events = events
        self.analyze_btn.setEnabled(True)
        self.output_list.clear()
        for event in events:
            item = QListWidgetItem(
                f"{event.timestamp} | {event.event_type} | conf={event.confidence:.2f}"
            )
            self.output_list.addItem(item)
        if not events:
            self.output_list.addItem(QListWidgetItem("No events detected."))

    def _on_analysis_failed(self, message: str) -> None:
        self.analyze_btn.setEnabled(True)
        self.status_label.setText("Analysis failed.")
        QMessageBox.critical(self, "Analysis Error", message)

    def _export(self, export_type: str) -> None:
        if not self._events:
            QMessageBox.information(self, "No Results", "Run analysis before exporting.")
            return
        if export_type == "csv":
            output_path, _ = QFileDialog.getSaveFileName(self, "Save CSV", "", "CSV (*.csv)")
            if output_path:
                export_events_to_csv(self._events, output_path)
        elif export_type == "json":
            output_path, _ = QFileDialog.getSaveFileName(
                self, "Save JSON", "", "JSON (*.json)"
            )
            if output_path:
                export_events_to_json(self._events, output_path)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.worker_thread.quit()
        self.worker_thread.wait(1000)
        super().closeEvent(event)
