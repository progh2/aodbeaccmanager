"""메인 윈도우."""

import logging
import sys

from PySide6.QtWidgets import (
    QMainWindow, QTabWidget, QStatusBar, QMenuBar, QMenu,
    QMessageBox, QApplication,
)
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt

from config import AppConfig, load_config
from ui.google_tab import GoogleTab
from ui.adobe_tab import AdobeTab
from ui.settings_dialog import SettingsDialog
from ui.theme import apply_theme, is_system_dark

logger = logging.getLogger(__name__)

APP_NAME = "Workspace & Adobe Manager"
APP_VERSION = "0.1.0"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self._cfg = load_config()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.resize(1100, 700)
        self._build_menu()
        self._build_central()
        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._check_config()

    # ── 메뉴 ──────────────────────────────────────────────────────
    def _build_menu(self) -> None:
        menu_bar = self.menuBar()

        # 파일
        file_menu = menu_bar.addMenu("파일")
        quit_action = QAction("종료", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(QApplication.quit)
        file_menu.addAction(quit_action)

        # 편집
        edit_menu = menu_bar.addMenu("편집")
        settings_action = QAction("환경설정…", self)
        settings_action.setShortcut("Ctrl+,")
        settings_action.triggered.connect(self._open_settings)
        edit_menu.addAction(settings_action)

        # 보기
        view_menu = menu_bar.addMenu("보기")
        self._dark_action = QAction("다크 모드", self, checkable=True)
        self._dark_action.setChecked(is_system_dark())
        self._dark_action.triggered.connect(self._toggle_theme)
        view_menu.addAction(self._dark_action)

        # 도움말
        help_menu = menu_bar.addMenu("도움말")
        about_action = QAction("정보", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    # ── 중앙 위젯 ────────────────────────────────────────────────
    def _build_central(self) -> None:
        self._tabs = QTabWidget()
        self._google_tab = GoogleTab(self._cfg)
        self._adobe_tab = AdobeTab(self._cfg)
        self._tabs.addTab(self._google_tab, "Google Workspace")
        self._tabs.addTab(self._adobe_tab, "Adobe Creative Cloud")
        self.setCentralWidget(self._tabs)

        # Google → Adobe 연동 신호 연결
        self._google_tab.sync_to_adobe.connect(self._on_sync_to_adobe)

    def _on_sync_to_adobe(self, users: list) -> None:
        """Google 탭에서 선택한 사용자를 Adobe 탭으로 전달해 일괄 등록."""
        self._tabs.setCurrentWidget(self._adobe_tab)
        self._adobe_tab.bulk_add_from_google(users)

    # ── 설정 ──────────────────────────────────────────────────────
    def _open_settings(self) -> None:
        dlg = SettingsDialog(self._cfg, parent=self)
        if dlg.exec():
            self._cfg = dlg.get_config()
            self._google_tab.set_config(self._cfg)
            self._adobe_tab.set_config(self._cfg)
            self._check_config()

    def _check_config(self) -> None:
        google_ok = self._cfg.is_google_ready()
        adobe_ok = self._cfg.is_adobe_ready()
        parts = []
        if not google_ok:
            parts.append("Google 미설정")
        if not adobe_ok:
            parts.append("Adobe 미설정")

        if parts:
            self._status.showMessage(
                f"⚠ {' / '.join(parts)}  —  메뉴 → 환경설정에서 API 키를 입력하세요."
            )
        else:
            self._status.showMessage("API 연결 준비 완료")

    def _toggle_theme(self) -> None:
        from PySide6.QtWidgets import QApplication
        apply_theme(QApplication.instance(), self._dark_action.isChecked())

    # ── 정보 ──────────────────────────────────────────────────────
    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            f"{APP_NAME} 정보",
            f"<b>{APP_NAME}</b> v{APP_VERSION}<br><br>"
            "Google Workspace + Adobe Creative Cloud 통합 관리 도구<br><br>"
            "MIT License<br>"
            "<a href='https://github.com/progh2/aodbeaccmanager'>"
            "github.com/progh2/aodbeaccmanager</a>",
        )
