"""QThread 기반 백그라운드 워커 — API 호출 시 UI 블로킹 방지."""

from typing import Any, Callable, Iterable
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


class ProgressWorker(QThread):
    """항목별 진행률을 보고하는 워커.

    fn(item) → result 를 items 각각에 호출하며 progress 시그널을 emit한다.
    """
    progress = Signal(int, int, str)  # current, total, label
    finished = Signal(list)           # list[dict]
    error = Signal(str)

    def __init__(
        self,
        items: list,
        fn: Callable[[Any], Any],
        label_fn: Callable[[Any], str] | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._items = items
        self._fn = fn
        self._label_fn = label_fn or (lambda x: str(x))
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        total = len(self._items)
        results: list = []
        try:
            for i, item in enumerate(self._items):
                if self._cancelled:
                    break
                self.progress.emit(i + 1, total, self._label_fn(item))
                result = self._fn(item)
                results.append(result)
            self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))
