"""환경설정 다이얼로그 — API 자격증명 입력·저장."""

from pathlib import Path
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QTabWidget, QWidget,
    QDialogButtonBox, QFileDialog, QLabel, QMessageBox,
)
from PySide6.QtCore import Qt

from config import AppConfig, save_config
from ui.help_dialog import HelpDialog


class SettingsDialog(QDialog):
    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self.setWindowTitle("환경설정")
        self.resize(560, 420)
        self._cfg = cfg
        self._build_ui()
        self._load_values()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        # ── Google 탭
        google_widget = QWidget()
        gform = QFormLayout(google_widget)
        gform.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)

        self._sa_file = QLineEdit()
        self._sa_file.setPlaceholderText("credentials/google-sa.json")
        sa_btn = QPushButton("찾아보기")
        sa_btn.clicked.connect(self._browse_sa_file)
        sa_row = QHBoxLayout()
        sa_row.addWidget(self._sa_file)
        sa_row.addWidget(sa_btn)
        gform.addRow("서비스 계정 파일:", sa_row)

        self._admin_email = QLineEdit()
        self._admin_email.setPlaceholderText("admin@e-mirim.hs.kr")
        gform.addRow("관리자 이메일:", self._admin_email)

        self._domain = QLineEdit()
        self._domain.setPlaceholderText("e-mirim.hs.kr")
        gform.addRow("학교 도메인:", self._domain)

        tabs.addTab(google_widget, "Google Workspace")

        # ── Adobe 탭
        adobe_widget = QWidget()
        aform = QFormLayout(adobe_widget)

        self._client_id = QLineEdit()
        self._client_id.setPlaceholderText("OAuth Client ID")
        aform.addRow("Client ID:", self._client_id)

        self._client_secret = QLineEdit()
        self._client_secret.setEchoMode(QLineEdit.EchoMode.Password)
        self._client_secret.setPlaceholderText("Client Secret")
        aform.addRow("Client Secret:", self._client_secret)

        self._org_id = QLineEdit()
        self._org_id.setPlaceholderText("XXXXXXXX@AdobeOrg")
        aform.addRow("Org ID:", self._org_id)

        self._product_profile = QLineEdit()
        self._product_profile.setPlaceholderText("All Apps")
        aform.addRow("제품 프로필:", self._product_profile)

        self._country_code = QLineEdit()
        self._country_code.setPlaceholderText("KR")
        self._country_code.setMaxLength(2)
        aform.addRow("국가 코드:", self._country_code)

        tabs.addTab(adobe_widget, "Adobe Creative Cloud")

        layout.addWidget(tabs)

        # ── 하단 버튼
        note = QLabel("자격증명은 OS 키체인에 안전하게 저장됩니다.")
        note.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(note)

        btn_row = QHBoxLayout()
        help_btn = QPushButton("설정 도움말")
        help_btn.clicked.connect(self._open_help)
        btn_row.addWidget(help_btn)
        btn_row.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        btn_row.addWidget(buttons)
        layout.addLayout(btn_row)

    def _load_values(self) -> None:
        cfg = self._cfg
        self._sa_file.setText(cfg.google_service_account_file)
        self._admin_email.setText(cfg.google_admin_email)
        self._domain.setText(cfg.google_domain)
        self._client_id.setText(cfg.adobe_client_id)
        self._client_secret.setText(cfg.adobe_client_secret)
        self._org_id.setText(cfg.adobe_org_id)
        self._product_profile.setText(cfg.adobe_product_profile)
        self._country_code.setText(cfg.adobe_country_code)

    def _browse_sa_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "서비스 계정 JSON 선택", "", "JSON 파일 (*.json)"
        )
        if path:
            self._sa_file.setText(path)

    def _save(self) -> None:
        new_cfg = AppConfig(
            google_service_account_file=self._sa_file.text().strip(),
            google_admin_email=self._admin_email.text().strip(),
            google_domain=self._domain.text().strip() or "e-mirim.hs.kr",
            adobe_client_id=self._client_id.text().strip(),
            adobe_client_secret=self._client_secret.text().strip(),
            adobe_org_id=self._org_id.text().strip(),
            adobe_product_profile=self._product_profile.text().strip() or "All Apps",
            adobe_country_code=self._country_code.text().strip() or "KR",
        )
        try:
            save_config(new_cfg)
            self._cfg = new_cfg
            QMessageBox.information(self, "저장 완료", "설정이 저장되었습니다.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "저장 실패", str(e))

    def get_config(self) -> AppConfig:
        return self._cfg

    def _open_help(self) -> None:
        HelpDialog(self).exec()
