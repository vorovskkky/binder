from __future__ import annotations

import json
import os
from pathlib import Path

from app.models.bind import Bind


class BindsStore:
    def __init__(self, file_path: Path | None = None) -> None:
        self.file_path = file_path or self._default_path()
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _default_path() -> Path:
        appdata = os.getenv("APPDATA")
        base_dir = Path(appdata) if appdata else Path.home() / ".text-binder"
        return base_dir / "TextBinder" / "binds.json"

    def load(self) -> list[Bind]:
        if not self.file_path.exists():
            return []

        try:
            raw = json.loads(self.file_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        if not isinstance(raw, list):
            return []

        binds: list[Bind] = []
        for item in raw:
            if isinstance(item, dict):
                bind = Bind.from_dict(item)
                if bind.hotkey:
                    binds.append(bind)
        return binds

    def save(self, binds: list[Bind]) -> None:
        payload = [bind.to_dict() for bind in binds]
        self.file_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
