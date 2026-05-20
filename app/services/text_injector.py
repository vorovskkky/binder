from __future__ import annotations

import logging
import time

import keyboard
import pyperclip


LOGGER = logging.getLogger(__name__)


class TextInjector:
    def paste_text(self, text: str) -> None:
        previous_clipboard = None
        has_clipboard = True

        try:
            previous_clipboard = pyperclip.paste()
        except pyperclip.PyperclipException:
            has_clipboard = False
            LOGGER.warning("Could not read clipboard before paste, fallback to typing.")

        try:
            if not self._copy_with_retry(text):
                keyboard.write(text)
                return
            keyboard.send("ctrl+v")
            time.sleep(0.05)
        finally:
            if has_clipboard and previous_clipboard is not None:
                try:
                    pyperclip.copy(previous_clipboard)
                except pyperclip.PyperclipException:
                    LOGGER.warning("Could not restore clipboard after paste.")

    @staticmethod
    def _copy_with_retry(text: str) -> bool:
        for _ in range(5):
            try:
                pyperclip.copy(text)
                if pyperclip.paste() == text:
                    return True
            except pyperclip.PyperclipException:
                return False
            time.sleep(0.02)
        return False
