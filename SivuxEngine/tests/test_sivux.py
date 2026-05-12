"""Tests for the high-level Sivux API.

After the R1 refactor, _ensure_initialized() is lazy, so we can simply
set _initialized = True and inject mock _mouse / _keyboard without any
sys.modules gymnastics or Pattern.Mouse patching.
"""
import pytest
from unittest.mock import patch, MagicMock

from SivuxEngine.Match import Match
from SivuxEngine.Location import Location
from SivuxEngine.Exceptions import FindFailed
import SivuxEngine.Sivux as _sivux


def _make_match(score, x=50, y=80):
    loc = Location(x, y)
    return Match(score, loc, ((x, y), (20, 20)))


@pytest.fixture(autouse=True)
def patch_sivux():
    """Inject mock mouse/keyboard and mark the module as initialised."""
    mock_screen_instance = MagicMock()
    mock_screen_cls = MagicMock(return_value=mock_screen_instance)
    mock_mouse = MagicMock()
    mock_keyboard = MagicMock()

    # Prevent lazy init from creating real instances
    _sivux._initialized = True
    _sivux._mouse = mock_mouse
    _sivux._keyboard = mock_keyboard
    _sivux._should_break = False

    with patch("SivuxEngine.Sivux.Screen", mock_screen_cls):
        yield {
            "screen_cls": mock_screen_cls,
            "screen": mock_screen_instance,
            "mouse": mock_mouse,
            "keyboard": mock_keyboard,
        }

    # Reset after each test
    _sivux._initialized = False
    _sivux._mouse = None
    _sivux._keyboard = None
    _sivux._should_break = False


class TestClick:
    def test_click_succeeds_when_match_is_good(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            _sivux.click("test.png", (0.8, None, None), timeout=0)

        mocks["mouse"].move_speed.assert_called_once()
        mocks["mouse"].click.assert_called_once()

    def test_click_raises_find_failed_on_low_score(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.3)

        with patch("SivuxEngine.Sivux.Pattern"):
            with patch("SivuxEngine.Sivux._log_find_failed"):
                with pytest.raises(FindFailed):
                    _sivux.click("test.png", (0.8, None, None), timeout=0)

    def test_click_uses_offset_when_provided(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95, x=50, y=80)

        with patch("SivuxEngine.Sivux.Pattern"):
            _sivux.click("test.png", (0.8, 10, 20), timeout=0)

        loc_arg = mocks["mouse"].move_speed.call_args[0][0]
        assert loc_arg.x == 60
        assert loc_arg.y == 100

    def test_click_defaults_confidence_when_picture_info_is_none(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern") as mock_pattern_cls:
            _sivux.click("test.png", None, timeout=0)

        mock_pattern_cls.assert_called_once_with("test.png", sim=0.8)


class TestExists:
    def test_returns_true_when_match_found(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            result = _sivux.exists("test.png", (0.8, None, None), timeout=0)

        assert result is True

    def test_returns_false_when_no_match(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.3)

        with patch("SivuxEngine.Sivux.Pattern"):
            result = _sivux.exists("test.png", (0.8, None, None), timeout=0)

        assert result is False


class TestWait:
    def test_wait_with_image_calls_exists_logic(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            _sivux.wait("test.png", (0.8, None, None), timeout=0)

        mocks["screen"].find_best.assert_called()


class TestWaitClick:
    def test_wait_click_forwards_args_correctly(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            _sivux.wait_click("test.png", (0.8, None, None), timeout=0)

        mocks["screen"].find_best.assert_called()
        mocks["mouse"].click.assert_called()


class TestRightClick:
    def test_right_click_succeeds(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            _sivux.right_click("test.png", (0.8, None, None), timeout=0)

        mocks["mouse"].click.assert_called_once_with(button="right")


class TestDoubleClick:
    def test_double_click_clicks_twice(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            _sivux.double_click("test.png", (0.8, None, None), timeout=0)

        assert mocks["mouse"].click.call_count == 2


class TestDeprecationAliases:
    def test_clickIfExists_emits_warning(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            with pytest.warns(DeprecationWarning, match="clickIfExists"):
                _sivux.clickIfExists("test.png", (0.8, None, None), timeout=0)

    def test_rightClick_emits_warning(self, patch_sivux):
        mocks = patch_sivux
        mocks["screen"].find_best.return_value = _make_match(0.95)

        with patch("SivuxEngine.Sivux.Pattern"):
            with pytest.warns(DeprecationWarning, match="rightClick"):
                _sivux.rightClick("test.png", (0.8, None, None), timeout=0)

    def test_markall_emits_warning(self, patch_sivux):
        with pytest.warns(DeprecationWarning, match="markall"):
            _sivux.markall()


