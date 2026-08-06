"""Adobe Creative Cloud 관리 탭."""

import csv
import logging
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QLabel, QHeaderView, QMessageBox,
    QDialog, QFormLayout, QDialogButtonBox, QGroupBox, QProgressBar,
    QAbstractItemView, QSplitter, QListWidget, QFileDialog, QProgressDialog,
    QComboBox,
)
from PySide6.QtCore import Qt

from config import AppConfig
import adobe_umapi as au
from ui.workers import Worker
from ui.license_chart import LicenseOverview

logger = logging.getLogger(__name__)

_USER_COLS = ["이메일", "이름", "ID 유형", "상태", "제품 프로필"]
_LIC_COLS = ["제품 프로필", "총 시트", "사용 중", "잔여"]


class AdobeTab(QWidget):
    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._session: au.AdobeSession | None = None
        self._users: list[au.AdobeUser] = []
        self._licenses: list[au.LicenseInfo] = []
        self._worker: Worker | None = None
        self._build_ui()

    def set_config(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self._session = None  # 토큰 재취득

    def _get_session(self) -> au.AdobeSession:
        if self._session is None:
            self._session = au.AdobeSession(self._cfg)
        return self._session

    # ── UI 구성 ──────────────────────────────────────────────────
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 라이선스 현황 영역 (도넛 차트 + 테이블)
        lic_group = QGroupBox("라이선스 현황")
        lic_layout = QVBoxLayout(lic_group)

        self._lic_overview = LicenseOverview()
        lic_layout.addWidget(self._lic_overview)

        self._lic_table = QTableWidget(0, len(_LIC_COLS))
        self._lic_table.setHorizontalHeaderLabels(_LIC_COLS)
        self._lic_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._lic_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._lic_table.setMaximumHeight(120)
        self._lic_table.setSortingEnabled(True)
        lic_layout.addWidget(self._lic_table)
        layout.addWidget(lic_group)

        # 툴바
        toolbar = QHBoxLayout()
        refresh_btn = QPushButton("새로고침")
        refresh_btn.clicked.connect(self._load_all)
        add_btn = QPushButton("사용자 추가")
        add_btn.clicked.connect(self._add_user)
        edit_lic_btn = QPushButton("라이선스 수정")
        edit_lic_btn.clicked.connect(self._edit_license)
        bulk_lic_btn = QPushButton("일괄 라이선스")
        bulk_lic_btn.setToolTip("선택 사용자 일괄 라이선스 추가/제거")
        bulk_lic_btn.clicked.connect(self._bulk_edit_license)
        remove_btn = QPushButton("사용자 제거")
        remove_btn.clicked.connect(self._remove_users)
        csv_import_btn = QPushButton("CSV 가져오기")
        csv_import_btn.clicked.connect(self._import_csv)
        csv_export_btn = QPushButton("CSV 내보내기")
        csv_export_btn.clicked.connect(self._export_csv)
        for btn in (refresh_btn, add_btn, edit_lic_btn, bulk_lic_btn, remove_btn,
                    csv_import_btn, csv_export_btn):
            toolbar.addWidget(btn)
        toolbar.addStretch()
        self._status_label = QLabel("준비")
        toolbar.addWidget(self._status_label)
        layout.addLayout(toolbar)

        # 검색 + 필터
        search_row = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("이메일 또는 이름 검색…")
        self._search.textChanged.connect(self._apply_filters)
        search_row.addWidget(self._search)

        search_row.addWidget(QLabel("프로필:"))
        self._profile_filter = QComboBox()
        self._profile_filter.addItem("전체")
        self._profile_filter.setMinimumWidth(160)
        self._profile_filter.currentTextChanged.connect(self._apply_filters)
        search_row.addWidget(self._profile_filter)

        search_row.addWidget(QLabel("상태:"))
        self._status_filter = QComboBox()
        self._status_filter.addItems(["전체", "active", "inactive"])
        self._status_filter.currentTextChanged.connect(self._apply_filters)
        search_row.addWidget(self._status_filter)

        layout.addLayout(search_row)

        # 사용자 테이블
        self._table = QTableWidget(0, len(_USER_COLS))
        self._table.setHorizontalHeaderLabels(_USER_COLS)
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self._table)

    # ── 데이터 로딩 ──────────────────────────────────────────────
    def _load_all(self) -> None:
        if not self._cfg.is_adobe_ready():
            QMessageBox.warning(self, "설정 필요", "Adobe API 설정을 먼저 완료하세요.\n메뉴 → 환경설정")
            return
        self._set_status("데이터 로딩 중…")
        session = self._get_session()

        def _fetch():
            users = au.list_users(self._cfg, session)
            licenses = au.get_license_info(self._cfg, session)
            return users, licenses

        w = Worker(_fetch)
        w.finished.connect(self._on_all_loaded)
        w.error.connect(self._on_error)
        w.start()
        self._worker = w

    def _on_all_loaded(self, data: tuple) -> None:
        users, licenses = data
        self._users = users
        self._licenses = licenses
        self._populate_license_table(licenses)
        self._refresh_profile_filter(licenses)
        self._apply_filters()
        self._set_status(f"사용자 {len(users)}명")

    def _refresh_profile_filter(self, licenses: list[au.LicenseInfo]) -> None:
        current = self._profile_filter.currentText()
        self._profile_filter.blockSignals(True)
        self._profile_filter.clear()
        self._profile_filter.addItem("전체")
        for lic in licenses:
            self._profile_filter.addItem(lic.product_name)
        idx = self._profile_filter.findText(current)
        self._profile_filter.setCurrentIndex(max(0, idx))
        self._profile_filter.blockSignals(False)

    def _apply_filters(self) -> None:
        q = self._search.text().strip().lower()
        profile = self._profile_filter.currentText()
        status = self._status_filter.currentText()

        filtered = self._users
        if q:
            filtered = [
                u for u in filtered
                if q in u.email.lower() or q in (u.first_name + u.last_name).lower()
            ]
        if profile and profile != "전체":
            filtered = [u for u in filtered if profile in u.product_profiles]
        if status and status != "전체":
            filtered = [u for u in filtered if u.status.lower() == status.lower()]

        self._populate_user_table(filtered)
        self._set_status(f"표시: {len(filtered)} / 전체: {len(self._users)}명")

    def _populate_license_table(self, licenses: list[au.LicenseInfo]) -> None:
        self._lic_overview.update_licenses(licenses)

        self._lic_table.setRowCount(0)
        for lic in licenses:
            row = self._lic_table.rowCount()
            self._lic_table.insertRow(row)
            items = [lic.product_name, str(lic.total), str(lic.assigned), str(lic.available)]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                if col in (1, 2, 3):
                    item.setData(Qt.ItemDataRole.DisplayRole, int(text) if text.isdigit() else text)
                if col == 3 and lic.available == 0:
                    item.setForeground(Qt.GlobalColor.red)
                self._lic_table.setItem(row, col, item)

    def _populate_user_table(self, users: list[au.AdobeUser]) -> None:
        self._table.setRowCount(0)
        for u in users:
            row = self._table.rowCount()
            self._table.insertRow(row)
            items = [
                u.email,
                f"{u.last_name}{u.first_name}",
                u.identity_type,
                u.status,
                ", ".join(u.product_profiles),
            ]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, u.email)
                self._table.setItem(row, col, item)

    # ── Google → Adobe 연동 일괄 등록 ────────────────────────────
    def bulk_add_from_google(self, google_users: list) -> None:
        """google_tab.GoogleUser 목록을 받아 Adobe에 Federated ID로 일괄 등록."""
        if not self._cfg.is_adobe_ready():
            QMessageBox.warning(self, "설정 필요", "Adobe API 설정을 먼저 완료하세요.")
            return

        session = self._get_session()
        self._set_status(f"{len(google_users)}명 Adobe 등록 중…")

        progress_dlg = QProgressDialog(
            "Adobe 등록 중…", "취소", 0, len(google_users), self
        )
        progress_dlg.setWindowTitle("Google → Adobe 연동")
        progress_dlg.setMinimumDuration(0)
        progress_dlg.setValue(0)

        results: list[dict] = []
        cancelled = [False]

        def _process_one(i: int, gu) -> None:
            if cancelled[0]:
                return
            progress_dlg.setValue(i + 1)
            progress_dlg.setLabelText(f"등록 중: {gu.primary_email}")
            name = gu.full_name.strip()
            last = name[0] if len(name) >= 2 else name
            first = name[1:] if len(name) >= 2 else "-"
            status = au.add_user(
                self._cfg, session,
                email=gu.primary_email,
                first_name=first,
                last_name=last,
            )
            results.append({"email": gu.primary_email, "status": status})

        def _bulk():
            for i, gu in enumerate(google_users):
                if cancelled[0]:
                    break
                _process_one(i, gu)
            return results

        from ui.workers import Worker as _W
        w = _W(_bulk)
        w.finished.connect(lambda r: (
            progress_dlg.close(),
            self._on_bulk_sync_done(r),
        ))
        w.error.connect(self._on_error)
        progress_dlg.canceled.connect(lambda: cancelled.__setitem__(0, True))
        w.start()
        self._worker = w
        progress_dlg.exec()

    def _on_bulk_sync_done(self, results: list[dict]) -> None:
        ok = sum(1 for r in results if r["status"] == "created")
        skip = sum(1 for r in results if r["status"] == "skipped")
        fail = sum(1 for r in results if r["status"] == "failed")
        QMessageBox.information(
            self, "연동 완료",
            f"Adobe 등록 완료\n생성: {ok}  건너뜀: {skip}  실패: {fail}",
        )
        self._load_all()

    # ── CSV 가져오기 (일괄 등록) ──────────────────────────────────
    def _import_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "CSV 파일 선택", "", "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8-sig") as f:
                rows = list(__import__("csv").DictReader(f))
        except Exception as e:
            QMessageBox.critical(self, "CSV 오류", str(e))
            return

        reply = QMessageBox.question(
            self, "CSV 일괄 등록",
            f"{len(rows)}명을 Adobe에 등록하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        session = self._get_session()
        progress_dlg = QProgressDialog("Adobe 등록 중…", "취소", 0, len(rows), self)
        progress_dlg.setWindowTitle("CSV 일괄 등록")
        progress_dlg.setMinimumDuration(0)
        cancelled = [False]
        results = []

        def _bulk():
            for i, row in enumerate(rows):
                if cancelled[0]:
                    break
                progress_dlg.setValue(i + 1)
                progress_dlg.setLabelText(f"등록 중: {row.get('이메일', '')}")
                name = row.get("이름", "")
                last = name[0] if len(name) >= 2 else name
                first = name[1:] if len(name) >= 2 else "-"
                status = au.add_user(
                    self._cfg, session,
                    email=row.get("이메일", ""),
                    first_name=first,
                    last_name=last,
                    product_profile=row.get("제품프로필") or None,
                )
                results.append({**row, "adobe_status": status})
            return results

        w = Worker(_bulk)
        w.finished.connect(lambda r: (progress_dlg.close(), self._on_csv_import_done(r)))
        w.error.connect(self._on_error)
        progress_dlg.canceled.connect(lambda: cancelled.__setitem__(0, True))
        w.start()
        self._worker = w
        progress_dlg.exec()

    def _on_csv_import_done(self, results: list[dict]) -> None:
        from datetime import datetime
        from pathlib import Path
        out = Path(f"result_adobe_{datetime.now():%Y%m%d_%H%M%S}.csv")
        if results:
            import csv as _csv
            with open(out, "w", newline="", encoding="utf-8-sig") as f:
                writer = _csv.DictWriter(f, fieldnames=list(results[0].keys()))
                writer.writeheader()
                writer.writerows(results)
        ok = sum(1 for r in results if r.get("adobe_status") == "created")
        skip = sum(1 for r in results if r.get("adobe_status") == "skipped")
        fail = sum(1 for r in results if r.get("adobe_status") == "failed")
        QMessageBox.information(
            self, "CSV 등록 완료",
            f"생성: {ok}  건너뜀: {skip}  실패: {fail}\n결과: {out}",
        )
        self._load_all()

    # ── 일괄 라이선스 수정 ────────────────────────────────────────
    def _bulk_edit_license(self) -> None:
        emails = self._selected_emails()
        if not emails:
            QMessageBox.information(self, "선택 없음", "라이선스를 수정할 사용자를 선택하세요.")
            return
        dlg = LicenseEditDialog(
            current_profiles=[],
            available_profiles=[lic.product_name for lic in self._licenses],
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        add_profiles, remove_profiles = dlg.get_changes()
        if not add_profiles and not remove_profiles:
            return

        session = self._get_session()
        progress_dlg = QProgressDialog("라이선스 수정 중…", "취소", 0, len(emails), self)
        progress_dlg.setWindowTitle("일괄 라이선스 수정")
        progress_dlg.setMinimumDuration(0)
        cancelled = [False]

        def _bulk():
            results = {}
            for i, email in enumerate(emails):
                if cancelled[0]:
                    break
                progress_dlg.setValue(i + 1)
                progress_dlg.setLabelText(f"처리 중: {email}")
                results[email] = au.update_license(
                    self._cfg, session, email,
                    add_profiles=add_profiles or None,
                    remove_profiles=remove_profiles or None,
                )
            return results

        w = Worker(_bulk)
        w.finished.connect(lambda r: (
            progress_dlg.close(),
            self._set_status(f"일괄 수정 완료 ({sum(r.values())}/{len(r)})"),
            self._load_all(),
        ))
        w.error.connect(self._on_error)
        progress_dlg.canceled.connect(lambda: cancelled.__setitem__(0, True))
        w.start()
        self._worker = w
        progress_dlg.exec()

    # ── 사용자 추가 ───────────────────────────────────────────────
    def _add_user(self) -> None:
        dlg = AdobeUserFormDialog(self._cfg, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        data = dlg.get_data()
        session = self._get_session()
        self._set_status("사용자 추가 중…")

        def _add():
            return au.add_user(
                self._cfg, session,
                email=data["email"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                product_profile=data["profile"] or None,
            )

        w = Worker(_add)
        w.finished.connect(lambda r: (
            QMessageBox.information(
                self, "결과",
                {"created": "추가 완료", "skipped": "이미 존재", "failed": "추가 실패"}.get(r, r)
            ),
            self._load_all(),
        ))
        w.error.connect(self._on_error)
        w.start()
        self._worker = w

    # ── 라이선스 수정 ─────────────────────────────────────────────
    def _edit_license(self) -> None:
        email = self._selected_email()
        if not email:
            return
        user = next((u for u in self._users if u.email == email), None)
        dlg = LicenseEditDialog(
            current_profiles=user.product_profiles if user else [],
            available_profiles=[lic.product_name for lic in self._licenses],
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        add, remove = dlg.get_changes()
        session = self._get_session()

        def _update():
            return au.update_license(self._cfg, session, email, add_profiles=add, remove_profiles=remove)

        w = Worker(_update)
        w.finished.connect(lambda ok: (
            QMessageBox.information(self, "결과", "수정 완료" if ok else "수정 실패"),
            self._load_all(),
        ))
        w.error.connect(self._on_error)
        w.start()
        self._worker = w

    # ── 사용자 제거 ───────────────────────────────────────────────
    def _remove_users(self) -> None:
        emails = self._selected_emails()
        if not emails:
            return
        reply = QMessageBox.question(
            self, "제거 확인",
            f"선택한 {len(emails)}명을 Adobe 조직에서 제거하시겠습니까?\n계정은 삭제되지 않습니다.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        session = self._get_session()
        self._set_status(f"{len(emails)}명 제거 중…")

        def _remove():
            return {e: au.remove_user(self._cfg, session, e) for e in emails}

        w = Worker(_remove)
        w.finished.connect(lambda _: (self._set_status("제거 완료"), self._load_all()))
        w.error.connect(self._on_error)
        w.start()
        self._worker = w

    # ── CSV 내보내기 ──────────────────────────────────────────────
    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "CSV 저장", f"adobe_users_{datetime.now():%Y%m%d}.csv", "CSV (*.csv)"
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["이메일", "이름", "ID유형", "상태", "프로필"])
            for u in self._users:
                writer.writerow([
                    u.email, f"{u.last_name}{u.first_name}",
                    u.identity_type, u.status, "; ".join(u.product_profiles),
                ])
        QMessageBox.information(self, "내보내기 완료", f"저장: {path}")

    # ── 유틸 ──────────────────────────────────────────────────────
    def _selected_email(self) -> str | None:
        rows = self._table.selectedItems()
        if not rows:
            QMessageBox.information(self, "선택 없음", "사용자를 먼저 선택하세요.")
            return None
        return rows[0].data(Qt.ItemDataRole.UserRole)

    def _selected_emails(self) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for item in self._table.selectedItems():
            email = item.data(Qt.ItemDataRole.UserRole)
            if email and email not in seen:
                seen.add(email)
                result.append(email)
        return result

    def _set_status(self, msg: str) -> None:
        self._status_label.setText(msg)

    def _on_error(self, msg: str) -> None:
        self._set_status("오류 발생")
        QMessageBox.critical(self, "API 오류", msg)


class AdobeUserFormDialog(QDialog):
    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self.setWindowTitle("Adobe 사용자 추가")
        self.resize(380, 260)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._email = QLineEdit()
        self._email.setPlaceholderText(f"hong@{self._cfg.google_domain}")
        form.addRow("이메일:", self._email)

        self._last_name = QLineEdit()
        self._last_name.setPlaceholderText("홍")
        form.addRow("성:", self._last_name)

        self._first_name = QLineEdit()
        self._first_name.setPlaceholderText("길동")
        form.addRow("이름:", self._first_name)

        self._profile = QLineEdit()
        self._profile.setPlaceholderText(self._cfg.adobe_product_profile)
        form.addRow("제품 프로필:", self._profile)

        layout.addLayout(form)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _validate(self) -> None:
        if not self._email.text().strip():
            QMessageBox.warning(self, "입력 오류", "이메일을 입력하세요.")
            return
        self.accept()

    def get_data(self) -> dict[str, str]:
        return {
            "email": self._email.text().strip(),
            "last_name": self._last_name.text().strip(),
            "first_name": self._first_name.text().strip(),
            "profile": self._profile.text().strip(),
        }


class LicenseEditDialog(QDialog):
    def __init__(self, current_profiles: list[str], available_profiles: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("라이선스 수정")
        self.resize(380, 300)
        self._current = set(current_profiles)
        self._available = available_profiles
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("추가할 제품 프로필 (체크):"))
        self._add_list = QListWidget()
        self._add_list.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        for p in self._available:
            self._add_list.addItem(p)
        layout.addWidget(self._add_list)

        layout.addWidget(QLabel("제거할 제품 프로필 (체크):"))
        self._remove_list = QListWidget()
        self._remove_list.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        for p in self._current:
            self._remove_list.addItem(p)
        layout.addWidget(self._remove_list)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_changes(self) -> tuple[list[str], list[str]]:
        add = [item.text() for item in self._add_list.selectedItems()]
        remove = [item.text() for item in self._remove_list.selectedItems()]
        return add, remove
