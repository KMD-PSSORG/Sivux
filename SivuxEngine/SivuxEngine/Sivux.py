"""High-level automation API for SivuxEngine.

All module-level state is lazily initialised on first use via
``_ensure_initialized()``, so importing this module has no side effects.
"""
from __future__ import annotations

import atexit
import ctypes
import signal
import sys
import threading
import time
import warnings

import cv2
# All win32* modules are submodules of pywin32 - which is currently being maintained - 04-2026 
import win32clipboard
import win32con
import win32gui
import win32process

from .Exceptions import FindFailed
from .InputEmulation import Mouse, Keyboard
from .Pattern import Pattern
from .Screen import Screen
from .VideoRecording import VideoReplayBuffer

# ---------------------------------------------------------------------------
# Module-level state (lazy-initialised via _ensure_initialized)
# ---------------------------------------------------------------------------
_initialized: bool = False
_mouse: Mouse | None = None
_keyboard: Keyboard | None = None
_should_break: bool = False
_replay_buffer: VideoReplayBuffer | None = None
mouse_speed: float = 0


def _ensure_initialized() -> None:
    """Set up input devices, signal handlers and break-listener on first use."""
    global _initialized, _mouse, _keyboard
    if _initialized:
        return
    _initialized = True
    _mouse = Mouse()
    _keyboard = Keyboard()
    # Register signal handlers
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)
    # Start the listener in a background thread
    _break_thread = threading.Thread(target=_listen_for_break, daemon=True)
    _break_thread.start()


def _signal_handler(sig, frame) -> None:
    global _replay_buffer
    if _replay_buffer is not None:
        _replay_buffer.stop()
        _replay_buffer.uninstall_exception_handler()
        _replay_buffer = None
    sys.exit(0)


def _listen_for_break() -> None:
    global _should_break
    import keyboard as kb_module  # lazy import to avoid import-time hooks

    kb_module.wait("ctrl+shift+alt+x")
    _should_break = True
    print("Break requested by keyboard interrupt (Ctrl-Shift-Alt-X)!")


def _check_for_break() -> None:
    global _should_break
    if _should_break:
        _should_break = False  # Reset for future checks
        raise Exception("Operation interrupted by user.")


# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------

def set_mouse_speed(speed: float) -> None:
    global mouse_speed
    mouse_speed = speed


def enable_error_replay_recording(duration=30, fps=10, track_inputs=True) -> None:
    global _replay_buffer
    _replay_buffer = VideoReplayBuffer(
        duration_seconds=duration,
        fps=fps,
        track_inputs=track_inputs,
    )
    _replay_buffer.start()
    _replay_buffer.install_exception_handler()
    # Register automatic cleanup
    atexit.register(_replay_buffer.stop)
    print("Sivux started with error replay protection")


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _find_and_act(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None,
    action_fn,
    *,
    timeout: int = 2,
    log_on_fail: bool = True,
) -> None:
    """Find an image on screen and perform *action_fn* on the match location."""
    _ensure_initialized()
    if picture_info is None:
        picture_info = (0.9, None, None)
    conf, x, y = picture_info

    wait(timeout)

    pattern = Pattern(img, sim=conf)
    screen = Screen(0)
    match = screen.find_best(pattern)
    if match.score < conf:
        if log_on_fail:
            _log_find_failed(screen, pattern)
        raise FindFailed(
            f"Could not find match with confidence above {conf} "
            f"in image {img}. Best match: {match.score}"
        )
    loc = match.get_location()
    if x is not None and y is not None:
        loc = loc.offset(x, y)
    action_fn(loc)


def _log_find_failed(screen: Screen, pattern: Pattern) -> None:
    print(f"Find failed for image: {pattern.get_filename()}")
    # Save a screenshot for debugging
    cv2.imwrite(f"find_failed_haystack_{int(time.time())}.png", screen.get_bitmap())
    cv2.imwrite(f"find_failed_needle{int(time.time())}.png", cv2.imread(pattern.path))


# ---------------------------------------------------------------------------
# Public API (snake_case)
# ---------------------------------------------------------------------------

def click(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 2,
) -> None:
    """Find *img* on screen and left-click it."""
    def _action(loc):
        _mouse.move_speed(loc, mouse_speed)
        time.sleep(0.5)
        _mouse.click()

    _find_and_act(img, picture_info, _action, timeout=timeout)


