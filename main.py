"""Ponto de entrada do Patello Accel."""
import sys

from PySide6.QtWidgets import QApplication

from patello_accel.gui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Patello Accel")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
