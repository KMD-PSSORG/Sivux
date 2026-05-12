"""Screen capture and image search via template matching."""
from __future__ import annotations

import os
import platform
import time

import cv2

from .Match import Match, NaiveMatcher
from .Pattern import Pattern
from .PlatformManagerWindows import PlatformManagerWindows

_platform_manager: PlatformManagerWindows | None = None


def _get_platform_manager() -> PlatformManagerWindows:
    """Return (and lazily create) the singleton PlatformManager."""
    global _platform_manager
    if _platform_manager is None:
        if platform.system() == "Windows" or os.environ.get("READTHEDOCS") == "True":
            _platform_manager = PlatformManagerWindows()
        else:
            raise NotImplementedError(
                "SivuxEngine is currently only compatible with Windows."
            )
    return _platform_manager


class Screen:
    """Represents a monitor and provides image-search methods on its content."""

    def __init__(
        self,
        screen_id: int | None = None,
        platform_manager: PlatformManagerWindows | None = None,
    ) -> None:
        self._platform_manager = platform_manager or _get_platform_manager()
        self.screen_id = screen_id

        if self.screen_id is not None:
            x, y, w, h = self.get_bounds()
            self.x = x
            self.y = y
            self.w = w
            self.h = h

            self.last_screen_image = None
            self.FOREVER = None
            self._last_match: Match | None = None
            self._last_matches: list[Match] = []
            self._last_match_time: float = 0
            self.auto_wait_timeout: float = 3.0
            self._repeat_wait_time: float = 0.3

    def get_bounds(self) -> tuple[int, int, int, int]:
        """Return bounds of screen as ``(x, y, w, h)``."""
        return self._platform_manager.get_screen_bounds(screen_id=self.screen_id)

    def find_all(self, pattern: Pattern | str) -> iter:
        """Search for all occurrences of *pattern* on screen.

        Returns an iterator of ``Match`` objects or an empty iterator.
        """
        find_time = time.time()
        seconds = self.auto_wait_timeout

        if not isinstance(pattern, Pattern):
            if not isinstance(pattern, str):
                raise TypeError("find expected a string [image path] or Pattern object")
            pattern = Pattern(pattern)
        needle = cv2.imread(pattern.path)

        if needle is None:
            raise ValueError(f"Unable to load image '{pattern.path}'")

        needle_height, needle_width, _ = needle.shape
        timeout = time.time() + seconds

        matches: list[tuple[tuple[int, int], float]] = []
        while time.time() < timeout and len(matches) == 0:
            matcher = NaiveMatcher(self.get_bitmap())
            matches = matcher.find_all_matches(needle, pattern.similarity)
            time.sleep(1 / 3)

        if len(matches) == 0:
            print(f"Couldn't find '{pattern.path}' with enough similarity.")
            return iter([])

        last_matches = []
        for position, confidence in matches:
            x, y = position
            last_matches.append(
                Match(
                    confidence,
                    (pattern.offset.x + x, pattern.offset.y + y),
                    ((x + self.x, y + self.y), (needle_width, needle_height)),
                )
            )
        self._last_matches = last_matches
        print(
            f"Found match(es) for pattern '{pattern.path}' "
            f"at similarity ({pattern.similarity})"
        )
        self._last_match_time = (time.time() - find_time) * 1000
        return iter(last_matches)

    def find_best(self, pattern: Pattern | str) -> Match:
        """Return the best ``Match`` for *pattern* on screen.

        Always returns a ``Match``; check ``match.score`` against your
        confidence threshold to decide whether it is a true positive.
        """
        if not isinstance(pattern, Pattern):
            if not isinstance(pattern, str):
                raise TypeError("find expected a string [image path] or Pattern object")
            pattern = Pattern(pattern)
        needle = cv2.imread(pattern.path)

        if needle is None:
            raise ValueError(f"Unable to load image '{pattern.path}'")

        needle_height, needle_width, _ = needle.shape
        bitmap = self.get_bitmap()
        matcher = NaiveMatcher(bitmap)

        match = matcher.find_best(needle, pattern.similarity)
        if match is None:
            # Retry at minimum threshold to get the best available score
            match = matcher.find_best(needle, -1.0)

        if match is None:
            return Match(0, (0, 0), ((0, 0), (needle_width, needle_height)))

        position, confidence = match
        x, y = position
        return Match(
            confidence,
            (pattern.offset.x + x, pattern.offset.y + y),
            ((x + self.x, y + self.y), (needle_width, needle_height)),
        )

    def get_bitmap(self):
        """Capture the screen area of this region as a numpy array."""
        return self._platform_manager.get_bitmap_from_rect(self.x, self.y, self.w, self.h)
