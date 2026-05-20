from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4


@dataclass
class Bind:
    id: str
    hotkey: str
    text: str
    enabled: bool = True

    @classmethod
    def create(cls, hotkey: str, text: str) -> "Bind":
        return cls(id=str(uuid4()), hotkey=hotkey.strip(), text=text)

    @classmethod
    def from_dict(cls, payload: dict) -> "Bind":
        return cls(
            id=str(payload.get("id") or uuid4()),
            hotkey=str(payload.get("hotkey", "")).strip(),
            text=str(payload.get("text", "")),
            enabled=bool(payload.get("enabled", True)),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "hotkey": self.hotkey,
            "text": self.text,
            "enabled": self.enabled,
        }
