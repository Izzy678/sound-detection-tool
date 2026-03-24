from __future__ import annotations

from dataclasses import dataclass
import json
import shutil
import subprocess


@dataclass
class VideoMetadata:
    path: str
    duration_seconds: float
    width: int
    height: int
    size_bytes: int


def ensure_ffmpeg_available() -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise RuntimeError("ffmpeg/ffprobe not found in PATH. Please install FFmpeg.")


def probe_video_metadata(video_path: str) -> VideoMetadata:
    ensure_ffmpeg_available()
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        video_path,
    ]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    payload = json.loads(result.stdout)
    format_data = payload.get("format", {})
    streams = payload.get("streams", [])

    duration = float(format_data.get("duration", 0.0))
    size = int(format_data.get("size", 0))

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))

    return VideoMetadata(
        path=video_path,
        duration_seconds=duration,
        width=width,
        height=height,
        size_bytes=size,
    )


def extract_audio_wav(video_path: str, output_wav_path: str, sample_rate: int = 16000) -> None:
    ensure_ffmpeg_available()
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        video_path,
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-af",
        "loudnorm",
        output_wav_path,
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
