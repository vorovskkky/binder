from __future__ import annotations

import pytest

from app.models.bind import Bind
from app.services.hotkeys import HotkeysService


def test_reload_registers_only_enabled_binds(monkeypatch: pytest.MonkeyPatch) -> None:
    service = HotkeysService()
    binds = [
        Bind(id="1", hotkey="ctrl+1", text="a", enabled=True),
        Bind(id="2", hotkey="ctrl+2", text="b", enabled=False),
    ]

    registered: list[str] = []
    callbacks: dict[str, object] = {}

    def fake_add_hotkey(hotkey: str, callback, suppress: bool, trigger_on_release: bool) -> int:
        registered.append(hotkey)
        callbacks[hotkey] = callback
        assert suppress is False
        assert trigger_on_release is True
        return len(registered)

    monkeypatch.setattr("app.services.hotkeys.keyboard.add_hotkey", fake_add_hotkey)
    monkeypatch.setattr("app.services.hotkeys.keyboard.remove_hotkey", lambda _handle: None)

    triggered: list[str] = []
    service.reload(binds, lambda bind: triggered.append(bind.id))
    callbacks["ctrl+1"]()

    assert registered == ["ctrl+1"]
    assert triggered == ["1"]


def test_set_enabled_false_unregisters_handles(monkeypatch: pytest.MonkeyPatch) -> None:
    service = HotkeysService()
    bind = Bind(id="1", hotkey="ctrl+1", text="a", enabled=True)
    removed: list[int] = []

    monkeypatch.setattr("app.services.hotkeys.keyboard.add_hotkey", lambda *_args, **_kwargs: 101)
    monkeypatch.setattr("app.services.hotkeys.keyboard.remove_hotkey", lambda handle: removed.append(handle))

    service.reload([bind], lambda _bind: None)
    service.set_enabled(False, [bind], lambda _bind: None)

    assert service.enabled is False
    assert removed == [101]


def test_reload_raises_value_error_when_registration_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    service = HotkeysService()
    bind = Bind(id="1", hotkey="ctrl+1", text="a", enabled=True)

    def fail_add_hotkey(*_args, **_kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr("app.services.hotkeys.keyboard.add_hotkey", fail_add_hotkey)
    monkeypatch.setattr("app.services.hotkeys.keyboard.remove_hotkey", lambda _handle: None)

    with pytest.raises(ValueError, match="Не удалось зарегистрировать хоткей"):
        service.reload([bind], lambda _bind: None)


def test_reload_cleans_already_registered_hotkeys_on_partial_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = HotkeysService()
    binds = [
        Bind(id="1", hotkey="ctrl+1", text="a", enabled=True),
        Bind(id="2", hotkey="ctrl+2", text="b", enabled=True),
    ]
    removed: list[int] = []

    state = {"calls": 0}

    def fake_add_hotkey(*_args, **_kwargs):
        state["calls"] += 1
        if state["calls"] == 1:
            return 111
        raise RuntimeError("second registration failed")

    monkeypatch.setattr("app.services.hotkeys.keyboard.add_hotkey", fake_add_hotkey)
    monkeypatch.setattr("app.services.hotkeys.keyboard.remove_hotkey", lambda handle: removed.append(handle))

    with pytest.raises(ValueError):
        service.reload(binds, lambda _bind: None)

    assert removed == [111]
    assert service._registered_handles == []
