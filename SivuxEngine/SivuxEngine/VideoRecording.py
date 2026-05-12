"""Rolling video replay buffer that auto-saves on unhandled exceptions."""
from __future__ import annotations

import sys
import threading
import time
import traceback
from collections import deque
from datetime import datetime

import cv2
import numpy as np
from PIL import ImageGrab
from pynput import keyboard as pynput_kb
from pynput import mouse as pynput_mouse


class VideoReplayBuffer:
    def __init__(
        self,
        duration_seconds: int = 15,
        fps: int = 10,
        track_inputs: bool = False,
    ) -> None:
        self.fps = fps
        self.max_frames = duration_seconds * fps
        self.buffer: deque[np.ndarray] = deque(maxlen=self.max_frames)
        self.recording = False
        self.thread: threading.Thread | None = None
        self._original_excepthook = None

        self.current_events: list[dict] = []
        self.event_display_duration: float = 2.0

        self.track_inputs = track_inputs
        self._kb_listener: pynput_kb.Listener | None = None
        self._mouse_listener: pynput_mouse.Listener | None = None

        # Keypress tracking state
        self._input_lock = threading.Lock()
        self._held_modifiers: set[pynput_kb.Key] = set()
        self._typed_buffer: str = ""
        self._typed_buffer_timestamp: float = 0.0
        self._typed_buffer_timeout: float = 3.0

    _MODIFIER_KEYS: set[pynput_kb.Key] = {
        pynput_kb.Key.ctrl, pynput_kb.Key.ctrl_l, pynput_kb.Key.ctrl_r,
        pynput_kb.Key.shift, pynput_kb.Key.shift_r,
        pynput_kb.Key.alt, pynput_kb.Key.alt_l, pynput_kb.Key.alt_r,
        pynput_kb.Key.cmd, pynput_kb.Key.cmd_r,
    }

    _MODIFIER_DISPLAY: dict[pynput_kb.Key, str] = {
        pynput_kb.Key.ctrl: "Ctrl", pynput_kb.Key.ctrl_l: "Ctrl",
        pynput_kb.Key.ctrl_r: "Ctrl",
        pynput_kb.Key.shift: "Shift", pynput_kb.Key.shift_r: "Shift",
        pynput_kb.Key.alt: "Alt", pynput_kb.Key.alt_l: "Alt",
        pynput_kb.Key.alt_r: "Alt",
        pynput_kb.Key.cmd: "Win", pynput_kb.Key.cmd_r: "Win",
    }

    _SPECIAL_KEY_LABELS: dict[pynput_kb.Key, str] = {
        pynput_kb.Key.backspace: "[BS]",
        pynput_kb.Key.tab: "[TAB]",
        pynput_kb.Key.space: " ",
        pynput_kb.Key.delete: "[DEL]",
        pynput_kb.Key.esc: "[ESC]",
        pynput_kb.Key.up: "[UP]",
        pynput_kb.Key.down: "[DOWN]",
        pynput_kb.Key.left: "[LEFT]",
        pynput_kb.Key.right: "[RIGHT]",
        pynput_kb.Key.home: "[HOME]",
        pynput_kb.Key.end: "[END]",
        pynput_kb.Key.page_up: "[PGUP]",
        pynput_kb.Key.page_down: "[PGDN]",
        pynput_kb.Key.insert: "[INS]",
        pynput_kb.Key.caps_lock: "[CAPS]",
        pynput_kb.Key.enter: "[ENTER]",
    }

    def start(self) -> None:
        self.recording = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

        if self.track_inputs:
            self._start_input_listeners()

    def stop(self) -> None:
        self.recording = False
        if self.thread:
            self.thread.join()

        if self.track_inputs:
            self._stop_input_listeners()

        self.uninstall_exception_handler()

    def _flush_typed_buffer_after_display(self) -> None:
        """Clear _typed_buffer after the display duration elapses."""
        def _clear():
            time.sleep(self.event_display_duration)
            with self._input_lock:
                self._typed_buffer = ""
        threading.Thread(target=_clear, daemon=True).start()

    def _start_input_listeners(self) -> None:
        """Start listening to keyboard and mouse events via pynput."""

        def on_press(key):
            try:
                if key in self._MODIFIER_KEYS:
                    with self._input_lock:
                        self._held_modifiers.add(key)
                    return

                with self._input_lock:
                    shift_only = all(
                        m in (pynput_kb.Key.shift, pynput_kb.Key.shift_r)
                        for m in self._held_modifiers
                    )
                    is_printable = (
                        isinstance(key, pynput_kb.KeyCode) and key.char
                    )

                    if self._held_modifiers and not (shift_only and is_printable):
                        # Build combo string like "Ctrl+Shift+A"
                        parts = sorted(
                            {self._MODIFIER_DISPLAY[m] for m in self._held_modifiers
                             if m in self._MODIFIER_DISPLAY}
                        )
                        if isinstance(key, pynput_kb.KeyCode):
                            if key.char and key.char.isprintable():
                                display_key = key.char.upper()
                            elif key.vk is not None:
                                display_key = chr(key.vk).upper()
                            else:
                                return
                        elif isinstance(key, pynput_kb.Key):
                            display_key = key.name.capitalize()
                        else:
                            return
                        parts.append(display_key)
                        combo = "+".join(parts)
                    else:
                        combo = None

                        if isinstance(key, pynput_kb.Key):
                            if key == pynput_kb.Key.enter:
                                self._typed_buffer += self._SPECIAL_KEY_LABELS[key]
                                self._typed_buffer_timestamp = time.time()
                                self._flush_typed_buffer_after_display()
                            elif key in self._SPECIAL_KEY_LABELS:
                                self._typed_buffer += self._SPECIAL_KEY_LABELS[key]
                                self._typed_buffer_timestamp = time.time()
                        elif is_printable:
                            self._typed_buffer += key.char
                            self._typed_buffer_timestamp = time.time()

                if combo is not None:
                    self.mark_event(f"Key: {combo}", icon="key")

            except Exception as exc:
                print(f"[VideoRecording] key press error: {exc}")

        def on_release(key):
            try:
                if key in self._MODIFIER_KEYS:
                    with self._input_lock:
                        self._held_modifiers.discard(key)
            except Exception as exc:
                print(f"[VideoRecording] key release error: {exc}")

        def on_click(x, y, button, pressed):
            try:
                if pressed:
                    self.mark_event(
                        f"Click: {button.name} at ({x}, {y})",
                        icon="click",
                    )
                    self.mark_click_position(x, y)
            except Exception as exc:
                print(f"[VideoRecording] mouse click error: {exc}")

        def on_scroll(x, y, dx, dy):
            try:
                direction = "\u2191" if dy > 0 else "\u2193"
                self.mark_event(
                    f"Scroll: {direction} at ({x}, {y})",
                    icon="mouse",
                )
            except Exception as exc:
                print(f"[VideoRecording] mouse scroll error: {exc}")

        self._kb_listener = pynput_kb.Listener(on_press=on_press, on_release=on_release)
        self._kb_listener.start()

        self._mouse_listener = pynput_mouse.Listener(on_click=on_click, on_scroll=on_scroll)
        self._mouse_listener.start()

    def _stop_input_listeners(self) -> None:
        """Stop only the input listeners registered by this instance."""
        try:
            if self._kb_listener is not None:
                self._kb_listener.stop()
                self._kb_listener = None
            if self._mouse_listener is not None:
                self._mouse_listener.stop()
                self._mouse_listener = None
        except Exception as exc:
            print(f"Error stopping input listeners: {exc}")

    def mark_event(
        self,
        event_text: str,
        color: tuple[int, int, int] = (255, 255, 255),
        icon: str | None = None,
    ) -> None:
        """Mark an event to be displayed on the video."""
        self.current_events.append(
            {
                "text": event_text,
                "color": color,
                "icon": icon,
                "timestamp": time.time(),
            }
        )

    def mark_click_position(self, x: int, y: int) -> None:
        """Mark a click at specific screen coordinates."""
        self.current_events.append(
            {
                "type": "click_marker",
                "x": x,
                "y": y,
                "timestamp": time.time(),
            }
        )

    def _draw_icon(
        self,
        frame: np.ndarray,
        x: int,
        y: int,
        icon_type: str,
        color: tuple[int, int, int],
    ) -> None:
        """Draw an icon on the frame."""
        if icon_type == "key":
            cv2.rectangle(frame, (x, y), (x + 20, y + 15), color, 2)
            cv2.putText(
                frame, "K", (x + 5, y + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1
            )
        elif icon_type == "mouse":
            cv2.circle(frame, (x + 10, y + 10), 8, color, 2)
            cv2.line(frame, (x + 10, y + 2), (x + 10, y + 10), color, 2)
        elif icon_type == "click":
            size = 15
            cv2.line(frame, (x - size, y), (x + size, y), color, 2)
            cv2.line(frame, (x, y - size), (x, y + size), color, 2)
            cv2.circle(frame, (x, y), size, color, 2)
        elif icon_type == "error":
            size = 10
            cv2.line(frame, (x - size, y - size), (x + size, y + size), color, 3)
            cv2.line(frame, (x - size, y + size), (x + size, y - size), color, 3)

    def _draw_typed_text(self, frame: np.ndarray) -> None:
        """Draw the accumulated typed text as a subtitle bar at the bottom."""
        with self._input_lock:
            if not self._typed_buffer:
                return
            # Clear on timeout
            if time.time() - self._typed_buffer_timestamp > self._typed_buffer_timeout:
                self._typed_buffer = ""
                return
            text = self._typed_buffer

        height, width = frame.shape[:2]
        bar_height = 40
        bar_top = height - bar_height

        # Semi-transparent black bar
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, bar_top), (width, height), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

        # Centered white text
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.7
        thickness = 2
        (text_w, text_h), _ = cv2.getTextSize(text, font, font_scale, thickness)
        text_x = (width - text_w) // 2
        text_y = bar_top + (bar_height + text_h) // 2
        cv2.putText(frame, text, (text_x, text_y), font, font_scale, (255, 255, 255), thickness)

    def _draw_events_on_frame(self, frame: np.ndarray) -> np.ndarray:
        """Draw all active events on the frame."""
        current_time = time.time()

        active_events = []
        click_markers = []

        for event in self.current_events:
            if current_time - event["timestamp"] < self.event_display_duration:
                if event.get("type") == "click_marker":
                    click_markers.append(event)
                else:
                    active_events.append(event)

        self.current_events = active_events + click_markers

        for marker in click_markers:
            mx, my = marker["x"], marker["y"]
            size = 20
            color = (0, 0, 255)
            cv2.line(frame, (mx - size, my), (mx + size, my), color, 2)
            cv2.line(frame, (mx, my - size), (mx, my + size), color, 2)
            cv2.circle(frame, (mx, my), size, color, 2)

        height, width = frame.shape[:2]
        subtitle_bar_height = 40
        y_offset = height - subtitle_bar_height - 15
        for event in reversed(active_events):
            y_pos = y_offset

            text = event["text"]
            (text_width, text_height), _ = cv2.getTextSize(
                text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
            )

            icon = event.get("icon")
            icon_space = 30 if icon else 0
            total_width = icon_space + text_width
            x_start = (width - total_width) // 2

            overlay = frame.copy()
            cv2.rectangle(
                overlay,
                (x_start - 5, y_pos - text_height - 5),
                (x_start + total_width + 5, y_pos + 5),
                (0, 0, 0),
                -1,
            )
            cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

            white = (255, 255, 255)
            if icon:
                self._draw_icon(frame, x_start, y_pos - 15, icon, white)

            cv2.putText(
                frame,
                text,
                (x_start + icon_space, y_pos),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                white,
                2,
            )

            y_offset -= 30

        self._draw_typed_text(frame)
        return frame

    def _capture_loop(self) -> None:
        while self.recording:
            try:
                screenshot = ImageGrab.grab()
                frame = np.array(screenshot)
                frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                frame = self._draw_events_on_frame(frame)
                self.buffer.append(frame)
            except Exception as exc:
                print(f"Capture failed: {exc}")
            time.sleep(1.0 / self.fps)

    def save_buffer_to_file(
        self,
        filename: str | None = None,
        error_info: str | None = None,
    ) -> None:
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"replay_{timestamp}.avi"

        if not self.buffer:
            print("No frames to save.")
            return

        height, width = self.buffer[0].shape[:2]

        fourcc = cv2.VideoWriter_fourcc(*"XVID")
        out = cv2.VideoWriter(filename, fourcc, self.fps, (width, height))

        for frame in list(self.buffer):
            out.write(frame)

        out.release()
        print(f"Saved replay to {filename}")

    def install_exception_handler(self) -> None:
        """Install global exception handler to auto-save on errors."""
        self._original_excepthook = sys.excepthook

        def exception_handler(exc_type, exc_value, exc_traceback):
            error_info = (
                f"Exception Type: {exc_type.__name__}\n"
                f"Exception Message: {exc_value!s}\n"
                f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                f"Traceback:\n{''.join(traceback.format_tb(exc_traceback))}"
            )

            print(f"\n{'=' * 60}")
            print("EXCEPTION DETECTED - Saving replay buffer...")
            print(f"{'=' * 60}\n")

            self.save_buffer_to_file(error_info=error_info)

            if self._original_excepthook:
                self._original_excepthook(exc_type, exc_value, exc_traceback)

        sys.excepthook = exception_handler

    def uninstall_exception_handler(self) -> None:
        """Restore original exception handler."""
        if self._original_excepthook:
            sys.excepthook = self._original_excepthook
