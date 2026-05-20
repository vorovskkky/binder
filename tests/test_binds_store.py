from __future__ import annotations

import json
from pathlib import Path

from app.models.bind import Bind
from app.storage.binds_store import BindsStore


def test_save_and_load_roundtrip(tmp_path: Path) -> None:
    storage_file = tmp_path / "binds.json"
    store = BindsStore(storage_file)
    expected = [Bind(id="1", hotkey="ctrl+1", text="hello", enabled=True)]

    store.save(expected)
    actual = store.load()

    assert len(actual) == 1
    assert actual[0].to_dict() == expected[0].to_dict()


def test_load_returns_empty_for_invalid_json(tmp_path: Path) -> None:
    storage_file = tmp_path / "binds.json"
    storage_file.write_text("{invalid", encoding="utf-8")
    store = BindsStore(storage_file)

    assert store.load() == []


def test_load_skips_bind_without_hotkey(tmp_path: Path) -> None:
    storage_file = tmp_path / "binds.json"
    storage_file.write_text(
        json.dumps(
            [
                {"id": "1", "hotkey": "", "text": "skip-me", "enabled": True},
                {"id": "2", "hotkey": "ctrl+2", "text": "ok", "enabled": False},
            ]
        ),
        encoding="utf-8",
    )
    store = BindsStore(storage_file)

    actual = store.load()

    assert [bind.id for bind in actual] == ["2"]
