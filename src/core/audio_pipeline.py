from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator
import numpy as np
import librosa


@dataclass
class AudioChunk:
    start_time_seconds: float
    samples: np.ndarray


def load_audio_mono(audio_path: str, sample_rate: int = 16000) -> np.ndarray:
    samples, _ = librosa.load(audio_path, sr=sample_rate, mono=True)
    return samples.astype(np.float32)


def iter_audio_chunks(
    samples: np.ndarray,
    sample_rate: int,
    window_seconds: float = 0.96,
    hop_seconds: float = 0.48,
) -> Iterator[AudioChunk]:
    window_size = int(window_seconds * sample_rate)
    hop_size = int(hop_seconds * sample_rate)
    if window_size <= 0 or hop_size <= 0:
        raise ValueError("window_seconds and hop_seconds must be positive")

    if samples.size == 0:
        return

    for start in range(0, max(1, len(samples) - window_size + 1), hop_size):
        chunk = samples[start : start + window_size]
        if len(chunk) < window_size:
            padded = np.zeros(window_size, dtype=np.float32)
            padded[: len(chunk)] = chunk
            chunk = padded
        start_time = start / sample_rate
        yield AudioChunk(start_time_seconds=start_time, samples=chunk)
