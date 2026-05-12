"""Basic 2D point class for screen coordinates."""
from __future__ import annotations


class Location:
    """Pure data class representing a 2D point on screen."""

    def __init__(self, x: int | float, y: int | float) -> None:
        self.set_location(x, y)

    def get_x(self) -> int:
        """Returns the X-component of the location."""
        return self.x

    def get_y(self) -> int:
        """Returns the Y-component of the location."""
        return self.y

    def set_location(self, x: int | float, y: int | float) -> Location:
        """Set the location of this object to the specified coordinates."""
        self.x = int(x)
        self.y = int(y)
        return self

    def offset(self, dx: int, dy: int) -> Location:
        """Return a new Location offset by (*dx*, *dy*) pixels from this one."""
        return Location(self.x + dx, self.y + dy)
