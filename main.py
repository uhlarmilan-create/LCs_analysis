"""Spustenie: python main.py"""
import sys

from PySide6.QtCore import qInstallMessageHandler
from PySide6.QtWidgets import QApplication

from lca.gui.main_window import MainWindow
from lca.gui.theme import apply_dark


_QUIET = ("Failed to create a precise timer",)   # Windows: limit presných (multimedia) časovačov – Qt prejde
                                                # na hrubý časovač, funkčne bez vplyvu; hlášku netreba vypisovať


def _qt_msg(mode, ctx, msg):
    if any(q in msg for q in _QUIET):
        return
    sys.stderr.write(msg + "\n")


def main():
    qInstallMessageHandler(_qt_msg)
    app = QApplication(sys.argv)
    apply_dark(app)
    w = MainWindow()
    w.show()
    for path in sys.argv[1:]:
        if path.lower().endswith(".lcaproj"):
            from lca.core import project_io
            w.project = project_io.load_project(path); w._build()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
