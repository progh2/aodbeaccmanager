"""Adobe 라이선스 현황 도넛 차트 — QPainter 기반 커스텀 위젯."""

import math
from PySide6.QtWidgets import QWidget, QSizePolicy
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QFontMetrics

from adobe_umapi import LicenseInfo

_PALETTE = [
    QColor("#4e79a7"), QColor("#f28e2b"), QColor("#e15759"),
    QColor("#76b7b2"), QColor("#59a14f"), QColor("#edc948"),
    QColor("#b07aa1"), QColor("#ff9da7"), QColor("#9c755f"),
]
_USED_COLOR = QColor("#e15759")
_FREE_COLOR = QColor("#76b7b2")
_EMPTY_COLOR = QColor("#cccccc")
_TEXT_COLOR = QColor("#333333")
_TEXT_DARK = QColor("#dddddd")


class DonutChart(QWidget):
    """단일 LicenseInfo 를 도넛 차트로 표시."""

    def __init__(self, info: LicenseInfo | None = None, parent=None):
        super().__init__(parent)
        self._info = info
        self.setMinimumSize(160, 160)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_info(self, info: LicenseInfo) -> None:
        self._info = info
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        size = min(w, h) - 20
        x = (w - size) / 2
        y = (h - size) / 2
        rect = QRectF(x, y, size, size)

        if self._info is None or self._info.total == 0:
            painter.setPen(QPen(_EMPTY_COLOR, 2))
            painter.setBrush(_EMPTY_COLOR)
            painter.drawEllipse(rect)
            self._draw_center_text(painter, rect, "데이터\n없음")
            return

        total = self._info.total
        used = min(self._info.assigned, total)
        free = total - used
        used_angle = int(360 * used / total * 16)
        free_angle = 360 * 16 - used_angle

        # 도넛 (사용)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(_USED_COLOR)
        painter.drawPie(rect, 90 * 16, -used_angle)

        # 도넛 (잔여)
        painter.setBrush(_FREE_COLOR)
        painter.drawPie(rect, 90 * 16 - used_angle, -free_angle)

        # 내부 구멍 (흰색 or 배경색)
        hole_margin = size * 0.32
        hole_rect = rect.adjusted(hole_margin, hole_margin, -hole_margin, -hole_margin)
        bg = self.palette().window().color()
        painter.setBrush(bg)
        painter.drawEllipse(hole_rect)

        # 중앙 텍스트
        pct = int(used / total * 100) if total else 0
        self._draw_center_text(painter, rect, f"{pct}%\n사용")

        # 범례
        lx = int(x + size + 10)
        ly = int(y + size / 2 - 20)
        self._draw_legend(painter, lx, ly, _USED_COLOR, f"사용 {used}")
        self._draw_legend(painter, lx, ly + 22, _FREE_COLOR, f"잔여 {free}")

    def _draw_center_text(self, painter: QPainter, rect: QRectF, text: str) -> None:
        dark = self.palette().window().color().lightness() < 128
        color = _TEXT_DARK if dark else _TEXT_COLOR
        font = QFont()
        font.setPointSize(10)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

    def _draw_legend(
        self, painter: QPainter, x: int, y: int, color: QColor, label: str
    ) -> None:
        dark = self.palette().window().color().lightness() < 128
        text_color = _TEXT_DARK if dark else _TEXT_COLOR
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(x, y, 12, 12)
        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)
        painter.setPen(QPen(text_color))
        painter.drawText(x + 16, y + 11, label)


class LicenseOverview(QWidget):
    """모든 제품 프로필의 도넛 차트를 가로로 나열."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._charts: list[DonutChart] = []
        from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QScrollArea, QFrame
        self._scroll = QScrollArea(self)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)

        self._container = QWidget()
        self._layout = QHBoxLayout(self._container)
        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.setSpacing(16)
        self._scroll.setWidget(self._container)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._scroll)
        self.setFixedHeight(200)

    def update_licenses(self, licenses: list[LicenseInfo]) -> None:
        from PySide6.QtWidgets import QVBoxLayout, QLabel

        # 기존 차트 제거
        for chart in self._charts:
            chart.deleteLater()
        self._charts.clear()
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for lic in licenses:
            cell = QWidget()
            cell_layout = QVBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(2)

            chart = DonutChart(lic)
            chart.setFixedSize(150, 140)
            cell_layout.addWidget(chart)

            label = QLabel(lic.product_name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            label.setMaximumWidth(150)
            cell_layout.addWidget(label)

            self._layout.addWidget(cell)
            self._charts.append(chart)

        self._layout.addStretch()
