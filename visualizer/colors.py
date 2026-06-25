"""ANSI colors and theme management for the maze visualizer.

This module defines the color palettes used to render the maze in the
terminal. Colors are expressed as 24-bit RGB tuples and converted to
ANSI escape sequences on demand. Several themes are provided and can be
cycled through at runtime via :class:`Palette`.
"""

from dataclasses import dataclass

# Type alias for a 24-bit color expressed as (red, green, blue), 0-255.
RGB = tuple[int, int, int]

# Escape sequence that clears all styling. Append it at the end of every
# styled line, otherwise the background color bleeds into the menu.
RESET = "\033[0m"


def bg(color: RGB) -> str:
    """Return the ANSI escape code that sets a background color.

    Args:
        color: A ``(red, green, blue)`` tuple, each component in 0-255.

    Returns:
        The ANSI 24-bit (truecolor) background escape sequence.
    """
    red, green, blue = color
    return f"\033[48;2;{red};{green};{blue}m"


def lerp(start: RGB, end: RGB, t: float) -> RGB:
    """Linearly interpolate between two colors.

    Args:
        start: Color returned when ``t`` is 0.
        end: Color returned when ``t`` is 1.
        t: Blend factor in the range [0, 1].

    Returns:
        The interpolated ``(red, green, blue)`` color.
    """
    return (
        round(start[0] + (end[0] - start[0]) * t),
        round(start[1] + (end[1] - start[1]) * t),
        round(start[2] + (end[2] - start[2]) * t),
    )


@dataclass(frozen=True)
class Theme:
    """A complete color palette for rendering a maze.

    Attributes:
        name: Human-readable theme name.
        wall: Background color of wall segments.
        entry: Background color of the entry cell.
        exit_: Background color of the exit cell.
        pattern: Background color of the "42" pattern cells.
        path: Background color of the solution path cells.
        passage: Background color of open passages.
    """

    name: str
    wall: RGB
    entry: RGB
    exit_: RGB
    pattern: RGB
    path: RGB
    passage: RGB = (0, 0, 0)


# The palettes use darker maze foundations so the 42 pattern can read as
# a distinct logo instead of blending into the walls.
THEMES: list[Theme] = [
    Theme(
        name="Classic",
        wall=(214, 220, 230),
        entry=(255, 95, 190),
        exit_=(255, 88, 88),
        pattern=(96, 180, 255),
        path=(100, 50, 150),
        passage=(16, 18, 28),
    ),
    Theme(
        name="Ocean",
        wall=(93, 196, 255),
        entry=(255, 127, 214),
        exit_=(255, 106, 106),
        pattern=(31, 122, 201),
        path=(255, 228, 112),
        passage=(8, 22, 35),
    ),
    Theme(
        name="Forest",
        wall=(142, 222, 118),
        entry=(242, 132, 255),
        exit_=(255, 100, 92),
        pattern=(50, 150, 92),
        path=(0, 100, 255),
        passage=(12, 26, 16),
    ),
    Theme(
        name="Amber",
        wall=(255, 197, 92),
        entry=(255, 110, 198),
        exit_=(255, 95, 72),
        pattern=(194, 128, 33),
        path=(0, 0, 255),
        passage=(28, 18, 8),
    ),
]


class Palette:
    """Tracks the active theme and cycles through the available ones."""

    def __init__(self) -> None:
        """Initialize the palette with the first theme selected."""
        self._index = 0

    @property
    def current(self) -> Theme:
        """Return the currently selected theme."""
        return THEMES[self._index]

    def rotate(self) -> Theme:
        """Advance to the next theme and return it."""
        self._index = (self._index + 1) % len(THEMES)
        return self.current
