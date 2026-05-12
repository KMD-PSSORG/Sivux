"""Template-matching engine (OpenCV) and match result container."""
from __future__ import annotations

import cv2
import numpy as np

from .Location import Location


class NaiveMatcher:
    """Wraps OpenCV template matching using TM_CCOEFF_NORMED."""

    def __init__(self, haystack: np.ndarray) -> None:
        self.haystack = haystack

    def find_best(
        self, needle: np.ndarray, similarity: float
    ) -> tuple[tuple[int, int], float] | None:
        """Return ``(position, confidence)`` of the best match, or *None*."""
        result = cv2.matchTemplate(self.haystack, needle, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)

        if max_val >= similarity:
            return (max_loc, float(max_val))
        return None

    def find_all_matches(
        self, needle: np.ndarray, similarity: float
    ) -> list[tuple[tuple[int, int], float]]:
        """Find all matches with confidence >= *similarity*.

        Returns a list of ``(position, confidence)`` sorted top-to-bottom,
        left-to-right, or an empty list.
        """
        result = cv2.matchTemplate(self.haystack, needle, cv2.TM_CCOEFF_NORMED)

        indices = (-result).argpartition(100, axis=None)[:100]
        unraveled = np.array(np.unravel_index(indices, result.shape)).T

        positions: list[tuple[tuple[int, int], float]] = []
        for loc in unraveled:
            y, x = loc
            confidence = float(result[y][x])
            if confidence >= similarity:
                positions.append(((int(x), int(y)), confidence))

        positions.sort(key=lambda p: (p[0][1], p[0][0]))
        return positions


class Match:
    """Represents a single match result with score, location, and bounding rect."""

    def __init__(
        self,
        score: float,
        target: Location | tuple[int, int],
        rect: tuple[tuple[int, int], tuple[int, int]],
    ) -> None:
        self.score = float(score)
        self.rect = rect
        if not target:
            raise TypeError("Match expected target to be a Location object")
        if isinstance(target, Location):
            self.target = target
        else:
            self.target = Location(target[0], target[1])

    def get_location(self) -> Location:
        return self.target
