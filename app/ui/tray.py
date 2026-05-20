from __future__ import annotations

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QStyle, QSystemTrayIcon, QWidget


class TrayController(QObject):
    open_requested = Signal()
    toggle_requested = Signal()
    exit_requested = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._available = QSystemTrayIcon.isSystemTrayAvailable()
        self._tray = QSystemTrayIcon(parent)
        icon = parent.style().standardIcon(QStyle.SP_FileDialogDetailedView)
        self._tray.setIcon(icon if isinstance(icon, QIcon) else QIcon())
        self._tray.setToolTip("Text Binder")

        menu = QMenu(parent)
        self._open_action = QAction("Открыть", menu)
        self._toggle_action = QAction("Выключить бинды", menu)
        self._exit_action = QAction("Выход", menu)

        menu.addAction(self._open_action)
        menu.addAction(self._toggle_action)
        menu.addSeparator()
        menu.addAction(self._exit_action)

        self._tray.setContextMenu(menu)
        self._open_action.triggered.connect(self.open_requested.emit)
        self._toggle_action.triggered.connect(self.toggle_requested.emit)
        self._exit_action.triggered.connect(self.exit_requested.emit)
        self._tray.activated.connect(self._on_activated)

    @property
    def is_available(self) -> bool:
        return self._available

    def show(self) -> None:
        if not self._available:
            return
        self._tray.show()

    def show_minimized_notice(self) -> None:
        if not self._available:
            return
        self._tray.showMessage(
            "Text Binder",
            "Приложение продолжает работать в трее.",
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )

    def set_active(self, enabled: bool) -> None:
        self._toggle_action.setText("Выключить бинды" if enabled else "Включить бинды")

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_requested.emit()
