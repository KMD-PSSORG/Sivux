from SivuxEngine.Keycodes import (
    SPECIAL_KEYCODES,
    REGULAR_KEYCODES,
    UPPERCASE_KEYCODES,
    ALTGR_KEYCODES,
    REGULAR_ACCENT,
    UPPERCASE_ACCENT,
)


class TestRegularKeycodes:
    def test_all_values_are_strings(self):
        for key, value in REGULAR_KEYCODES.items():
            assert isinstance(value, str), f"REGULAR_KEYCODES[{key!r}] = {value!r} is not a string"

    def test_contains_lowercase_letters(self):
        for c in "abcdefghijklmnopqrstuvwxyz":
            assert c in REGULAR_KEYCODES

    def test_contains_digits(self):
        for d in "0123456789":
            assert d in REGULAR_KEYCODES


class TestUppercaseKeycodes:
    def test_all_values_are_strings(self):
        for key, value in UPPERCASE_KEYCODES.items():
            assert isinstance(value, str), f"UPPERCASE_KEYCODES[{key!r}] = {value!r} is not a string"

    def test_contains_uppercase_letters(self):
        for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
            assert c in UPPERCASE_KEYCODES


class TestAltGrKeycodes:
    def test_all_values_are_strings(self):
        for key, value in ALTGR_KEYCODES.items():
            assert isinstance(value, str), f"ALTGR_KEYCODES[{key!r}] = {value!r} is not a string"


class TestAccentMaps:
    def test_regular_accent_values_are_two_element_lists(self):
        for key, value in REGULAR_ACCENT.items():
            assert isinstance(value, list), f"REGULAR_ACCENT[{key!r}] should be a list"
            assert len(value) == 2, f"REGULAR_ACCENT[{key!r}] should have 2 elements, got {len(value)}"

    def test_uppercase_accent_values_are_two_element_lists(self):
        for key, value in UPPERCASE_ACCENT.items():
            assert isinstance(value, list), f"UPPERCASE_ACCENT[{key!r}] should be a list"
            assert len(value) == 2, f"UPPERCASE_ACCENT[{key!r}] should have 2 elements, got {len(value)}"


class TestNoKeyOverlap:
    def test_regular_and_uppercase_keys_do_not_overlap(self):
        overlap = set(REGULAR_KEYCODES.keys()) & set(UPPERCASE_KEYCODES.keys())
        assert not overlap, f"Keys overlap between REGULAR and UPPERCASE: {overlap}"

    def test_special_keycodes_have_known_keys(self):
        expected = {"ENTER", "TAB", "BACKSPACE", "SHIFT", "CTRL", "ALT", "ESC", "SPACE", "DELETE", "WIN"}
        for key in expected:
            assert key in SPECIAL_KEYCODES, f"Missing expected special key: {key}"
