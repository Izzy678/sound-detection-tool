from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable
import csv
import numpy as np

from src.core.audio_pipeline import AudioChunk
from src.core.events import DetectedEvent


DEFAULT_LABELS = [
    "Speech",
    "Walk, footsteps",
    "Clapping",
    "Thump, thud",
    "Punch",
    "Smash, crash",
]

EVENT_CLASS_MAP = {
    # Use model labels that are commonly present in YAMNet's class map.
    "Clap": {"Clapping"},
    "Punch / Impact": {"Bang", "Thump", "Smash"},
    "Footsteps": {"Walk"},
    "General Hit / Transient": {"Bang", "Thump", "Smash"},
}


@dataclass
class ChunkPrediction:
    chunk_start_seconds: float
    label_scores: dict[str, float]


class YAMNetDetector:
    def __init__(self) -> None:
        self._model = None
        self._class_names: list[str] = []

    def load(self) -> None:
        if self._model is not None:
            return
        model, class_names = _load_yamnet_model_and_labels()
        self._model = model
        self._class_names = class_names

    def predict_chunk(self, chunk: AudioChunk) -> ChunkPrediction:
        if self._model is None:
            self.load()
        scores, _, _ = self._model(chunk.samples)
        mean_scores = np.mean(scores.numpy(), axis=0)
        label_scores = {
            label: float(score) for label, score in zip(self._class_names, mean_scores)
        }
        return ChunkPrediction(chunk_start_seconds=chunk.start_time_seconds, label_scores=label_scores)

    def detect(
        self,
        chunks: Iterable[AudioChunk],
        selected_event_types: list[str],
        threshold: float = 0.7,
    ) -> list[DetectedEvent]:
        if self._model is None:
            self.load()
        available_labels = set(self._class_names)
        target_labels = _resolve_target_labels(selected_event_types, available_labels)

        events: list[DetectedEvent] = []
        for chunk in chunks:
            prediction = self.predict_chunk(chunk)
            for label in target_labels:
                score = prediction.label_scores.get(label, 0.0)
                if score >= threshold:
                    event_type = _match_event_type_for_label(label)
                    events.append(
                        DetectedEvent(
                            time_seconds=prediction.chunk_start_seconds,
                            event_type=event_type,
                            confidence=score,
                        )
                    )
        return events


def _match_event_type_for_label(label: str) -> str:
    for event_type, labels in EVENT_CLASS_MAP.items():
        if label in labels:
            return event_type
    return label


def _resolve_target_labels(
    selected_event_types: list[str], available_labels: set[str]
) -> set[str]:
    resolved: set[str] = set()
    available_lower = {label.lower(): label for label in available_labels}

    for event_type in selected_event_types:
        for candidate in EVENT_CLASS_MAP.get(event_type, set()):
            # Prefer exact case-sensitive match when available.
            if candidate in available_labels:
                resolved.add(candidate)
                continue

            # Fall back to case-insensitive exact match.
            lower_match = available_lower.get(candidate.lower())
            if lower_match:
                resolved.add(lower_match)

    return resolved


@lru_cache(maxsize=1)
def _load_yamnet_model_and_labels():
    try:
        import tensorflow_hub as hub
        import tensorflow as tf
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "tensorflow-hub is required for YAMNet detection. Install requirements first."
        ) from exc

    handle = "https://tfhub.dev/google/yamnet/1"
    model = hub.load(handle)
    resolved_path = hub.resolve(handle)
    class_map_path = tf.io.gfile.join(resolved_path, "assets", "yamnet_class_map.csv")
    class_names = _load_yamnet_class_names(class_map_path) or _load_default_class_names()
    return model, class_names


def _load_default_class_names() -> list[str]:
    # Fallback for environments where YAMNet class map is unavailable.
    # This keeps app startup predictable and enables graceful behavior.
    return DEFAULT_LABELS


def _load_yamnet_class_names(class_map_path: str) -> list[str]:
    try:
        with open(class_map_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except OSError:
        return []

    if not rows:
        return []

    class_names = []
    for row in rows:
        display_name = row.get("display_name", "").strip()
        if display_name:
            class_names.append(display_name)
    return class_names
