from __future__ import annotations

from dataclasses import dataclass
import os
import tempfile
from typing import Callable

from PySide6.QtCore import QObject, Signal, Slot

from src.core.audio_pipeline import iter_audio_chunks, load_audio_mono
from src.core.detection import YAMNetDetector
from src.core.events import DetectedEvent, merge_nearby_events
from src.core.media import extract_audio_wav


@dataclass
class AnalysisRequest:
    video_path: str
    selected_event_types: list[str]
    threshold: float


class AnalysisWorker(QObject):
    progress = Signal(int)
    status = Signal(str)
    finished = Signal(list)
    failed = Signal(str)

    def __init__(self, detector_factory: Callable[[], YAMNetDetector] | None = None) -> None:
        super().__init__()
        self._detector_factory = detector_factory or YAMNetDetector

    @Slot(object)
    def run(self, request: AnalysisRequest) -> None:
        temp_wav = None
        try:
            self.status.emit("Extracting audio...")
            self.progress.emit(10)
            fd, temp_wav = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            extract_audio_wav(request.video_path, temp_wav)

            self.status.emit("Loading audio...")
            self.progress.emit(25)
            samples = load_audio_mono(temp_wav, sample_rate=16000)

            self.status.emit("Running detection...")
            self.progress.emit(45)
            chunks = list(iter_audio_chunks(samples, sample_rate=16000))
            detector = self._detector_factory()
            detected = detector.detect(
                chunks=chunks,
                selected_event_types=request.selected_event_types,
                threshold=request.threshold,
            )

            self.status.emit("Merging nearby detections...")
            self.progress.emit(90)
            merged = merge_nearby_events(detected, merge_window_seconds=0.4)

            self.progress.emit(100)
            self.status.emit(f"Done. Found {len(merged)} event(s).")
            self.finished.emit(merged)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))
        finally:
            if temp_wav and os.path.exists(temp_wav):
                os.remove(temp_wav)
