"""Tmavý vzhľad pre Qt a pyqtgraph."""
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication
import pyqtgraph as pg

BG = "#1e2128"
PANEL = "#262a33"
TEXT = "#dfe3ea"
ACCENT = "#4FC3F7"
GRID_ALPHA = 0.18


def apply_dark(app: QApplication):
    app.setStyle("Fusion")
    p = QPalette()
    p.setColor(QPalette.Window, QColor(PANEL))
    p.setColor(QPalette.WindowText, QColor(TEXT))
    p.setColor(QPalette.Base, QColor(BG))
    p.setColor(QPalette.AlternateBase, QColor("#2c313b"))
    p.setColor(QPalette.ToolTipBase, QColor(PANEL))
    p.setColor(QPalette.ToolTipText, QColor(TEXT))
    p.setColor(QPalette.Text, QColor(TEXT))
    p.setColor(QPalette.Button, QColor("#303541"))
    p.setColor(QPalette.ButtonText, QColor(TEXT))
    p.setColor(QPalette.Highlight, QColor("#2f6f8f"))
    p.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    p.setColor(QPalette.Link, QColor(ACCENT))
    p.setColor(QPalette.PlaceholderText, QColor("#7a8292"))
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        p.setColor(QPalette.Disabled, role, QColor("#7a808c"))
    app.setPalette(p)
    app.setStyleSheet("""
        QToolTip { border: 1px solid #4a5060; padding: 4px; }
        QGroupBox { border: 1px solid #353b47; border-radius: 8px; margin-top: 10px; padding-top: 8px; }
        QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #aab2c0; }
        QTabWidget::pane { border: 0; border-top: 1px solid #353b47; }
        QTabBar { qproperty-drawBase: 0; }
        QTabBar::tab { background: transparent; color: #9aa3b2; padding: 8px 16px; margin-right: 2px;
                       border: 0; border-bottom: 2px solid transparent; }
        QTabBar::tab:hover { color: #dfe3ea; background: #2c313b; border-radius: 6px 6px 0 0; }
        QTabBar::tab:selected { color: #ffffff; border-bottom: 2px solid #4FC3F7; }
        QPushButton { background: #303541; border: 1px solid #3c4250; border-radius: 6px; padding: 5px 12px; }
        QPushButton:hover { background: #3a4050; border-color: #4FC3F7; }
        QPushButton:pressed { background: #2a2f3a; }
        QPushButton:checked { background: #2f6f8f; border-color: #4FC3F7; }
        QPushButton#primary { background: #2f7fa8; border: 0; color: white; font-weight: 600; padding: 7px 18px; }
        QPushButton#primary:hover { background: #3a93c0; }
        QPushButton#flat { background: transparent; border: 0; color: #4FC3F7; padding: 2px 6px; }
        QPushButton#flat:hover { text-decoration: underline; }
        QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QDateEdit { border: 1px solid #3c4250; border-radius: 5px;
                       padding: 3px 6px; background: #1e2128; }
        QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus { border-color: #4FC3F7; }
        QHeaderView::section { background: #2c313b; color: #c5ccd8; padding: 5px; border: 0;
                               border-bottom: 1px solid #3c4250; }
        QTableWidget { gridline-color: #2c313b; border: 1px solid #353b47; border-radius: 6px; }
        QFrame#guide { background: #232a35; border: 1px solid #2f3a4a; border-left: 3px solid #4FC3F7;
                       border-radius: 6px; }
        QFrame#card { background: #262b35; border: 1px solid #343b48; border-radius: 10px; }
        QFrame#card:hover { border-color: #4FC3F7; }
        QFrame#cardAccent { background: #1f3442; border: 1px solid #2f6f8f; border-radius: 10px; }
        QLabel#h1 { font-size: 20pt; font-weight: 600; color: #ffffff; }
        QLabel#h2 { font-size: 12pt; font-weight: 600; color: #dfe3ea; margin-top: 6px; }
        QLabel#muted { color: #9aa3b2; }
        QLabel#status { color: #81C784; }
        QLabel#warn { color: #FFB74D; background: #3a2f1f; border: 1px solid #6b5326; border-radius: 6px; padding: 6px 10px; }
        QScrollBar:vertical { background: transparent; width: 10px; }
        QScrollBar::handle:vertical { background: #3c4250; border-radius: 5px; min-height: 30px; }
        QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
        QScrollBar:horizontal { background: transparent; height: 10px; }
        QScrollBar::handle:horizontal { background: #3c4250; border-radius: 5px; min-width: 30px; }
    """)
    pg.setConfigOptions(background=BG, foreground=TEXT, antialias=False)