def click_if_exists(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 2,
) -> bool:
    """Click the image if it exists on screen within *timeout* seconds.

    Returns ``True`` if clicked, ``False`` if not found.
    """
    if picture_info is None:
        picture_info = (0.8, None, None)
    wait(timeout)
    found = exists(img, picture_info, timeout=0)
    if found:
        click(img, picture_info, timeout=0)
    return found


def right_click(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 2,
) -> None:
    """Find *img* on screen and right-click it."""
    def _action(loc):
        _mouse.move_speed(loc, mouse_speed)
        time.sleep(0.5)
        _mouse.click(button="right")

    _find_and_act(img, picture_info, _action, timeout=timeout)


def double_click(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 2,
) -> None:
    """Find *img* on screen and double-click it."""
    def _action(loc):
        _mouse.move_speed(loc, mouse_speed)
        _mouse.click()
        time.sleep(0.1)
        _mouse.click()

    _find_and_act(img, picture_info, _action, timeout=timeout)


def drag(
    img1: str,
    picture_info1: tuple[float, int | None, int | None] | None = None,
    img2: str | None = None,
    picture_info2: tuple[float, int | None, int | None] | None = None,
    timeout: int = 2,
) -> None:
    """Find *img1* and *img2*, then drag from the first to the second."""
    if img2 is None:
        raise ValueError("img2 must be provided for drag operation")
    _ensure_initialized()

    if picture_info1 is None:
        picture_info1 = (0.8, None, None)
    conf1, x1, y1 = picture_info1

    if picture_info2 is None:
        picture_info2 = (0.8, None, None)
    conf2, x2, y2 = picture_info2

    wait(timeout)

    screen = Screen(0)

    pattern1 = Pattern(img1, sim=conf1)
    match1 = screen.find_best(pattern1)
    if match1.score < conf1:
        raise FindFailed(
            f"Could not find match with confidence above {conf1} "
            f"in image {img1}. Best match: {match1.score}"
        )

    pattern2 = Pattern(img2, sim=conf2)
    match2 = screen.find_best(pattern2)
    if match2.score < conf2:
        raise FindFailed(
            f"Could not find match with confidence above {conf2} "
            f"in image {img2}. Best match: {match2.score}"
        )

    start_loc = match1.get_location()
    if x1 is not None and y1 is not None:
        start_loc = start_loc.offset(x1, y1)

    end_loc = match2.get_location()
    if x2 is not None and y2 is not None:
        end_loc = end_loc.offset(x2, y2)

    # Hold down left click, move to end location, then release
    _mouse.move_speed(start_loc, 2)
    wait(1)
    _mouse.button_down()
    wait(0.5)
    _mouse.move_speed(end_loc, 2)
    wait(0.5)
    _mouse.button_up()


def exists(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 3,
) -> bool:
    """Return ``True`` if *img* is visible on screen within *timeout* seconds."""
    _ensure_initialized()
    if picture_info is None:
        picture_info = (0.8, None, None)
    conf, _, _ = picture_info

    pattern = Pattern(img, sim=conf)
    # Always check main monitor, does not support multiple monitor setup
    screen = Screen(0)
    start = time.time() + 0.001
    # Try to find image for 'timeout' seconds
    while time.time() - start < timeout:
        _check_for_break()
        match = screen.find_best(pattern)
        if match.score >= conf:
            return True
    return False


def wait_vanish(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 10,
) -> bool:
    """Wait until *img* disappears from screen (up to *timeout* seconds).

    Returns ``True`` if the image vanished, raises ``FindFailed`` otherwise.
    """
    start = time.time() + 0.001
    # Try to find image for 'timeout' seconds
    while time.time() - start < timeout:
        _check_for_break()
        if not exists(img, picture_info, timeout=1):
            return True
    raise FindFailed(
        f"Image {img} still on screen after {timeout} seconds"
    )


def wait_click(
    img: str,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 10,
) -> None:
    """Wait for *img* to appear, then click it."""
    wait(img, picture_info, timeout=timeout)
    click(img, picture_info, timeout=0)


def paste(text: str | None = None, sec: int = 1) -> str | None:
    """Paste *text* (or the current clipboard contents) via Ctrl+V."""
    _ensure_initialized()
    wait(sec)
    try:
        if text is None:
            win32clipboard.OpenClipboard()
            try:
                text = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            finally:
                win32clipboard.CloseClipboard()
            _keyboard.paste_from_clipboard()
            return text
        else:
            _keyboard.paste(text)
            return None
    except Exception:
        _keyboard.paste_from_clipboard()
        return None


