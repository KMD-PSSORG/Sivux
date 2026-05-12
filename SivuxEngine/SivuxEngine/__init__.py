"""SivuxEngine -- Windows desktop automation via image recognition."""

from .Exceptions import FindFailed, ImageMissing
from .InputEmulation import Mouse, Keyboard
from .Location import Location
from .Match import Match, NaiveMatcher
from .Pattern import Pattern
from .PlatformManagerWindows import PlatformManagerWindows
from .Screen import Screen
from .Sivux import (
    # Core API (snake_case)
    click,
    click_if_exists,
    right_click,
    double_click,
    drag,
    exists,
    wait,
    wait_click,
    wait_vanish,
    paste,
    get_clipboard,
    copy,
    mark_all,
    type,
    hold,
    release,
    popup,
    clear_clipboard,
    find_windows_with_partial_title,
    win_activate,
    win_close,
    is_running,
    set_mouse_speed,
    enable_error_replay_recording,
    exit,
    # Deprecation aliases
    clickIfExists,
    rightClick,
    doubleClick,
    waitVanish,
    waitClick,
    getClipboard,
    ClearClipboard,
    WinActivate,
    WinClose,
    isrunning,
    markall,
)

__all__ = [
    # Exceptions
    "FindFailed",
    "ImageMissing",
    # Core classes
    "Location",
    "Match",
    "NaiveMatcher",
    "Pattern",
    "Screen",
    "PlatformManagerWindows",
    "Mouse",
    "Keyboard",
    # Public API functions
    "click",
    "click_if_exists",
    "right_click",
    "double_click",
    "drag",
    "exists",
    "wait",
    "wait_click",
    "wait_vanish",
    "paste",
    "get_clipboard",
    "copy",
    "mark_all",
    "type",
    "hold",
    "release",
    "popup",
    "clear_clipboard",
    "find_windows_with_partial_title",
    "win_activate",
    "win_close",
    "is_running",
    "set_mouse_speed",
    "enable_error_replay_recording",
    "exit",
    # Deprecation aliases (old names, emit DeprecationWarning)
    "clickIfExists",
    "rightClick",
    "doubleClick",
    "waitVanish",
    "waitClick",
    "getClipboard",
    "ClearClipboard",
    "WinActivate",
    "WinClose",
    "isrunning",
    "markall",
]
