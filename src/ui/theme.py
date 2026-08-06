"""앱 전역 QSS 테마 — 밝은/어두운 모드."""

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPalette, QColor
from PySide6.QtCore import Qt


_QSS_LIGHT = """
QMainWindow, QDialog { background: #f5f5f5; }
QTabWidget::pane { border: 1px solid #d0d0d0; background: #ffffff; }
QTabBar::tab {
    background: #e8e8e8; border: 1px solid #c8c8c8;
    padding: 6px 14px; margin-right: 2px; border-radius: 4px 4px 0 0;
}
QTabBar::tab:selected { background: #ffffff; border-bottom: 1px solid #ffffff; font-weight: bold; }
QTabBar::tab:hover { background: #d8d8d8; }
QPushButton {
    background: #0078d4; color: white;
    border: none; padding: 5px 14px; border-radius: 4px; font-size: 13px;
}
QPushButton:hover { background: #0063b1; }
QPushButton:pressed { background: #004f8c; }
QPushButton:disabled { background: #c0c0c0; color: #808080; }
QTableWidget { gridline-color: #e0e0e0; selection-background-color: #cce4f7; }
QHeaderView::section {
    background: #f0f0f0; border: none; border-bottom: 1px solid #d0d0d0;
    padding: 4px; font-weight: bold;
}
QLineEdit, QComboBox {
    border: 1px solid #c0c0c0; border-radius: 4px; padding: 4px 8px;
    background: #ffffff;
}
QLineEdit:focus, QComboBox:focus { border-color: #0078d4; }
QGroupBox {
    font-weight: bold; border: 1px solid #d0d0d0;
    border-radius: 6px; margin-top: 8px; padding: 8px;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QStatusBar { background: #e8e8e8; color: #444444; }
"""

_QSS_DARK = """
QMainWindow, QDialog { background: #1e1e1e; color: #d4d4d4; }
QTabWidget::pane { border: 1px solid #3c3c3c; background: #252526; }
QTabBar::tab {
    background: #2d2d30; border: 1px solid #3c3c3c; color: #cccccc;
    padding: 6px 14px; margin-right: 2px; border-radius: 4px 4px 0 0;
}
QTabBar::tab:selected { background: #252526; border-bottom: 1px solid #252526; font-weight: bold; color: #ffffff; }
QTabBar::tab:hover { background: #3e3e42; }
QPushButton {
    background: #0e639c; color: white;
    border: none; padding: 5px 14px; border-radius: 4px; font-size: 13px;
}
QPushButton:hover { background: #1177bb; }
QPushButton:pressed { background: #0a4f7e; }
QPushButton:disabled { background: #3c3c3c; color: #666666; }
QTableWidget { background: #1e1e1e; color: #d4d4d4; gridline-color: #3c3c3c;
               selection-background-color: #264f78; }
QHeaderView::section {
    background: #2d2d30; color: #cccccc; border: none;
    border-bottom: 1px solid #3c3c3c; padding: 4px; font-weight: bold;
}
QLineEdit, QComboBox {
    background: #3c3c3c; color: #d4d4d4;
    border: 1px solid #555555; border-radius: 4px; padding: 4px 8px;
}
QLineEdit:focus, QComboBox:focus { border-color: #0e639c; }
QGroupBox {
    color: #cccccc; font-weight: bold; border: 1px solid #3c3c3c;
    border-radius: 6px; margin-top: 8px; padding: 8px;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QStatusBar { background: #007acc; color: #ffffff; }
QLabel { color: #d4d4d4; }
QDialog { background: #252526; color: #d4d4d4; }
"""


def apply_theme(app: QApplication, dark: bool) -> None:
    app.setStyleSheet(_QSS_DARK if dark else _QSS_LIGHT)


def is_system_dark() -> bool:
    """시스템이 다크 모드인지 간단히 판별."""
    palette = QApplication.palette()
    bg = palette.color(QPalette.ColorRole.Window)
    return bg.lightness() < 128
