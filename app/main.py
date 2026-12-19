"""Точка входа приложения Seismic Frequency Filter."""

import sys

from PySide6.QtWidgets import QApplication

from app.window import MainWindow


def main():
    """Запускает QApplication, создаёт главное окно и передаёт управление циклу событий Qt."""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
