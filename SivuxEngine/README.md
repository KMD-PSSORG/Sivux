# SivuxEngine

SivuxEngine is a Windows desktop automation library built on image recognition. It finds UI elements on screen by matching template images and performs mouse/keyboard actions on them. Scripts are written in plain Python using a high-level API that reads like a sequence of user actions.

## Installation

**From GitHub (no clone needed):**

```bash
pip install "git+https://github.com/YOUR_USERNAME/Sivux.git#subdirectory=SivuxEngine"
```

**From a local clone:**

```bash
pip install ./SivuxEngine
```

**For development (editable install):**

```bash
pip install -e ./SivuxEngine
```

Requires **Python 3.12+** and **Windows**.

## Quick Start

```python
from SivuxEngine import *

# Optional: record the last 30 seconds of screen activity on error
enable_error_replay_recording(30)

# Open the Start menu and search for Chrome
type("{WIN}")
type("Google Chrome{ENTER}")

# Wait up to 10 seconds for Chrome to appear
wait("chrome_tab.png", (0.9, 68, 17), 10)

# Click the address bar (offset from the matched image)
click("chrome_logo.png", (0.9, 214, 17), 0)

# Type a URL and press Enter
type("example.com{ENTER}")
```

## Core Concepts

### Image Matching

Every image based action starts with a small screenshot of the UI element you want to target. SivuxEngine captures the current screen and uses OpenCV template matching to find the best location where your image appears.

The match is scored with a **confidence value** between 0.0 and 1.0. A match is accepted only if the score meets or exceeds the threshold you specify (default: 0.9), and the best match is used.

When using the **Sivux GUI**, images are created by taking a screenshot from within the GUI. The image file path and `picture_info` tuple (confidence, offsets) are embedded directly in the image element shown in the script editor. You configure them by double-clicking the image in the GUI rather than writing them by hand.

### The `picture_info` Tuple

Most API functions accept an optional `picture_info` parameter:

```python
picture_info = (confidence, x_offset, y_offset)
```

| Field | Type | Description |
|---|---|---|
| `confidence` | `float` | Minimum match score (0.0 - 1.0). Default is `0.9`. |
| `x_offset` | `int` or `None` | Horizontal pixel offset from the match center. |
| `y_offset` | `int` or `None` | Vertical pixel offset from the match center. |

The offset lets you click relative to the matched image. For example, if you match a label but need to click a text field 200 pixels to the right:

```python
click("label.png", (0.9, 200, 0))
```

Pass `None` for both offsets to click the center of the match:

```python
click("button.png", (0.9, None, None))
```

> **Note:** When using the Sivux GUI, the image path and `picture_info` values are managed automatically. The GUI lets you visually adjust the confidence threshold and click offset by double-clicking the image in your script. If writing scripts by hand without the GUI, you specify these values directly in code as shown above.

### Special Keys

Special keys are written inside curly braces within text strings:

```python
type("Hello{ENTER}")           # Type "Hello" then press Enter
type("{CTRL}")                  # Press Ctrl
type("{WIN}")                   # Press the Windows key
type("{F5}")                    # Press F5
type("{BACKSPACE}")             # Press Backspace
```

Available special keys:

- `{ENTER}`, `{TAB}`, `{SPACE}`
- `{BACKSPACE}`, `{DELETE}`, `{INSERT}`
- `{ESC}`, `{PAUSE}`
- `{SHIFT}` (aliases: `{LEFTSHIFT}`, `{RIGHTSHIFT}`, `{FULLSHIFT}`)
- `{CTRL}`, `{ALT}`
- `{WIN}`
- `{CAPS_LOCK}`, `{NUM_LOCK}`, `{SCROLL_LOCK}`
- `{LEFT}`, `{RIGHT}`, `{UP}`, `{DOWN}`
- `{HOME}`, `{END}`, `{PAGE_UP}`, `{PAGE_DOWN}`
- `{PRINTSCREEN}`
- `{F1}`–`{F16}`
- `{NUM0}`–`{NUM9}`

