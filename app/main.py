from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.logging_config import configure_logging
from app.services.hotkeys import HotkeysService
from app.services.text_injector import TextInjector
from app.storage.binds_store import BindsStore
from app.ui.main_window import MainWindow


def run() -> int:
    configure_logging()

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    window = MainWindow(
        store=BindsStore(),
        hotkeys_service=HotkeysService(),
        text_injector=TextInjector(),
    )
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
