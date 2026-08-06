"""QThread 기반 백그라운드 워커 — API 호출 시 UI 블로킹 방지."""

from typing import Any, Callable
from PySide6.QtCore import QThread, Signal


class Worker(QThread):
    finished = Signal(object)   # 성공 결과
    error = Signal(str)         # 오류 메시지

    def __init__(self, fn: Callable[[], Any], parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            result = self._fn()
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))
