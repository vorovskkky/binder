from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtWidgets import QMessageBox

from app.models.bind import Bind
from app.services.hotkeys import HotkeysService
from app.storage.binds_store import BindsStore
from app.ui.main_window import MainWindow


class DummySignal:
    def __init__(self) -> None:
        self._callbacks: list = []

    def connect(self, callback) -> None:
        self._callbacks.append(callback)

    def emit(self) -> None:
        for callback in list(self._callbacks):
            callback()


class DummyTrayController:
    def __init__(self, _parent) -> None:
        self.open_requested = DummySignal()
        self.toggle_requested = DummySignal()
        self.exit_requested = DummySignal()
        self.active_state = True
        self.minimized_notice_shown = False
        self.is_available = True

    def show(self) -> None:
        return None

    def set_active(self, enabled: bool) -> None:
        self.active_state = enabled

    def show_minimized_notice(self) -> None:
        self.minimized_notice_shown = True

    def deleteLater(self) -> None:  # noqa: N802
        return None


class DummyInjector:
    def __init__(self) -> None:
        self.pasted: list[str] = []

    def paste_text(self, text: str) -> None:
        self.pasted.append(text)


class StartupFailHotkeys:
    def __init__(self) -> None:
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    def reload(self, _binds, _callback) -> None:
        if self._enabled:
            raise ValueError("bad hotkey")

    def set_enabled(self, value: bool, binds, callback) -> None:
        self._enabled = value
        self.reload(binds, callback)

    def stop(self) -> None:
        return None


@pytest.fixture
def window(
    qapp,  # noqa: ARG001
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> MainWindow:
    monkeypatch.setattr("app.ui.main_window.TrayController", DummyTrayController)
    monkeypatch.setattr("app.services.hotkeys.keyboard.add_hotkey", lambda *_args, **_kwargs: 1)
    monkeypatch.setattr("app.services.hotkeys.keyboard.remove_hotkey", lambda _handle: None)
    monkeypatch.setattr(QMessageBox, "critical", lambda *_args, **_kwargs: QMessageBox.StandardButton.Ok)

    store = BindsStore(tmp_path / "binds.json")
    injector = DummyInjector()
    hotkeys = HotkeysService()
    main_window = MainWindow(store=store, hotkeys_service=hotkeys, text_injector=injector)
    yield main_window
    main_window._is_exiting = True
    main_window.close()


def test_add_bind_persists_to_store(window: MainWindow) -> None:
    window.hotkey_input.setText("ctrl+alt+1")
    window.text_input.setPlainText("hello world")
    window.enabled_checkbox.setChecked(True)

    window.add_bind()

    loaded = window._store.load()
    assert len(loaded) == 1
    assert loaded[0].hotkey == "ctrl+alt+1"
    assert loaded[0].text == "hello world"


def test_duplicate_hotkey_is_rejected(window: MainWindow) -> None:
    first = Bind(id="1", hotkey="ctrl+1", text="first", enabled=True)
    second = Bind(id="2", hotkey="ctrl+1", text="second", enabled=True)
    window._binds = [first, second]

    assert window._persist_and_reload() is False


def test_toggle_all_binds_switches_state(window: MainWindow) -> None:
    initial = window._hotkeys.enabled

    window.toggle_all_binds()
    after_first_toggle = window._hotkeys.enabled
    window.toggle_all_binds()
    after_second_toggle = window._hotkeys.enabled

    assert after_first_toggle is (not initial)
    assert after_second_toggle is initial


def test_persist_and_reload_rolls_back_on_save_error(
    window: MainWindow,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window._binds = [Bind(id="1", hotkey="ctrl+1", text="a", enabled=True)]
    reload_sizes: list[int] = []

    monkeypatch.setattr(
        window._hotkeys,
        "reload",
        lambda binds, _callback: reload_sizes.append(len(binds)),
    )

    state = {"calls": 0}

    def failing_save(_binds) -> None:
        state["calls"] += 1
        if state["calls"] == 1:
            raise OSError("disk full")

    monkeypatch.setattr(window._store, "save", failing_save)

    assert window._persist_and_reload() is False
    assert reload_sizes == [1, 0]


def test_startup_hotkey_failure_disables_binds(
    qapp,  # noqa: ARG001
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.ui.main_window.TrayController", DummyTrayController)
    monkeypatch.setattr(QMessageBox, "critical", lambda *_args, **_kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *_args, **_kwargs: QMessageBox.StandardButton.Ok)

    store = BindsStore(tmp_path / "binds.json")
    store.save([Bind(id="1", hotkey="ctrl+1", text="a", enabled=True)])

    window = MainWindow(store=store, hotkeys_service=StartupFailHotkeys(), text_injector=DummyInjector())
    assert window._hotkeys.enabled is False
    window._is_exiting = True
    window.close()
