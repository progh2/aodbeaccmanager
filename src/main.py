"""WAM — Workspace & Adobe Manager 진입점."""

import logging
import sys
from pathlib import Path

# src/ 하위에서 실행 시 부모 경로를 Python path에 추가
sys.path.insert(0, str(Path(__file__).parent))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from ui.main_window import MainWindow
from ui.theme import apply_theme, is_system_dark

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("wam.log", encoding="utf-8"),
    ],
)


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Workspace & Adobe Manager")
    app.setOrganizationName("WAM")
    app.setApplicationVersion("0.1.0")

    # 고해상도 디스플레이 대응
    app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)

    apply_theme(app, is_system_dark())
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