## API Reference

### Configuration

#### `set_mouse_speed(speed)`

Set the mouse movement speed. `0` means instant movement, higher values add a gradual cursor animation.

```python
set_mouse_speed(0)    # Instant (default)
set_mouse_speed(2)    # Slow, animated movement
```

#### `enable_error_replay_recording(duration=30, fps=10, track_inputs=True)`

Start a rolling screen recording buffer. When an unhandled exception occurs, the last `duration` seconds are saved as an `.avi` file for debugging. With `track_inputs=True`, keypresses, mouse clicks, and scroll events are overlaid on the video.

```python
enable_error_replay_recording(30)  # Record last 30 seconds on error
```

### Mouse Actions

#### `click(img, picture_info=None, timeout=2)`

Find `img` on screen and left-click it.

```python
click("submit_button.png")
click("submit_button.png", (0.9, 10, 5))         # With offset
click("submit_button.png", (0.85, None, None), 5) # 5 second timeout
```

#### `right_click(img, picture_info=None, timeout=2)`

Find `img` on screen and right-click it.

```python
right_click("file_icon.png")
```

#### `double_click(img, picture_info=None, timeout=2)`

Find `img` on screen and double-click it.

```python
double_click("document.png")
```

#### `click_if_exists(img, picture_info=None, timeout=2)`

Click the image if found, otherwise do nothing. Returns `True` if clicked, `False` if not found. Unlike `click()`, this does not raise an exception when the image is missing.

```python
if click_if_exists("cookie_banner.png"):
    print("Dismissed the cookie banner")
```

#### `drag(img1, picture_info1=None, img2=None, picture_info2=None, timeout=2)`

Find two images on screen, then drag from the first to the second.

```python
drag("slider_handle.png", (0.9, 0, 0), "slider_end.png", (0.9, 0, 0))
```

### Keyboard Actions

#### `type(text, sec=1, modifiers=None)`

Type text via simulated keystrokes. Special keys are enclosed in curly braces. An optional initial delay (`sec`) can be set, and modifier keys can be held during typing.

```python
type("Hello World")
type("Hello World{ENTER}")
type("a", modifiers=["ctrl"])   # Ctrl+A (select all)
type("{F5}")                    # Press F5
```

#### `hold(keys)` / `release(keys)`

Hold down or release one or more keys. Useful for complex key combinations.

```python
hold("SHIFT")
type("hello")       # Types "HELLO"
release("SHIFT")

hold(["CTRL", "ALT"])
type("{DELETE}")
release(["CTRL", "ALT"])
```

#### `mark_all()`

Press Ctrl+A (select all).

```python
mark_all()
```

### Clipboard

#### `copy()`

Clear the clipboard and press Ctrl+C.

```python
copy()
```

#### `paste(text=None, sec=1)`

Paste text via Ctrl+V. If `text` is provided, it is placed on the clipboard first. If `text` is `None`, pastes whatever is currently on the clipboard and returns that text.

```python
paste("Hello World")        # Paste specific text
content = paste()            # Paste clipboard contents and get the text
```

#### `get_clipboard()`

Return the current clipboard text without pasting.

```python
text = get_clipboard()
```

#### `clear_clipboard()`

Empty the system clipboard.

```python
clear_clipboard()
```

### Waiting and Detection

#### `wait(img_or_seconds, picture_info=None, timeout=10)`

Dual-purpose function:

- **If given a number**: sleeps for that many seconds.
- **If given an image path**: waits up to `timeout` seconds for the image to appear on screen. Raises `FindFailed` if it does not appear.

```python
wait(2)                                           # Sleep 2 seconds
wait("loading_done.png")                          # Wait for image (10s default)
wait("loading_done.png", (0.9, None, None), 30)  # Wait up to 30 seconds
```

#### `exists(img, picture_info=None, timeout=3)`

Return `True` if the image is visible on screen within `timeout` seconds. Does not raise exceptions.

```python
if exists("error_dialog.png", timeout=5):
    click("ok_button.png")
```

