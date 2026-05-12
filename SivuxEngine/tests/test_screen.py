"""Tests for Screen using constructor-injected mock PlatformManager.

No more module-level patching needed thanks to R1 refactor.
"""
import cv2
import numpy as np
import pytest
from unittest.mock import MagicMock

from SivuxEngine.Match import Match
from SivuxEngine.Location import Location
from SivuxEngine.Screen import Screen
from SivuxEngine.Pattern import Pattern


SCREEN_BOUNDS = (0, 0, 200, 200)


@pytest.fixture
def mock_pm(haystack_with_needle):
    """A mock PlatformManager that returns synthetic images."""
    haystack, _ = haystack_with_needle
    pm = MagicMock()
    pm.get_screen_bounds.return_value = SCREEN_BOUNDS
    pm.get_bitmap_from_rect.return_value = haystack
    return pm


@pytest.fixture
def mock_pm_no_match(gray_haystack):
    """A mock PlatformManager with no needle present."""
    pm = MagicMock()
    pm.get_screen_bounds.return_value = SCREEN_BOUNDS
    pm.get_bitmap_from_rect.return_value = gray_haystack
    return pm


@pytest.fixture
def needle_file(tmp_path, white_needle):
    """Write needle image to a temp file and return the path."""
    path = tmp_path / "needle.png"
    cv2.imwrite(str(path), white_needle)
    return str(path)


class TestScreenFindBest:
    def test_returns_match_with_high_score(self, mock_pm, needle_file):
        screen = Screen(0, platform_manager=mock_pm)
        pattern = Pattern(needle_file, sim=0.9)
        match = screen.find_best(pattern)

        assert isinstance(match, Match)
        assert match.score > 0.9

    def test_returns_correct_location(self, mock_pm, needle_file):
        screen = Screen(0, platform_manager=mock_pm)
        pattern = Pattern(needle_file, sim=0.9)
        match = screen.find_best(pattern)
        loc = match.get_location()

        assert isinstance(loc, Location)
        assert loc.x == 50
        assert loc.y == 80

    def test_returns_low_score_when_no_match(self, mock_pm_no_match, needle_file):
        screen = Screen(0, platform_manager=mock_pm_no_match)
        pattern = Pattern(needle_file, sim=0.99)
        match = screen.find_best(pattern)

        assert isinstance(match, Match)
        assert match.score < 0.99


class TestScreenGetBounds:
    def test_delegates_to_platform_manager(self, mock_pm):
        screen = Screen(0, platform_manager=mock_pm)
        bounds = screen.get_bounds()

        assert bounds == SCREEN_BOUNDS
        mock_pm.get_screen_bounds.assert_called_with(screen_id=0)


class TestScreenFindAll:
    def test_returns_matches_iterator(self, mock_pm, needle_file):
        screen = Screen(0, platform_manager=mock_pm)
        pattern = Pattern(needle_file, sim=0.9)
        matches = list(screen.find_all(pattern))

        assert len(matches) >= 1
        for m in matches:
            assert isinstance(m, Match)
            assert m.score > 0.9

    def test_returns_empty_when_no_match(self, mock_pm_no_match, needle_file):
        screen = Screen(0, platform_manager=mock_pm_no_match)
        pattern = Pattern(needle_file, sim=0.99)
        matches = list(screen.find_all(pattern))

        assert matches == []
