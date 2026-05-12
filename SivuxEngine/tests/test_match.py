import numpy as np
import pytest

from SivuxEngine.Match import NaiveMatcher, Match
from SivuxEngine.Location import Location


class TestNaiveMatcherFindBest:
    def test_finds_needle_at_correct_position(self, haystack_with_needle, white_needle):
        haystack, expected_pos = haystack_with_needle
        matcher = NaiveMatcher(haystack)
        result = matcher.find_best(white_needle, similarity=0.9)

        assert result is not None
        position, confidence = result
        assert position == expected_pos
        assert confidence > 0.9

    def test_returns_none_when_no_match(self, gray_haystack, white_needle):
        matcher = NaiveMatcher(gray_haystack)
        result = matcher.find_best(white_needle, similarity=0.99)

        assert result is None

    def test_confidence_is_float(self, haystack_with_needle, white_needle):
        haystack, _ = haystack_with_needle
        matcher = NaiveMatcher(haystack)
        result = matcher.find_best(white_needle, similarity=0.5)

        assert result is not None
        _, confidence = result
        assert isinstance(confidence, float)


class TestNaiveMatcherFindAll:
    def test_finds_multiple_needles(self, gray_haystack, white_needle):
        haystack = gray_haystack.copy()
        haystack[20:40, 30:50] = white_needle
        haystack[120:140, 150:170] = white_needle

        matcher = NaiveMatcher(haystack)
        matches = matcher.find_all_matches(white_needle, similarity=0.9)

        assert len(matches) >= 2

    def test_returns_empty_when_no_matches(self, gray_haystack, white_needle):
        matcher = NaiveMatcher(gray_haystack)
        matches = matcher.find_all_matches(white_needle, similarity=0.99)

        assert matches == []

    def test_matches_contain_position_and_confidence(self, haystack_with_needle, white_needle):
        haystack, _ = haystack_with_needle
        matcher = NaiveMatcher(haystack)
        matches = matcher.find_all_matches(white_needle, similarity=0.9)

        assert len(matches) >= 1
        for position, confidence in matches:
            assert isinstance(position, tuple)
            assert len(position) == 2
            assert isinstance(confidence, (float, np.floating))


class TestMatchInit:
    def test_with_tuple_target(self):
        m = Match(0.95, (100, 200), ((100, 200), (20, 20)))
        assert m.score == 0.95
        assert isinstance(m.target, Location)
        assert m.target.x == 100
        assert m.target.y == 200

    def test_with_location_target(self):
        loc = Location(50, 75)
        m = Match(0.8, loc, ((50, 75), (10, 10)))
        assert m.target is loc
        assert m.target.x == 50
        assert m.target.y == 75

    def test_with_falsy_target_raises(self):
        with pytest.raises(TypeError, match="Match expected target"):
            Match(0.5, None, ((0, 0), (10, 10)))

        with pytest.raises(TypeError, match="Match expected target"):
            Match(0.5, (), ((0, 0), (10, 10)))

    def test_score_is_float(self):
        m = Match(1, (10, 20), ((10, 20), (5, 5)))
        assert isinstance(m.score, float)


class TestMatchGetLocation:
    def test_returns_target(self):
        m = Match(0.9, (30, 40), ((30, 40), (10, 10)))
        loc = m.get_location()
        assert isinstance(loc, Location)
        assert loc.x == 30
        assert loc.y == 40
