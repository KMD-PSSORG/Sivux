from SivuxEngine.Location import Location


class TestLocationInit:
    def test_stores_int_coords(self):
        loc = Location(10, 20)
        assert loc.x == 10
        assert loc.y == 20

    def test_truncates_floats_to_int(self):
        loc = Location(10.7, 20.3)
        assert loc.x == 10
        assert loc.y == 20
        assert isinstance(loc.x, int)
        assert isinstance(loc.y, int)


class TestLocationAccessors:
    def test_get_x(self):
        loc = Location(5, 15)
        assert loc.get_x() == 5

    def test_get_y(self):
        loc = Location(5, 15)
        assert loc.get_y() == 15


class TestSetLocation:
    def test_updates_coords(self):
        loc = Location(0, 0)
        loc.set_location(99, 42)
        assert loc.x == 99
        assert loc.y == 42

    def test_returns_self(self):
        loc = Location(0, 0)
        result = loc.set_location(1, 2)
        assert result is loc

    def test_truncates_floats(self):
        loc = Location(0, 0)
        loc.set_location(3.9, 7.1)
        assert loc.x == 3
        assert loc.y == 7


class TestOffset:
    def test_returns_new_location_with_offset(self):
        loc = Location(10, 20)
        new_loc = loc.offset(5, -3)
        assert new_loc.x == 15
        assert new_loc.y == 17

    def test_does_not_mutate_original(self):
        loc = Location(10, 20)
        loc.offset(5, -3)
        assert loc.x == 10
        assert loc.y == 20

    def test_returns_location_instance(self):
        loc = Location(0, 0)
        new_loc = loc.offset(1, 1)
        assert isinstance(new_loc, Location)

    def test_zero_offset(self):
        loc = Location(10, 20)
        new_loc = loc.offset(0, 0)
        assert new_loc.x == 10
        assert new_loc.y == 20
        assert new_loc is not loc

