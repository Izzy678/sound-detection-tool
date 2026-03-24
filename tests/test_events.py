from src.core.events import DetectedEvent, format_timestamp, merge_nearby_events


def test_format_timestamp_millis() -> None:
    assert format_timestamp(65.4321) == "00:01:05.432"


def test_merge_nearby_events_per_type() -> None:
    events = [
        DetectedEvent(time_seconds=1.0, event_type="Clap", confidence=0.80),
        DetectedEvent(time_seconds=1.2, event_type="Clap", confidence=0.85),
        DetectedEvent(time_seconds=1.1, event_type="Footsteps", confidence=0.90),
    ]
    merged = merge_nearby_events(events, merge_window_seconds=0.4)
    assert len(merged) == 2
    assert merged[0].event_type == "Footsteps"
    assert merged[1].confidence == 0.85
