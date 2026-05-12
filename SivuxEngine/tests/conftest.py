"""Shared fixtures and early mocking setup for SivuxEngine tests.

The ``keyboard`` and ``mouse`` libraries are replaced with mocks via
``sys.modules`` *before* any SivuxEngine import so that
``InputEmulation.py`` (which imports them at the top level) never
touches real hardware.
"""
import sys
from unittest.mock import MagicMock

# ---------------------------------------------------------------------------
# Mock hardware-touching third-party modules.
# InputEmulation.py and VideoRecording.py import ``keyboard`` and ``mouse``
# at the top level, so we must replace them before any SivuxEngine import.
# Only attributes that need real values are set explicitly; MagicMock
# auto-creates everything else on access.
# ---------------------------------------------------------------------------
_mock_keyboard = MagicMock()
_mock_keyboard.KEY_DOWN = "down"  # compared in VideoRecording

_mock_mouse = MagicMock()
_mock_mouse.LEFT = "left"      # class attr + default param in Mouse
_mock_mouse.MIDDLE = "middle"  # class attr in Mouse
_mock_mouse.RIGHT = "right"    # class attr in Mouse
_mock_mouse.DOWN = "down"      # compared in VideoRecording
_mock_mouse.ButtonEvent = type("ButtonEvent", (), {})  # isinstance check
_mock_mouse.WheelEvent = type("WheelEvent", (), {})    # isinstance check

sys.modules["keyboard"] = _mock_keyboard
sys.modules["mouse"] = _mock_mouse

# ---------------------------------------------------------------------------
# Fixtures (available to all tests via autouse or explicit request)
# ---------------------------------------------------------------------------
import pytest
import numpy as np
import cv2


@pytest.fixture
def gray_haystack():
    """200x200 noisy gray image (BGR). Seeded for reproducibility."""
    rng = np.random.RandomState(42)
    return rng.randint(100, 160, (200, 200, 3), dtype=np.uint8)


@pytest.fixture
def white_needle():
    """20x20 distinct checkerboard-like pattern (BGR)."""
    needle = np.zeros((20, 20, 3), dtype=np.uint8)
    for y in range(20):
        for x in range(20):
            if (x + y) % 2 == 0:
                needle[y, x] = [255, 255, 255]
            else:
                needle[y, x] = [0, 0, 0]
    return needle


@pytest.fixture
def haystack_with_needle(gray_haystack, white_needle):
    """Noisy haystack with checkerboard needle painted at (50, 80)."""
    img = gray_haystack.copy()
    img[80:100, 50:70] = white_needle
    return img, (50, 80)


@pytest.fixture
def temp_image_file(tmp_path, white_needle):
    """Write needle to a temp PNG and return the path string."""
    path = tmp_path / "test_needle.png"
    cv2.imwrite(str(path), white_needle)
    return str(path)
