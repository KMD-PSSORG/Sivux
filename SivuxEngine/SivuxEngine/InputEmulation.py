"""Mid-level mouse and keyboard input emulation routines."""
from __future__ import annotations

import threading
import time

import keyboard
import mouse
import win32clipboard

from .Location import Location
from .Keycodes import (
    SPECIAL_KEYCODES,
    REGULAR_KEYCODES,
    UPPERCASE_KEYCODES,
    REGULAR_ACCENT,
    UPPERCASE_ACCENT,
    ALTGR_KEYCODES,
)


class Mouse:
    """Mid-level mouse routines."""

    WHEEL_DOWN = 0
    WHEEL_UP = 1
    LEFT = mouse.LEFT
    MIDDLE = mouse.MIDDLE
    RIGHT = mouse.RIGHT

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_position: tuple[int, int] | None = None

    def move(self, loc: Location | int, yoff: int | None = None) -> None:
        """Move cursor to *loc* (a ``Location``) or by (*loc*, *yoff*) offset."""
        with self._lock:
            if isinstance(loc, Location):
                mouse.move(loc.x, loc.y)
            elif yoff is not None:
                mouse.move(loc, yoff)
            else:
                raise ValueError(
                    "Invalid argument. Expected either move(loc) or move(xoff, yoff)."
                )
            self._last_position = mouse.get_position()

    def get_pos(self) -> Location:
        """Return current cursor position as a ``Location``."""
        return Location(*mouse.get_position())

    at = get_pos

    def has_moved(self) -> bool:
        """Check whether the mouse moved since the last recorded action."""
        if self._last_position is None:
            return False
        return mouse.get_position() != self._last_position

    def move_speed(self, location: Location, seconds: float = 0) -> None:
        """Move cursor to *location* over *seconds* (0 = instant)."""
        with self._lock:
            original_location = mouse.get_position()
            mouse.move(location.x, location.y, duration=seconds)
            current = mouse.get_position()
            if current == original_location and original_location != (
                location.x,
                location.y,
            ):
                raise IOError(
                    "Unable to move mouse cursor. This may happen if you're "
                    "trying to automate a program running as Administrator "
                    "with a script running as a non-elevated user."
                )
            self._last_position = current

    def click(
        self, loc: Location | None = None, button: str = mouse.LEFT
    ) -> None:
        """Click *button* at optional *loc*."""
        if loc is not None:
            self.move_speed(loc)
        with self._lock:
            mouse.click(button)

    def button_down(self, button: str = mouse.LEFT) -> None:
        """Hold down *button*."""
        with self._lock:
            mouse.press(button)

    down = button_down

    def button_up(self, button: str = mouse.LEFT) -> None:
        """Release *button*."""
        with self._lock:
            mouse.release(button)

    up = button_up

    def wheel(self, direction: int, steps: int) -> None:
        """Scroll wheel *steps* in *direction* (WHEEL_UP=1 / WHEEL_DOWN=0)."""
        with self._lock:
            if direction == 1:
                wheel_moved = steps
            elif direction == 0:
                wheel_moved = -1 * steps
            else:
                raise ValueError("Expected direction to be 1 or 0")
            mouse.wheel(wheel_moved)


