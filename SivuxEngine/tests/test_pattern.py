import os

import numpy as np
import pytest

from SivuxEngine.Pattern import Pattern
from SivuxEngine.Location import Location
from SivuxEngine.Exceptions import ImageMissing


class TestPatternFromNumpyArray:
    def test_sets_image_directly(self, white_needle):
        p = Pattern(white_needle)
        assert p.image is white_needle
        assert p.isimage_pattern() is True

    def test_path_is_none(self, white_needle):
        p = Pattern(white_needle)
        assert p.path is None


class TestPatternFromFile:
    def test_loads_image_when_file_on_sys_path(self, temp_image_file, monkeypatch):
        directory = os.path.dirname(temp_image_file)
        filename = os.path.basename(temp_image_file)

        monkeypatch.syspath_prepend(directory)
        p = Pattern(filename)

        assert p.path == temp_image_file
        assert p.image is not None
        assert p.image.shape[2] == 3  # BGR

    def test_raises_image_missing_when_not_found(self):
        with pytest.raises(ImageMissing):
            Pattern("nonexistent_image_12345.png")

    def test_image_missing_message_contains_filename(self):
        with pytest.raises(ImageMissing, match="nonexistent"):
            Pattern("nonexistent_image_12345.png")


class TestPatternSimilarity:
    def test_default_similarity(self):
        p = Pattern()
        assert p.similarity == 0.5

    def test_custom_similarity(self, white_needle):
        p = Pattern(white_needle, sim=0.9)
        assert p.similarity == 0.9

    def test_similar_returns_new_pattern(self, temp_image_file, monkeypatch):
        monkeypatch.syspath_prepend(os.path.dirname(temp_image_file))
        p = Pattern(os.path.basename(temp_image_file), sim=0.5)
        p2 = p.similar(0.95)

        assert p2.similarity == 0.95
        assert p.similarity == 0.5

    def test_exact_returns_similarity_one(self, temp_image_file, monkeypatch):
        monkeypatch.syspath_prepend(os.path.dirname(temp_image_file))
        p = Pattern(os.path.basename(temp_image_file), sim=0.5)
        p2 = p.exact()

        assert p2.similarity == 1.0


class TestPatternOffset:
    def test_target_offset_returns_new_pattern(self, temp_image_file, monkeypatch):
        monkeypatch.syspath_prepend(os.path.dirname(temp_image_file))
        p = Pattern(os.path.basename(temp_image_file))
        p2 = p.target_offset(10, 20)

        assert p2.offset.x == 10
        assert p2.offset.y == 20
        assert p.offset.x == 0

    def test_default_offset_is_zero(self, white_needle):
        p = Pattern(white_needle)
        assert p.offset.x == 0
        assert p.offset.y == 0


class TestPatternClone:
    def test_cloning_copies_all_fields(self, white_needle):
        original = Pattern(white_needle, sim=0.85)
        clone = Pattern(original)

        assert clone.similarity == original.similarity
        assert clone.image is original.image
        assert clone.offset.x == original.offset.x
        assert clone.offset.y == original.offset.y
        assert clone.isimage_pattern() == original.isimage_pattern()

    def test_clone_offset_is_independent(self, white_needle):
        original = Pattern(white_needle)
        clone = Pattern(original)
        clone.offset = Location(99, 99)

        assert original.offset.x == 0
        assert original.offset.y == 0


class TestPatternNoSideEffects:
    """Verify Pattern no longer has module-level Mouse / Keyboard instances."""

    def test_no_module_level_mouse(self):
        import SivuxEngine.Pattern as pat_module

        assert not hasattr(pat_module, "Mouse")


class TestPatternInvalidInput:
    def test_raises_on_unrecognized_type(self):
        with pytest.raises(TypeError, match="Unrecognized argument"):
            Pattern(12345)
