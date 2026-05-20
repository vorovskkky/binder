from __future__ import annotations

import logging
from collections.abc import Callable

import keyboard

from app.models.bind import Bind


LOGGER = logging.getLogger(__name__)


class HotkeysService:
    def __init__(self) -> None:
        self._registered_handles: list[int] = []
        self._enabled = True

    @property
    def enabled(self) -> bool:
        return self._enabled

    def reload(self, binds: list[Bind], on_trigger: Callable[[Bind], None]) -> None:
        self._clear()
        if not self._enabled:
            return

        new_handles: list[int] = []
        for bind in binds:
            if not bind.enabled:
                continue
            try:
                handle = keyboard.add_hotkey(
                    bind.hotkey,
                    lambda selected=bind: on_trigger(selected),
                    suppress=False,
                    trigger_on_release=True,
                )
                new_handles.append(handle)
            except Exception as exc:  # noqa: BLE001
                for registered_handle in new_handles:
                    try:
                        keyboard.remove_hotkey(registered_handle)
                    except KeyError:
                        continue
                LOGGER.exception("Failed to register hotkey '%s': %s", bind.hotkey, exc)
                raise ValueError(f"Не удалось зарегистрировать хоткей: {bind.hotkey}") from exc
        self._registered_handles = new_handles

    def set_enabled(self, value: bool, binds: list[Bind], on_trigger: Callable[[Bind], None]) -> None:
        previous_value = self._enabled
        self._enabled = value
        try:
            self.reload(binds, on_trigger)
        except ValueError:
            self._enabled = previous_value
            self.reload(binds, on_trigger)
            raise

    def stop(self) -> None:
        self._clear()

    def _clear(self) -> None:
        for handle in self._registered_handles:
            try:
                keyboard.remove_hotkey(handle)
            except KeyError:
                continue
        self._registered_handles.clear()
