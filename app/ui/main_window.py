from __future__ import annotations

import logging
from collections import Counter

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.models.bind import Bind
from app.services.hotkeys import HotkeysService
from app.services.text_injector import TextInjector
from app.storage.binds_store import BindsStore
from app.ui.tray import TrayController


LOGGER = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(
        self,
        store: BindsStore,
        hotkeys_service: HotkeysService,
        text_injector: TextInjector,
    ) -> None:
        super().__init__()
        self.setWindowTitle("Text Binder")
        self.resize(720, 420)

        self._store = store
        self._hotkeys = hotkeys_service
        self._injector = text_injector
        self._binds: list[Bind] = self._store.load()
        self._first_tray_notice_shown = False
        self._is_exiting = False

        self._tray = TrayController(self)
        self._tray.open_requested.connect(self.show_and_raise)
        self._tray.toggle_requested.connect(self.toggle_all_binds)
        self._tray.exit_requested.connect(self.exit_app)
        self._tray.show()
        if not self._tray.is_available:
            QMessageBox.warning(
                self,
                "Системный трей недоступен",
                "Системный трей недоступен. При закрытии окно завершит приложение.",
            )

        self._build_ui()
        self._refresh_list()
        self._safe_reload_hotkeys_on_startup()
        self._update_active_state_labels()

    def _build_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)

        outer_layout = QHBoxLayout()
        root.setLayout(outer_layout)

        self.binds_list = QListWidget()
        self.binds_list.currentRowChanged.connect(self._load_selected_bind)
        outer_layout.addWidget(self.binds_list, stretch=2)

        editor_layout = QVBoxLayout()
        outer_layout.addLayout(editor_layout, stretch=3)

        editor_layout.addWidget(QLabel("Горячая клавиша"))
        self.hotkey_input = QLineEdit()
        self.hotkey_input.setPlaceholderText("например: ctrl+alt+1")
        editor_layout.addWidget(self.hotkey_input)

        editor_layout.addWidget(QLabel("Текст"))
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Текст, который будет вставляться по хоткею")
        editor_layout.addWidget(self.text_input)

        self.enabled_checkbox = QCheckBox("Бинд активен")
        self.enabled_checkbox.setChecked(True)
        editor_layout.addWidget(self.enabled_checkbox)

        buttons_row = QHBoxLayout()
        self.add_button = QPushButton("Добавить")
        self.save_button = QPushButton("Сохранить")
        self.delete_button = QPushButton("Удалить")
        self.toggle_button = QPushButton("Вкл/Выкл выбранный")

        self.add_button.clicked.connect(self.add_bind)
        self.save_button.clicked.connect(self.save_selected_bind)
        self.delete_button.clicked.connect(self.delete_selected_bind)
        self.toggle_button.clicked.connect(self.toggle_selected_bind)

        buttons_row.addWidget(self.add_button)
        buttons_row.addWidget(self.save_button)
        buttons_row.addWidget(self.delete_button)
        buttons_row.addWidget(self.toggle_button)
        editor_layout.addLayout(buttons_row)

        self.toggle_all_button = QPushButton("Выключить все бинды")
        self.toggle_all_button.clicked.connect(self.toggle_all_binds)
        editor_layout.addWidget(self.toggle_all_button)

        self.state_label = QLabel()
        self.state_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        editor_layout.addWidget(self.state_label)
        editor_layout.addStretch()

    def _refresh_list(self) -> None:
        self.binds_list.clear()
        for bind in self._binds:
            state = "ON" if bind.enabled else "OFF"
            item = QListWidgetItem(f"[{state}] {bind.hotkey}")
            item.setData(Qt.ItemDataRole.UserRole, bind.id)
            self.binds_list.addItem(item)

    def _load_selected_bind(self, row: int) -> None:
        if row < 0 or row >= len(self._binds):
            self.hotkey_input.clear()
            self.text_input.clear()
            self.enabled_checkbox.setChecked(True)
            return

        selected = self._binds[row]
        self.hotkey_input.setText(selected.hotkey)
        self.text_input.setPlainText(selected.text)
        self.enabled_checkbox.setChecked(selected.enabled)

    def _current_row(self) -> int:
        return self.binds_list.currentRow()

    def add_bind(self) -> None:
        hotkey = self.hotkey_input.text().strip().lower()
        text = self.text_input.toPlainText()

        if not hotkey or not text.strip():
            self._show_error("Укажите хоткей и текст.")
            return

        new_bind = Bind.create(hotkey=hotkey, text=text)
        new_bind.enabled = self.enabled_checkbox.isChecked()
        self._binds.append(new_bind)

        if not self._persist_and_reload():
            self._binds.pop()
            return

        self._refresh_list()
        self.binds_list.setCurrentRow(len(self._binds) - 1)

    def save_selected_bind(self) -> None:
        row = self._current_row()
        if row < 0:
            self._show_error("Выберите бинд в списке.")
            return

        hotkey = self.hotkey_input.text().strip().lower()
        text = self.text_input.toPlainText()
        if not hotkey or not text.strip():
            self._show_error("Укажите хоткей и текст.")
            return

        old_bind = self._binds[row]
        old_state = Bind.from_dict(old_bind.to_dict())

        old_bind.hotkey = hotkey
        old_bind.text = text
        old_bind.enabled = self.enabled_checkbox.isChecked()

        if not self._persist_and_reload():
            self._binds[row] = old_state
            self._refresh_list()
            self.binds_list.setCurrentRow(row)
            return

        self._refresh_list()
        self.binds_list.setCurrentRow(row)

    def delete_selected_bind(self) -> None:
        row = self._current_row()
        if row < 0:
            self._show_error("Выберите бинд для удаления.")
            return

        removed = self._binds.pop(row)
        if not self._persist_and_reload():
            self._binds.insert(row, removed)
            self._refresh_list()
            self.binds_list.setCurrentRow(row)
            return
        self._refresh_list()
        if self._binds:
            self.binds_list.setCurrentRow(min(row, len(self._binds) - 1))

    def toggle_selected_bind(self) -> None:
        row = self._current_row()
        if row < 0:
            self._show_error("Выберите бинд в списке.")
            return
        self._binds[row].enabled = not self._binds[row].enabled
        self.enabled_checkbox.setChecked(self._binds[row].enabled)

        if not self._persist_and_reload():
            self._binds[row].enabled = not self._binds[row].enabled
            self.enabled_checkbox.setChecked(self._binds[row].enabled)
            return

        self._refresh_list()
        self.binds_list.setCurrentRow(row)

    def toggle_all_binds(self) -> None:
        target_state = not self._hotkeys.enabled
        try:
            self._hotkeys.set_enabled(target_state, self._binds, self._on_bind_triggered)
        except ValueError as exc:
            self._show_error(str(exc))
            return
        self._update_active_state_labels()

    def _persist_and_reload(self) -> bool:
        duplicate_hotkeys = [key for key, count in Counter(bind.hotkey for bind in self._binds).items() if count > 1]
        if duplicate_hotkeys:
            self._show_error(f"Повторяющиеся хоткеи: {', '.join(duplicate_hotkeys)}")
            return False

        previous_persisted = self._store.load()
        try:
            self._reload_hotkeys()
            self._store.save(self._binds)
        except (OSError, ValueError) as exc:
            LOGGER.exception("Could not persist/reload binds: %s", exc)
            self._restore_previous_state(previous_persisted)
            self._show_error(str(exc))
            return False
        return True

    def _reload_hotkeys(self) -> None:
        self._hotkeys.reload(self._binds, self._on_bind_triggered)
        self._update_active_state_labels()

    def _restore_previous_state(self, previous_persisted: list[Bind]) -> None:
        try:
            self._hotkeys.reload(previous_persisted, self._on_bind_triggered)
        except ValueError as reload_exc:
            LOGGER.exception("Failed to restore previous hotkeys: %s", reload_exc)
        try:
            self._store.save(previous_persisted)
        except OSError as save_exc:
            LOGGER.exception("Failed to restore previous storage state: %s", save_exc)

    def _safe_reload_hotkeys_on_startup(self) -> None:
        try:
            self._reload_hotkeys()
        except ValueError as exc:
            LOGGER.exception("Failed to load hotkeys on startup: %s", exc)
            self._hotkeys.set_enabled(False, self._binds, self._on_bind_triggered)
            self._show_error(
                f"{exc}\n\nБинды временно выключены. Исправьте проблемный хоткей и сохраните."
            )
            self._update_active_state_labels()

    def _on_bind_triggered(self, bind: Bind) -> None:
        self._injector.paste_text(bind.text)

    def _update_active_state_labels(self) -> None:
        enabled = self._hotkeys.enabled
        self.toggle_all_button.setText("Выключить все бинды" if enabled else "Включить все бинды")
        self.state_label.setText("Состояние: бинды включены" if enabled else "Состояние: бинды выключены")
        self._tray.set_active(enabled)

    def _show_error(self, message: str) -> None:
        QMessageBox.critical(self, "Ошибка", message)

    def show_and_raise(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def exit_app(self) -> None:
        self._is_exiting = True
        self._hotkeys.stop()
        self._tray.deleteLater()
        app = QApplication.instance()
        if app is not None:
            app.quit()
        else:
            self.close()

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if not self._is_exiting and self.isVisible() and self._tray.is_available:
            event.ignore()
            self.hide()
            if not self._first_tray_notice_shown:
                self._tray.show_minimized_notice()
                self._first_tray_notice_shown = True
            return
        super().closeEvent(event)
