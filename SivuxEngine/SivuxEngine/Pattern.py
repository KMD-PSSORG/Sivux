"""Image pattern with similarity threshold and target offset."""
from __future__ import annotations

import os
import sys

import cv2
import numpy as np
from PIL import Image

from .Exceptions import ImageMissing
from .Location import Location


class Pattern:
    """Defines a pattern based on a bitmap, similarity, and target offset."""

    def __init__(self, target: Pattern | str | np.ndarray | None = None, sim: float = 0.5) -> None:
        self.path: str | None = None
        self.similarity: float = sim
        self.offset: Location = Location(0, 0)
        self.image_pattern: bool = False
        self.image: np.ndarray | None = None

        if isinstance(target, Pattern):
            self.image = target.get_image()
            self.similarity = target.similarity
            self.offset = target.offset.offset(0, 0)  # clone
            self.image_pattern = target.isimage_pattern()
        elif isinstance(target, str):
            self.set_filename(target)
        elif isinstance(target, np.ndarray):
            self.set_image(target)
        elif target is not None:
            raise TypeError("Unrecognized argument for Pattern()")

    def similar(self, similarity: float) -> Pattern:
        """Return a new Pattern with the specified similarity threshold."""
        pattern = Pattern(self.path)
        pattern.similarity = similarity
        return pattern

    def get_similar(self) -> float:
        """Return the current minimum similarity."""
        return self.similarity

    def exact(self) -> Pattern:
        """Return a new Pattern with a similarity threshold of 1.0."""
        pattern = Pattern(self.path)
        pattern.similarity = 1.0
        return pattern

    def is_valid(self) -> bool:
        return self.image is not None

    def target_offset(self, dx: int, dy: int) -> Pattern:
        """Return a new Pattern with the given target offset."""
        pattern = Pattern(self.path)
        pattern.similarity = self.similarity
        pattern.offset = Location(dx, dy)
        return pattern

    def get_filename(self) -> str | None:
        """Return the path to this Pattern's bitmap."""
        return self.path

    def set_filename(self, filename: str) -> Pattern:
        """Set the filename of the pattern's image (and load it)."""
        if os.path.isabs(filename) and os.path.exists(filename):
            self.path = filename
            self.image = cv2.imread(self.path)
            return self

        for search_path in sys.path:
            full_path = os.path.join(search_path, filename)
            if os.path.exists(full_path):
                self.path = full_path
                self.image = cv2.imread(self.path)
                return self

        self.path = filename
        raise ImageMissing(f"Image not found: {filename}")

    def set_image(self, img: np.ndarray) -> Pattern:
        self.image = img
        self.image_pattern = True
        return self

    def get_image(self) -> np.ndarray | None:
        return self.image

    def gettarget_offset(self) -> Location:
        """Return the target offset as a ``Location(dx, dy)``."""
        return self.offset

    def isimage_pattern(self) -> bool:
        return self.image_pattern

    def debug_preview(self) -> None:
        """Load and display the image at ``Pattern.path``."""
        haystack = Image.open(self.path)
        haystack.show()