class Keyboard:
    """Mid-level keyboard routines."""

    def __init__(self) -> None:
        self._SPECIAL_KEYCODES = SPECIAL_KEYCODES
        self._REGULAR_KEYCODES = REGULAR_KEYCODES
        self._UPPERCASE_KEYCODES = UPPERCASE_KEYCODES
        self._REGULAR_ACCENT = REGULAR_ACCENT
        self._UPPERCASE_ACCENT = UPPERCASE_ACCENT
        self._ALTGR_KEYCODES = ALTGR_KEYCODES

    def key_down(self, keys: str) -> None:
        """Hold down all keys described by *keys* (supports ``{SPECIAL}`` codes)."""
        if not isinstance(keys, str):
            raise TypeError("key_down expected keys to be a string")
        in_special_code = False
        special_code = ""
        for i in range(len(keys)):
            if keys[i] == "{":
                in_special_code = True
            elif in_special_code and (
                keys[i] == "}" or keys[i] == " " or i == len(keys) - 1
            ):
                # End of special code (or it wasn't a special code after all)
                in_special_code = False
                if special_code in self._SPECIAL_KEYCODES:
                    # Found a special code
                    keyboard.press(self._SPECIAL_KEYCODES[special_code])
                else:
                    # Wasn't a special code, just treat it as keystrokes
                    self.key_down("{")
                    # Press the rest of the keys normally
                    self.key_down(special_code)
                    self.key_down(keys[i])
                special_code = ""
            elif in_special_code:
                special_code += keys[i]
            elif keys[i] in self._REGULAR_KEYCODES:
                keyboard.press(keys[i])
            elif keys[i] in self._UPPERCASE_KEYCODES:
                keyboard.press(self._SPECIAL_KEYCODES["SHIFT"])
                keyboard.press(self._UPPERCASE_KEYCODES[keys[i]])

    def key_up(self, keys: str) -> None:
        """Release all keys described by *keys*."""
        if not isinstance(keys, str):
            raise TypeError("key_up expected keys to be a string")
        in_special_code = False
        special_code = ""
        for i in range(len(keys)):
            if keys[i] == "{":
                in_special_code = True
            elif in_special_code and (
                keys[i] == "}" or keys[i] == " " or i == len(keys) - 1
            ):
                # End of special code (or it wasn't a special code after all)
                in_special_code = False
                if special_code in self._SPECIAL_KEYCODES:
                    # Found a special code
                    keyboard.release(self._SPECIAL_KEYCODES[special_code])
                else:
                    # Wasn't a special code, just treat it as keystrokes
                    self.key_up("{")
                    # Release the rest of the keys normally
                    self.key_up(special_code)
                    self.key_up(keys[i])
                special_code = ""
            elif in_special_code:
                special_code += keys[i]
            elif keys[i] in self._REGULAR_KEYCODES:
                keyboard.release(self._REGULAR_KEYCODES[keys[i]])
            elif keys[i] in self._UPPERCASE_KEYCODES:
                keyboard.release(self._SPECIAL_KEYCODES["SHIFT"])
                keyboard.release(self._UPPERCASE_KEYCODES[keys[i]])

    def type(self, text: str, delay: float = 0.1) -> None:
        """Translate *text* into keystrokes (respects ``{SPECIAL}`` codes)."""
        in_special_code = False
        special_code = ""

        for i in range(len(text)):
            if text[i] == "{":
                in_special_code = True
            elif in_special_code and (
                text[i] == "}" or text[i] == " " or i == len(text) - 1
            ):
                self._special_keycode_end(special_code, text[i])
                in_special_code = False
                special_code = ""
            elif in_special_code:
                special_code += text[i]
            elif text[i] in self._REGULAR_KEYCODES:
                keyboard.press_and_release(self._REGULAR_KEYCODES[text[i]])
            elif text[i] in self._UPPERCASE_KEYCODES:
                self._shift_and_press(self._UPPERCASE_KEYCODES[text[i]])
            elif text[i] in self._ALTGR_KEYCODES:
                self._altgr_and_press(self._ALTGR_KEYCODES[text[i]])
            elif text[i] in self._REGULAR_ACCENT:
                self.type(self._REGULAR_ACCENT[text[i]][0])
                keyboard.press_and_release(self._REGULAR_ACCENT[text[i]][1])
            elif text[i] in self._UPPERCASE_ACCENT:
                self.type(self._UPPERCASE_ACCENT[text[i]][0])
                self._shift_and_press(
                    self._UPPERCASE_KEYCODES[self._UPPERCASE_ACCENT[text[i]][1]]
                )
            if delay and not in_special_code:
                time.sleep(delay)

    def _special_keycode_end(self, special_code: str, next_key: str) -> None:
        special_code = special_code.upper()
        if special_code in self._SPECIAL_KEYCODES:
            value = self._SPECIAL_KEYCODES[special_code]
            if isinstance(value, list):
                for key in value:
                    keyboard.press_and_release(key)
            elif isinstance(value, str):
                # Found a special code
                keyboard.press_and_release(value)
        else:
            # Wasn't a special code, just treat it as keystrokes
            self._altgr_and_press(self._ALTGR_KEYCODES["{"])
            self.type(special_code)
            self.type(next_key)

    def _shift_and_press(self, key: str) -> None:
        keyboard.press(self._SPECIAL_KEYCODES["SHIFT"])
        keyboard.press_and_release(key)
        keyboard.release(self._SPECIAL_KEYCODES["SHIFT"])

    def _altgr_and_press(self, key: str) -> None:
        keyboard.press(self._SPECIAL_KEYCODES["ALT"])
        keyboard.press(self._SPECIAL_KEYCODES["CTRL"])
        keyboard.press_and_release(key)
        keyboard.release(self._SPECIAL_KEYCODES["ALT"])
        keyboard.release(self._SPECIAL_KEYCODES["CTRL"])

    def paste(self, text: str) -> None:
        """Put *text* on the clipboard and paste via Ctrl+V."""
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
        finally:
            win32clipboard.CloseClipboard()
        self.paste_from_clipboard()

    def copy_to_clipboard(self) -> None:
        """Press Ctrl+C."""
        keyboard.press(self._SPECIAL_KEYCODES["CTRL"])
        keyboard.press_and_release("c")
        keyboard.release(self._SPECIAL_KEYCODES["CTRL"])

    def paste_from_clipboard(self) -> None:
        """Press Ctrl+V."""
        keyboard.press(self._SPECIAL_KEYCODES["CTRL"])
        keyboard.press_and_release("v")
        keyboard.release(self._SPECIAL_KEYCODES["CTRL"])

    def mark_all(self) -> None:
        """Press Ctrl+A."""
        keyboard.press(self._SPECIAL_KEYCODES["CTRL"])
        keyboard.press_and_release("a")
        keyboard.release(self._SPECIAL_KEYCODES["CTRL"])
