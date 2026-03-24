from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import timedelta
from typing import Iterable
import csv
import json


@dataclass
class DetectedEvent:
    time_seconds: float
    event_type: str
    confidence: float

    @property
    def timestamp(self) -> str:
        return format_timestamp(self.time_seconds)


def format_timestamp(time_seconds: float) -> str:
    ms = int(round(max(0.0, time_seconds) * 1000))
    td = timedelta(milliseconds=ms)
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    millis = ms % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def merge_nearby_events(
    events: Iterable[DetectedEvent], merge_window_seconds: float = 0.4
) -> list[DetectedEvent]:
    sorted_events = sorted(events, key=lambda e: (e.event_type, e.time_seconds))
    if not sorted_events:
        return []

    merged: list[DetectedEvent] = [sorted_events[0]]
    for event in sorted_events[1:]:
        last = merged[-1]
        same_type = event.event_type == last.event_type
        close_enough = abs(event.time_seconds - last.time_seconds) <= merge_window_seconds
        if same_type and close_enough:
            if event.confidence > last.confidence:
                merged[-1] = event
        else:
            merged.append(event)

    return sorted(merged, key=lambda e: e.time_seconds)


def export_events_to_csv(events: list[DetectedEvent], output_path: str) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["timestamp", "time_seconds", "event_type", "confidence"]
        )
        writer.writeheader()
        for event in events:
            writer.writerow(
                {
                    "timestamp": event.timestamp,
                    "time_seconds": round(event.time_seconds, 4),
                    "event_type": event.event_type,
                    "confidence": round(event.confidence, 4),
                }
            )


def export_events_to_json(events: list[DetectedEvent], output_path: str) -> None:
    payload = []
    for event in events:
        data = asdict(event)
        data["timestamp"] = event.timestamp
        payload.append(data)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
