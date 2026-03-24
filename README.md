# Audio Event Detection Tool

A desktop MVP for detecting sound events in video files (MP4, MOV, MKV) and exporting timestamped results.

The app is built with PySide6 and uses FFmpeg + YAMNet to analyze audio and detect selected sound categories.

## Features

- Upload a video file and view metadata (duration, resolution, file size)
- Select target sound types:
  - Clap
  - Punch / Impact
  - Footsteps
  - General Hit / Transient
- Adjust confidence threshold before analysis
- Run analysis asynchronously (UI remains responsive)
- View detected timestamps in `HH:MM:SS.mmm` format
- Export detections to CSV or JSON

## Tech Stack

- Python 3.12+
- PySide6 (desktop UI)
- FFmpeg / FFprobe (media extraction + metadata)
- Librosa + NumPy (audio preprocessing)
- TensorFlow + TensorFlow Hub (YAMNet inference)

## Project Structure

```text
sound-detection-tool/
├── src/
│   ├── app.py
│   ├── core/
│   │   ├── audio_pipeline.py
│   │   ├── detection.py
│   │   ├── events.py
│   │   ├── media.py
│   │   └── worker.py
│   └── ui/
│       └── main_window.py
├── tests/
│   ├── test_audio_pipeline.py
│   └── test_events.py
├── requirements.txt
└── pytest.ini
```

## Local Setup

### 1) Clone and enter the project

```bash
git clone <your-repo-url>
cd sound-detection-tool
```

### 2) Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3) Install Python dependencies

```bash
pip install -U pip
pip install -r requirements.txt
```

### 4) Install FFmpeg

#### macOS (Homebrew)

```bash
brew install ffmpeg
```

Verify:

```bash
ffmpeg -version
ffprobe -version
```

## Run the App

From project root with the virtual environment active:

```bash
python -m src.app
```

## Run Tests

```bash
pytest -q
```

## Troubleshooting

### `tensorflow_hub` / `pkg_resources` error

If you see:

`ModuleNotFoundError: No module named 'pkg_resources'`

install a setuptools version that still ships `pkg_resources`, then retry:

```bash
pip install --force-reinstall "setuptools==80.9.0"
python -c "import pkg_resources; print('ok')"
```

### FFmpeg not found

If startup reports missing FFmpeg, ensure `ffmpeg` and `ffprobe` are installed and available in your PATH.

### Zero detections

- Lower confidence threshold (for example `0.10` to `0.30`)
- Test a shorter clip with obvious events first
- Verify selected event type matches the audio content

## Notes

- This is an MVP focused on timestamp detection + export.
- Clip extraction and timeline preview are not included in this version.
