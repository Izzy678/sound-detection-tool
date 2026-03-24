from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from src.core.media import ensure_ffmpeg_available
from src.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    try:
        ensure_ffmpeg_available()
    except RuntimeError as exc:
        QMessageBox.critical(None, "FFmpeg Missing", str(exc))
        return 1

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
