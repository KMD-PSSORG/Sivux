from SivuxEngine.Exceptions import FindFailed, ImageMissing


class TestFindFailed:
    def test_is_exception_subclass(self):
        assert issubclass(FindFailed, Exception)

    def test_stores_message(self):
        exc = FindFailed("could not find image")
        assert "could not find image" in str(exc)

    def test_can_be_raised_and_caught(self):
        try:
            raise FindFailed("test error")
        except FindFailed as e:
            assert "test error" in str(e)


class TestImageMissing:
    def test_is_exception_subclass(self):
        assert issubclass(ImageMissing, Exception)

    def test_stores_message(self):
        exc = ImageMissing("file not found")
        assert "file not found" in str(exc)

    def test_can_be_raised_and_caught(self):
        try:
            raise ImageMissing("missing.png")
        except ImageMissing as e:
            assert "missing.png" in str(e)
