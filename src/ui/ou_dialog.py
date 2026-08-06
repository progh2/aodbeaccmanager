"""조직 단위(OU) 트리 선택 다이얼로그."""

import logging
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QTreeWidget, QTreeWidgetItem,
    QPushButton, QDialogButtonBox, QLabel, QMessageBox,
)
from PySide6.QtCore import Qt

from config import AppConfig
import google_admin as ga
from ui.workers import Worker

logger = logging.getLogger(__name__)


def _build_tree(ou_list: list[dict]) -> dict[str, list[dict]]:
    """경로 기준으로 OU를 부모→자식 매핑."""
    children: dict[str, list[dict]] = {}
    for ou in ou_list:
        parent = ou.get("parentOrgUnitPath", "/")
        children.setdefault(parent, []).append(ou)
    return children


class OUDialog(QDialog):
    """OU 트리를 보여주고 경로 하나를 선택 반환."""

    def __init__(self, cfg: AppConfig, current_ou: str = "/", parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._current_ou = current_ou
        self._selected: str = current_ou
        self.setWindowTitle("조직 단위 선택")
        self.resize(420, 500)
        self._build_ui()
        self._load_ous()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("조직 단위를 선택하세요:"))

        self._tree = QTreeWidget()
        self._tree.setHeaderLabel("조직 단위")
        self._tree.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self._tree)

        self._selected_label = QLabel(f"선택: {self._current_ou}")
        self._selected_label.setStyleSheet("color: gray;")
        layout.addWidget(self._selected_label)

        btn_row = QHBoxLayout()
        self._move_btn = QPushButton("이 OU로 계정 이동")
        self._move_btn.setEnabled(False)
        btn_row.addWidget(self._move_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_ous(self) -> None:
        self._tree.clear()
        root = QTreeWidgetItem(self._tree, ["/  (루트)"])
        root.setData(0, Qt.ItemDataRole.UserRole, "/")

        w = Worker(lambda: ga.list_org_units(self._cfg))
        w.finished.connect(self._on_ous_loaded)
        w.error.connect(lambda e: QMessageBox.critical(self, "OU 로딩 실패", e))
        w.start()
        self._worker = w

    def _on_ous_loaded(self, ou_list: list[dict]) -> None:
        children = _build_tree(ou_list)
        root = self._tree.invisibleRootItem().child(0)
        self._add_children(root, "/", children)
        self._tree.expandAll()
        self._highlight_current(root)

    def _add_children(
        self, parent_item: QTreeWidgetItem, parent_path: str, children: dict
    ) -> None:
        for ou in children.get(parent_path, []):
            path = ou.get("orgUnitPath", "")
            name = ou.get("name", path.split("/")[-1])
            item = QTreeWidgetItem(parent_item, [name])
            item.setData(0, Qt.ItemDataRole.UserRole, path)
            self._add_children(item, path, children)

    def _highlight_current(self, item: QTreeWidgetItem) -> None:
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path == self._current_ou:
            self._tree.setCurrentItem(item)
        for i in range(item.childCount()):
            self._highlight_current(item.child(i))

    def _on_item_clicked(self, item: QTreeWidgetItem) -> None:
        path = item.data(0, Qt.ItemDataRole.UserRole) or "/"
        self._selected = path
        self._selected_label.setText(f"선택: {path}")
        self._move_btn.setEnabled(True)

    def selected_path(self) -> str:
        return self._selected


class OUMoveDialog(QDialog):
    """선택한 사용자들을 특정 OU로 일괄 이동하는 다이얼로그."""

    def __init__(self, cfg: AppConfig, emails: list[str], parent=None):
        super().__init__(parent)
        self._cfg = cfg
        self._emails = emails
        self._target_ou: str | None = None
        self.setWindowTitle(f"{len(emails)}명 조직 단위 이동")
        self.resize(450, 120)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"선택 계정 {len(self._emails)}명을 이동할 OU:"))

        row = QHBoxLayout()
        self._ou_label = QLabel("(선택 안 됨)")
        self._ou_label.setStyleSheet("font-weight: bold;")
        row.addWidget(self._ou_label)
        select_btn = QPushButton("OU 선택…")
        select_btn.clicked.connect(self._pick_ou)
        row.addWidget(select_btn)
        layout.addLayout(row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_ok)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _pick_ou(self) -> None:
        dlg = OUDialog(self._cfg, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._target_ou = dlg.selected_path()
            self._ou_label.setText(self._target_ou)

    def _on_ok(self) -> None:
        if not self._target_ou:
            QMessageBox.warning(self, "OU 미선택", "이동할 OU를 선택하세요.")
            return
        self.accept()

    def target_ou(self) -> str | None:
        return self._target_ou
