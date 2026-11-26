"""Точка входа GUI-приложения МЭШ-Планировщик."""

import sys

from PyQt6.QtWidgets import QApplication

from database.db import init_db
from ui.main_window import MainWindow
from ui.styles import APP_STYLESHEET


def main() -> None:
    init_db()

    app = QApplication(sys.argv)
    app.setApplicationName("МЭШ-Планировщик")
    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
