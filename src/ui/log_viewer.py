"""앱 내 로그 뷰어 다이얼로그 — wam.log 실시간 표시."""

import logging
from pathlib import Path

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QPlainTextEdit, QPushButton, QLabel, QFileDialog,
)
from PySide6.QtGui import QFont, QTextCharFormat, QColor, QTextCursor
from PySide6.QtCore import Qt, QTimer

_LOG_FILE = Path("wam.log")

_LEVEL_COLORS = {
    "[ERROR]": "#ff6b6b",
    "[WARN]": "#ffa94d",
    "[WARNING]": "#ffa94d",
    "[INFO]": "#74c0fc",
    "[DEBUG]": "#868e96",
}


class LogViewer(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("실행 로그")
        self.resize(780, 480)
        self._offset = 0
        self._build_ui()
        self._refresh()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh)
        self._timer.start(2000)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        info = QLabel(f"로그 파일: {_LOG_FILE.resolve()}")
        info.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(info)

        self._text = QPlainTextEdit()
        self._text.setReadOnly(True)
        font = QFont("Courier New" if __import__("sys").platform == "win32" else "Monaco")
        font.setPointSize(10)
        self._text.setFont(font)
        layout.addWidget(self._text)

        btn_row = QHBoxLayout()
        clear_btn = QPushButton("화면 지우기")
        clear_btn.clicked.connect(self._text.clear)
        save_btn = QPushButton("로그 저장…")
        save_btn.clicked.connect(self._save_log)
        close_btn = QPushButton("닫기")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(clear_btn)
        btn_row.addWidget(save_btn)
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _refresh(self) -> None:
        if not _LOG_FILE.exists():
            return
        try:
            with open(_LOG_FILE, encoding="utf-8", errors="replace") as f:
                f.seek(self._offset)
                new_text = f.read()
                self._offset = f.tell()
            if not new_text:
                return
            cursor = self._text.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            for line in new_text.splitlines(keepends=True):
                fmt = QTextCharFormat()
                for keyword, color in _LEVEL_COLORS.items():
                    if keyword in line:
                        fmt.setForeground(QColor(color))
                        break
                cursor.insertText(line, fmt)
            self._text.setTextCursor(cursor)
            self._text.ensureCursorVisible()
        except Exception:
            pass

    def _save_log(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "로그 저장", "wam_export.log", "Log (*.log *.txt)")
        if path and _LOG_FILE.exists():
            Path(path).write_bytes(_LOG_FILE.read_bytes())

    def closeEvent(self, event) -> None:
        self._timer.stop()
        super().closeEvent(event)