def get_clipboard() -> str:
    """Return the current clipboard text."""
    win32clipboard.OpenClipboard()
    try:
        return win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
    finally:
        win32clipboard.CloseClipboard()


def copy() -> None:
    """Clear the clipboard, then press Ctrl+C."""
    _ensure_initialized()
    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
    finally:
        win32clipboard.CloseClipboard()
    _keyboard.copy_to_clipboard()
    wait(1)  # clipboard population takes a moment


def mark_all() -> None:
    """Press Ctrl+A (select all)."""
    _ensure_initialized()
    wait(1)
    _keyboard.mark_all()
    wait(0.5)


def type(
    text: str,
    sec: int | list = 1,
    modifiers: list[str] | None = None,
) -> None:
    """Type *text* via simulated keystrokes.

    Accepts *modifiers* (e.g. ``["ctrl"]``) to hold while typing.
    For backwards compatibility, passing a list as *sec* is treated as
    *modifiers*.
    """
    _ensure_initialized()
    if isinstance(sec, list):
        modifiers = sec
        sec = 1
    time.sleep(sec)
    if modifiers is not None:
        for m in modifiers:
            _keyboard.key_down("{" + m.upper() + "}")

    _keyboard.type(text)

    if modifiers is not None:
        for m in modifiers:
            _keyboard.key_up("{" + m.upper() + "}")


def hold(keys: str | list[str]) -> None:
    """Hold down one or more keys."""
    _ensure_initialized()
    if isinstance(keys, list):
        for key in keys:
            if key[0] == "{" and key[-1] == "}":
                _keyboard.key_down(key)
            else:
                _keyboard.key_down("{" + key + "}")
    elif isinstance(keys, str):
        if keys[0] == "{" and keys[-1] == "}":
            keys = keys[1:-1]
        if keys.upper() == "FULLSHIFT":
            _keyboard.key_down("{LEFTSHIFT}")
            _keyboard.key_down("{RIGHTSHIFT}")
        else:
            _keyboard.key_down("{" + keys + "}")


def release(keys: str | list[str]) -> None:
    """Release one or more held keys."""
    _ensure_initialized()
    if isinstance(keys, list):
        for key in keys:
            if key[0] == "{" and key[-1] == "}":
                _keyboard.key_up(key)
            else:
                _keyboard.key_up("{" + key + "}")
    elif isinstance(keys, str):
        if keys[0] == "{" and keys[-1] == "}":
            keys = keys[1:-1]
        if keys == "FULLSHIFT":
            _keyboard.key_up("{LEFTSHIFT}")
            _keyboard.key_up("{RIGHTSHIFT}")
        else:
            _keyboard.key_up("{" + keys + "}")


def wait(
    img: str | int | float,
    picture_info: tuple[float, int | None, int | None] | None = None,
    timeout: int = 10,
) -> None:
    """Wait for *img* to appear, or sleep if *img* is a number.

    When *img* is an ``int`` or ``float``, sleeps for that many seconds.
    When *img* is a ``str``, waits up to *timeout* seconds for the image
    to appear on screen and raises ``FindFailed`` if it does not.
    """
    _check_for_break()
    if isinstance(img, (int, float)):
        if img == 0:
            return
        _check_for_break()
        time.sleep(img)
        _check_for_break()
        return
    if not exists(img, picture_info, timeout=timeout):
        conf = picture_info[0] if picture_info else 0.8
        raise FindFailed(
            f"Could not find match with confidence above {conf} in image {img}"
        )


def popup(text: str, title: str = "Sivux Info") -> None:
    """Show a simple message-box popup."""
    import tkinter as tk
    from tkinter import messagebox

    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo(title, text)


def clear_clipboard() -> None:
    """Empty the system clipboard."""
    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
    finally:
        win32clipboard.CloseClipboard()


def find_windows_with_partial_title(partial_title: str) -> list[str]:
    """Return visible top-level window titles containing *partial_title*
    (case-insensitive)."""
    needle = partial_title.lower()
    matches: list[str] = []

    def _enum_proc(hwnd: int, _lparam: int) -> bool:
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title and needle in title.lower():
                matches.append(title)
        return True

    win32gui.EnumWindows(_enum_proc, 0)
    return matches


