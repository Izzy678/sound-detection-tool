import numpy as np

from src.core.audio_pipeline import iter_audio_chunks


def test_iter_audio_chunks_with_padding() -> None:
    sample_rate = 16000
    samples = np.ones(12000, dtype=np.float32)
    chunks = list(iter_audio_chunks(samples, sample_rate, window_seconds=0.96, hop_seconds=0.48))
    assert len(chunks) >= 1
    assert chunks[0].samples.shape[0] == int(0.96 * sample_rate)