#### `wait_vanish(img, picture_info=None, timeout=10)`

Wait until the image disappears from the screen. Returns `True` when it vanishes. Raises `FindFailed` if still visible after `timeout` seconds.

```python
wait_vanish("progress_bar.png", timeout=60)
```

#### `wait_click(img, picture_info=None, timeout=10)`

Wait for the image to appear, then click it. Equivalent to calling `wait()` followed by `click()`.

```python
wait_click("accept_button.png", timeout=15)
```

### Window Management

#### `win_activate(partial_title)`

Bring the first window whose title contains `partial_title` to the foreground.

```python
win_activate("Notepad")
```

#### `win_close(partial_title)`

Close the first window matching `partial_title`. Returns `True` if a window was found and closed, `False` otherwise.

```python
win_close("Untitled - Notepad")
```

#### `is_running(partial_title)`

Return `True` if a window matching `partial_title` exists.

```python
if not is_running("Chrome"):
    type("{WIN}")
    type("Google Chrome{ENTER}")
```

#### `find_windows_with_partial_title(partial_title)`

Return a list of all window titles containing `partial_title` (case-insensitive).

```python
chrome_windows = find_windows_with_partial_title("Chrome")
```

### Other

#### `popup(text, title="Sivux Info")`

Show a simple message-box popup. Useful for pausing a script or notifying the user.

```python
popup("Step 1 complete. Press OK to continue.")
```

## Error Handling

SivuxEngine raises two custom exceptions:

- **`FindFailed`** - raised when an image cannot be found on screen within the timeout. Thrown by `click()`, `right_click()`, `double_click()`, `drag()`, `wait()` (with an image), and `wait_vanish()`.
- **`ImageMissing`** - raised when the template image file itself does not exist on disk.

```python
from SivuxEngine import *
from SivuxEngine.Exceptions import FindFailed

try:
    click("missing_element.png", timeout=5)
except FindFailed:
    print("Element not found, trying alternative flow")
    click("fallback_element.png")
```

## Emergency Stop

During script execution, press **Ctrl+Shift+Alt+X** to interrupt the running automation. This raises an exception at the next break-check point, stopping the script. Notice the program may not stop immidiately if it currently in a "wait" function.

## Error Replay Recording

When `enable_error_replay_recording()` is active, the engine continuously captures screenshots into a rolling buffer. If an unhandled exception occurs, the buffer is saved as a timestamped `.avi` file (e.g., `replay_20260414_153022.avi`). This is invaluable for debugging failures in unattended automation.

The recording can optionally overlay input events on the video:

- **Typed text** appears as a centered subtitle bar at the bottom of the screen
- **Key combinations** (Ctrl+A, Alt+F4, etc.) appear as labeled overlays above the subtitle
- **Mouse clicks** are marked with crosshair indicators at the click position
- **Scroll events** are shown with directional arrows

```python
# Record with input tracking (default)
enable_error_replay_recording(duration=30, fps=10, track_inputs=True)

# Record screen only, no input overlay
enable_error_replay_recording(duration=30, track_inputs=False)
```

## Example: Complete Automation Script

```python
from SivuxEngine import *

enable_error_replay_recording(30)
set_mouse_speed(0)

# Open Notepad
type("{WIN}")
wait(1)
type("Notepad{ENTER}")
wait("notepad_window.png", timeout=10)

# Type some content
type("Meeting Notes{ENTER}")
type("Date: 2026-04-14{ENTER}")
type("{ENTER}")
type("Action items:{ENTER}")
type("- Review pull request{ENTER}")
type("- Update documentation{ENTER}")

# Select all and copy
mark_all()
copy()
notes = get_clipboard()

# Save the file
type("s", modifiers=["ctrl"])
wait("save_dialog.png", timeout=5)
type("meeting_notes.txt{ENTER}")

# Close Notepad
win_close("Notepad")
wait_vanish("notepad_window.png", timeout=5)

popup(f"Done! Copied {len(notes)} characters to clipboard.")
```