def win_activate(partial_title: str) -> None:
    """Bring the first window matching *partial_title* to the foreground.

    Uses the Win32 API directly with the standard ``AttachThreadInput`` trick
    so activation works even when the calling process does not currently own
    the foreground window.

    Raises :class:`FindFailed` if no matching window exists.
    """
    matching = find_windows_with_partial_title(partial_title)
    if not matching:
        raise FindFailed(f"No window with title containing {partial_title!r}")

    hwnd = win32gui.FindWindow(None, matching[0])
    if not hwnd:
        raise FindFailed(
            f"Window {matching[0]!r} disappeared before it could be activated"
        )

    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

    fg_hwnd = win32gui.GetForegroundWindow()
    cur_thread = ctypes.windll.kernel32.GetCurrentThreadId()
    fg_thread = (
        win32process.GetWindowThreadProcessId(fg_hwnd)[0] if fg_hwnd else 0
    )

    attached = False
    if fg_thread and fg_thread != cur_thread:
        attached = bool(
            ctypes.windll.user32.AttachThreadInput(cur_thread, fg_thread, True)
        )
    try:
        ctypes.windll.user32.BringWindowToTop(hwnd)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            ctypes.windll.user32.AttachThreadInput(cur_thread, fg_thread, False)


def win_close(partial_title: str) -> bool:
    """Close the first window matching *partial_title*.  Returns success.

    Sends a ``WM_CLOSE`` message, which is the same graceful-close path the
    OS uses when the user clicks the window's X button.
    """
    matching = find_windows_with_partial_title(partial_title)
    if not matching:
        return False
    hwnd = win32gui.FindWindow(None, matching[0])
    if not hwnd:
        return False
    win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
    return True


def is_running(partial_title: str) -> bool:
    """Return ``True`` if a window matching *partial_title* exists."""
    return bool(find_windows_with_partial_title(partial_title))

def exit(text=0):
    print(f"exit({text})")
    if _replay_buffer is not None:
        _replay_buffer.stop()
        _replay_buffer.uninstall_exception_handler()
    sys.exit(text)


# ---------------------------------------------------------------------------
# Deprecation aliases (old camelCase / PascalCase names)
# ---------------------------------------------------------------------------

def clickIfExists(*args, **kwargs):
    warnings.warn("clickIfExists is deprecated, use click_if_exists", DeprecationWarning, stacklevel=2)
    return click_if_exists(*args, **kwargs)


def rightClick(*args, **kwargs):
    warnings.warn("rightClick is deprecated, use right_click", DeprecationWarning, stacklevel=2)
    return right_click(*args, **kwargs)


def doubleClick(*args, **kwargs):
    warnings.warn("doubleClick is deprecated, use double_click", DeprecationWarning, stacklevel=2)
    return double_click(*args, **kwargs)


def waitVanish(*args, **kwargs):
    warnings.warn("waitVanish is deprecated, use wait_vanish", DeprecationWarning, stacklevel=2)
    return wait_vanish(*args, **kwargs)


def waitClick(*args, **kwargs):
    warnings.warn("waitClick is deprecated, use wait_click", DeprecationWarning, stacklevel=2)
    return wait_click(*args, **kwargs)


def getClipboard(*args, **kwargs):
    warnings.warn("getClipboard is deprecated, use get_clipboard", DeprecationWarning, stacklevel=2)
    return get_clipboard(*args, **kwargs)


def ClearClipboard(*args, **kwargs):
    warnings.warn("ClearClipboard is deprecated, use clear_clipboard", DeprecationWarning, stacklevel=2)
    return clear_clipboard(*args, **kwargs)


def WinActivate(*args, **kwargs):
    warnings.warn("WinActivate is deprecated, use win_activate", DeprecationWarning, stacklevel=2)
    return win_activate(*args, **kwargs)


def WinClose(*args, **kwargs):
    warnings.warn("WinClose is deprecated, use win_close", DeprecationWarning, stacklevel=2)
    return win_close(*args, **kwargs)


def isrunning(*args, **kwargs):
    warnings.warn("isrunning is deprecated, use is_running", DeprecationWarning, stacklevel=2)
    return is_running(*args, **kwargs)


def markall(*args, **kwargs):
    warnings.warn("markall is deprecated, use mark_all", DeprecationWarning, stacklevel=2)
    return mark_all(*args, **kwargs)
