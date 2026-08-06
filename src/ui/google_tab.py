"""Google Workspace 관리 탭."""

import csv
import logging
import re
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QLineEdit, QLabel, QHeaderView, QMessageBox,
    QDialog, QFormLayout, QDialogButtonBox, QComboBox, QFileDialog,
    QAbstractItemView, QMenu, QProgressDialog,
)
from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QColor

_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")
_PW_SPECIAL = re.compile(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?]")

from config import AppConfig
import google_admin as ga
from ui.workers import Worker, ProgressWorker
from ui.ou_dialog import OUDialog, OUMoveDialog

logger = logging.getLogger(__name__)

_COLS = ["이름", "이메일", "조직 단위", "최근 로그인", "상태"]


class GoogleTab(QWidget):
    sync_to_adobe = Signal(list)  # list[ga.GoogleUser]

    def __init__(self, cfg: AppConfig, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._users: list[ga.GoogleUser] = []
        self._worker: Worker | None = None
        self._build_ui()

    def set_config(self, cfg: AppConfig) -> None:
        self._cfg = cfg

    # ── UI 구성 ──────────────────────────────────────────────────
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 검색 바
        search_row = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("이름 또는 이메일 검색…")
        self._search.returnPressed.connect(self._on_search)
        search_row.addWidget(self._search)
        refresh_btn = QPushButton("새로고침")
        refresh_btn.clicked.connect(self._load_users)
        search_row.addWidget(refresh_btn)
        layout.addLayout(search_row)

        # 툴바
        toolbar = QHBoxLayout()
        create_btn = QPushButton("계정 생성")
        create_btn.clicked.connect(self._create_user)
        edit_btn = QPushButton("계정 수정")
        edit_btn.clicked.connect(self._edit_user)
        delete_btn = QPushButton("계정 삭제")
        delete_btn.clicked.connect(self._delete_users)
        ou_btn = QPushButton("OU 이동")
        ou_btn.clicked.connect(self._move_ou)
        adobe_sync_btn = QPushButton("→ Adobe 등록")
        adobe_sync_btn.setToolTip("선택한 계정을 Adobe Creative Cloud에 일괄 등록")
        adobe_sync_btn.clicked.connect(self._sync_to_adobe)
        csv_import_btn = QPushButton("CSV 가져오기")
        csv_import_btn.clicked.connect(self._import_csv)
        csv_export_btn = QPushButton("CSV 내보내기")
        csv_export_btn.clicked.connect(self._export_csv)
        for btn in (create_btn, edit_btn, delete_btn, ou_btn, adobe_sync_btn, csv_import_btn, csv_export_btn):
            toolbar.addWidget(btn)
        toolbar.addStretch()
        self._status_label = QLabel("준비")
        toolbar.addWidget(self._status_label)
        layout.addLayout(toolbar)

        # 테이블
        self._table = QTableWidget(0, len(_COLS))
        self._table.setHorizontalHeaderLabels(_COLS)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setSortingEnabled(True)
        self._table.horizontalHeader().setSectionsClickable(True)
        self._table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._table.customContextMenuRequested.connect(self._context_menu)
        layout.addWidget(self._table)

    # ── 데이터 로딩 ──────────────────────────────────────────────
    def _load_users(self) -> None:
        if not self._cfg.is_google_ready():
            QMessageBox.warning(self, "설정 필요", "Google API 설정을 먼저 완료하세요.\n메뉴 → 환경설정")
            return
        self._set_status("사용자 목록 로딩 중…")
        query = self._search.text().strip()
        self._worker = Worker(lambda: ga.list_users(self._cfg, query))
        self._worker.finished.connect(self._on_users_loaded)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_users_loaded(self, users: list[ga.GoogleUser]) -> None:
        self._users = users
        self._populate_table(users)
        self._set_status(f"총 {len(users)}명")

    def _on_search(self) -> None:
        q = self._search.text().strip().lower()
        filtered = [
            u for u in self._users
            if q in u.primary_email.lower() or q in u.full_name.lower()
        ] if q else self._users
        self._populate_table(filtered)

    def _populate_table(self, users: list[ga.GoogleUser]) -> None:
        self._table.setRowCount(0)
        for u in users:
            row = self._table.rowCount()
            self._table.insertRow(row)
            items = [
                u.full_name,
                u.primary_email,
                u.org_unit_path,
                u.last_login[:10] if u.last_login else "-",
                "정지" if u.suspended else "활성",
            ]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, u.primary_email)
                if u.suspended:
                    item.setForeground(QColor("#888"))
                self._table.setItem(row, col, item)

    # ── 계정 생성 ─────────────────────────────────────────────────
    def _create_user(self) -> None:
        dlg = UserFormDialog(self._cfg, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()
            self._set_status("계정 생성 중…")

            def _create():
                return ga.create_user(
                    self._cfg,
                    email=data["email"],
                    full_name=data["name"],
                    temp_password=data["password"],
                    org_unit_path=data["ou"],
                )

            w = Worker(_create)
            w.finished.connect(lambda r: self._on_create_done(r, data["email"]))
            w.error.connect(self._on_error)
            w.start()
            self._worker = w

    def _on_create_done(self, result: str, email: str) -> None:
        msgs = {"created": f"{email} 계정이 생성되었습니다.", "skipped": f"{email}는 이미 존재합니다.", "failed": f"{email} 생성에 실패했습니다."}
        QMessageBox.information(self, "계정 생성", msgs.get(result, result))
        self._load_users()

    # ── 계정 수정 ─────────────────────────────────────────────────
    def _edit_user(self) -> None:
        email = self._selected_email()
        if not email:
            return
        user = next((u for u in self._users if u.primary_email == email), None)
        if not user:
            return
        dlg = UserFormDialog(self._cfg, user=user, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            data = dlg.get_data()

            def _update():
                return ga.update_user(
                    self._cfg,
                    email=email,
                    full_name=data["name"],
                    org_unit_path=data["ou"],
                    new_password=data["password"] or None,
                )

            w = Worker(_update)
            w.finished.connect(lambda ok: (
                QMessageBox.information(self, "수정", "수정 완료" if ok else "수정 실패"),
                self._load_users(),
            ))
            w.error.connect(self._on_error)
            w.start()
            self._worker = w

    # ── 계정 삭제 ─────────────────────────────────────────────────
    def _delete_users(self) -> None:
        emails = self._selected_emails()
        if not emails:
            return
        reply = QMessageBox.question(
            self, "삭제 확인",
            f"선택한 {len(emails)}개의 계정을 삭제하시겠습니까?\n이 작업은 되돌릴 수 없습니다.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._set_status(f"{len(emails)}개 계정 삭제 중…")

        def _delete():
            results = {}
            for email in emails:
                results[email] = ga.delete_user(self._cfg, email)
            return results

        w = Worker(_delete)
        w.finished.connect(lambda r: (self._set_status("삭제 완료"), self._load_users()))
        w.error.connect(self._on_error)
        w.start()
        self._worker = w

    # ── Adobe 연동 ────────────────────────────────────────────────
    def _sync_to_adobe(self) -> None:
        users = [u for u in self._users if u.primary_email in set(self._selected_emails())]
        if not users:
            QMessageBox.information(self, "선택 없음", "Adobe에 등록할 계정을 먼저 선택하세요.")
            return
        reply = QMessageBox.question(
            self, "Adobe 연동 등록",
            f"선택한 {len(users)}명을 Adobe Creative Cloud에 등록하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.sync_to_adobe.emit(users)

    # ── OU 이동 ───────────────────────────────────────────────────
    def _move_ou(self) -> None:
        emails = self._selected_emails()
        if not emails:
            return
        dlg = OUMoveDialog(self._cfg, emails, parent=self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        target = dlg.target_ou()
        if not target:
            return

        self._set_status(f"{len(emails)}명 OU 이동 중…")

        def _move():
            results = {}
            for email in emails:
                results[email] = ga.update_user(self._cfg, email, org_unit_path=target)
            return results

        w = Worker(_move)
        w.finished.connect(lambda r: (
            self._set_status(f"OU 이동 완료 ({sum(r.values())}/{len(r)})"),
            self._load_users(),
        ))
        w.error.connect(self._on_error)
        w.start()
        self._worker = w

    # ── CSV 처리 ──────────────────────────────────────────────────
    def _import_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "CSV 파일 선택", "", "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                students = list(reader)
        except Exception as e:
            QMessageBox.critical(self, "CSV 오류", str(e))
            return

        reply = QMessageBox.question(
            self, "일괄 생성",
            f"CSV에서 {len(students)}개 계정을 생성하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._set_status(f"{len(students)}개 계정 생성 중…")

        progress_dlg = QProgressDialog(
            "계정 생성 중…", "취소", 0, len(students), self
        )
        progress_dlg.setWindowTitle("CSV 일괄 생성")
        progress_dlg.setMinimumDuration(0)
        progress_dlg.setValue(0)

        def _process(s: dict) -> dict:
            ou = f"/{s.get('학과', '')}/{s.get('학년', '')}학년"
            status = ga.create_user(
                self._cfg,
                email=s.get("이메일", ""),
                full_name=s.get("이름", ""),
                temp_password=s.get("임시비밀번호", ""),
                org_unit_path=ou,
            )
            return {**s, "google_status": status}

        pw = ProgressWorker(
            students,
            _process,
            label_fn=lambda s: s.get("이메일", ""),
        )
        pw.progress.connect(
            lambda cur, tot, lbl: (
                progress_dlg.setValue(cur),
                progress_dlg.setLabelText(f"처리 중: {lbl}  ({cur}/{tot})"),
            )
        )
        pw.finished.connect(
            lambda results: (progress_dlg.close(), self._on_bulk_done(results))
        )
        pw.error.connect(self._on_error)
        progress_dlg.canceled.connect(pw.cancel)
        pw.start()
        self._worker = pw
        progress_dlg.exec()

    def _on_bulk_done(self, results: list[dict]) -> None:
        out_path = Path(f"result_{datetime.now():%Y%m%d_%H%M%S}.csv")
        keys = list(results[0].keys()) if results else []
        with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(results)
        ok = sum(1 for r in results if r.get("google_status") == "created")
        skip = sum(1 for r in results if r.get("google_status") == "skipped")
        fail = sum(1 for r in results if r.get("google_status") == "failed")
        QMessageBox.information(
            self, "일괄 생성 완료",
            f"생성: {ok}  건너뜀: {skip}  실패: {fail}\n결과: {out_path}",
        )
        self._load_users()

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "CSV 저장", f"google_users_{datetime.now():%Y%m%d}.csv", "CSV (*.csv)"
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["이름", "이메일", "조직단위", "최근로그인", "상태"])
            for u in self._users:
                writer.writerow([
                    u.full_name, u.primary_email, u.org_unit_path,
                    u.last_login[:10] if u.last_login else "",
                    "정지" if u.suspended else "활성",
                ])
        QMessageBox.information(self, "내보내기 완료", f"저장: {path}")

    # ── 컨텍스트 메뉴 ─────────────────────────────────────────────
    def _context_menu(self, pos: QPoint) -> None:
        email = self._selected_email()
        if not email:
            return
        menu = QMenu(self)
        menu.addAction("비밀번호 초기화", lambda: self._reset_password(email))
        menu.addAction("계정 정지/활성", lambda: self._toggle_suspend(email))
        menu.exec(self._table.viewport().mapToGlobal(pos))

    def _reset_password(self, email: str) -> None:
        from PySide6.QtWidgets import QInputDialog
        pw, ok = QInputDialog.getText(self, "비밀번호 초기화", "새 임시 비밀번호:", QLineEdit.EchoMode.Password)
        if ok and pw:
            ga.update_user(self._cfg, email, new_password=pw)
            QMessageBox.information(self, "완료", "비밀번호가 초기화되었습니다.")

    def _toggle_suspend(self, email: str) -> None:
        user = next((u for u in self._users if u.primary_email == email), None)
        if not user:
            return
        ga.update_user(self._cfg, email, suspended=not user.suspended)
        self._load_users()

    # ── 유틸 ──────────────────────────────────────────────────────
    def _selected_email(self) -> str | None:
        rows = self._table.selectedItems()
        if not rows:
            QMessageBox.information(self, "선택 없음", "계정을 먼저 선택하세요.")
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


class UserFormDialog(QDialog):
    def __init__(self, cfg: AppConfig, user: ga.GoogleUser | None = None, parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._user = user
        self.setWindowTitle("계정 생성" if user is None else "계정 수정")
        self.resize(400, 300)
        self._build_ui()
        if user:
            self._load_user(user)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._name = QLineEdit()
        self._name.setPlaceholderText("홍길동")
        form.addRow("이름:", self._name)

        self._email = QLineEdit()
        self._email.setPlaceholderText(f"hong@{self._cfg.google_domain}")
        form.addRow("이메일:", self._email)

        self._password = QLineEdit()
        self._password.setEchoMode(QLineEdit.EchoMode.Password)
        placeholder = "임시 비밀번호" if self._user is None else "변경 시에만 입력"
        self._password.setPlaceholderText(placeholder)
        form.addRow("비밀번호:", self._password)

        self._ou = QLineEdit()
        self._ou.setPlaceholderText("/소프트웨어과/1학년")
        form.addRow("조직 단위:", self._ou)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_user(self, user: ga.GoogleUser) -> None:
        self._name.setText(user.full_name)
        self._email.setText(user.primary_email)
        self._email.setReadOnly(True)
        self._ou.setText(user.org_unit_path)

    def _validate(self) -> None:
        name = self._name.text().strip()
        email = self._email.text().strip()
        pw = self._password.text()

        if not name:
            QMessageBox.warning(self, "입력 오류", "이름을 입력하세요.")
            return

        if not email:
            QMessageBox.warning(self, "입력 오류", "이메일을 입력하세요.")
            return
        if not _EMAIL_RE.match(email):
            QMessageBox.warning(self, "입력 오류", f"유효하지 않은 이메일 형식입니다:\n{email}")
            return
        domain = self._cfg.google_domain
        if domain and not email.lower().endswith(f"@{domain.lower()}"):
            QMessageBox.warning(
                self, "도메인 불일치",
                f"이메일이 학교 도메인(@{domain})과 다릅니다.\n계속 진행하려면 OK를 누르세요.",
            )
            # 경고만 표시, 중단하지 않음

        if self._user is None:
            if not pw:
                QMessageBox.warning(self, "입력 오류", "비밀번호를 입력하세요.")
                return
            errors = []
            if len(pw) < 8:
                errors.append("• 8자 이상")
            if not _PW_SPECIAL.search(pw):
                errors.append("• 특수문자 포함 (!@#$% 등)")
            if errors:
                QMessageBox.warning(
                    self, "비밀번호 오류",
                    "비밀번호가 조건을 충족하지 않습니다:\n" + "\n".join(errors),
                )
                return

        self.accept()

    def get_data(self) -> dict[str, str]:
        return {
            "name": self._name.text().strip(),
            "email": self._email.text().strip(),
            "password": self._password.text(),
            "ou": self._ou.text().strip() or "/",
        }
