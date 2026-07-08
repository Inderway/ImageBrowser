import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from gui.main_window import MainWindow
from gui.styles import MODERN_STYLESHEET


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(MODERN_STYLESHEET)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
