"""Smooth path-reveal animation for the maze visualizer.

The reveal redraws the base maze once, then paints the solution trail
one segment at a time using paint steps supplied by the renderer. The
renderer owns all coordinate math, so this module never touches raw
positions. Drawing only the single changed cell each frame, rather than
clearing and redrawing the whole maze, keeps the motion smooth and
flicker-free.
"""

import shutil
import time
from collections.abc import Callable

from . import screen
from .colors import RESET, Theme, bg
from .renderer import Renderer

# Target reveal duration and the per-frame delay bounds, in seconds.
_DURATION_SECONDS = 1.2
_MIN_DELAY = 0.008
_MAX_DELAY = 0.035


def _delay_for(frame_count: int) -> float:
    """Pick a per-frame delay so the reveal lasts about the target time."""
    if frame_count <= 0:
        return _MIN_DELAY
    raw = _DURATION_SECONDS / frame_count
    return min(_MAX_DELAY, max(_MIN_DELAY, raw))


def reveal_path(
    renderer: Renderer,
    theme: Theme,
    on_step: Callable[[], None] | None = None,
) -> None:
    """Animate the solution path drawing itself from entry to exit.

    Args:
        renderer: Renderer bound to the maze being shown.
        theme: The active color palette.
        on_step: Optional callback invoked once per painted segment.
    """
    frames = renderer.trail_frames(theme)
    if not frames:
        return

    # If the maze is taller than the terminal, writing it scrolls rows
    # off the top into the scrollback, where they can never be painted
    # again (cursor addressing only reaches the live screen). At the
    # moment those rows scroll away the animation hasn't revealed
    # anything yet, so they're written with no path at all -- baking in
    # the finished path here would show progress ahead of the still
    # mid-animation visible rows if the user scrolled up to look. The
    # caller re-draws the whole maze with the completed path right
    # after this function returns, which is what fixes those rows up.
    display_rows, _ = renderer.display_dimensions()
    terminal_lines = shutil.get_terminal_size().lines
    offset = max(0, display_rows - terminal_lines)

    screen.hide_cursor()
    screen.home()
    screen.write(renderer.render(theme, False))
    screen.flush()

    live_frames = [frame for frame in frames if frame[0] > offset]
    block = " " * renderer.block_width
    delay = _delay_for(len(live_frames))
    for row, col, color in live_frames:
        visible_row = row - offset
        screen.move_to(visible_row, col)
        screen.write(bg(color) + block + RESET)
        screen.flush()
        if on_step is not None:
            on_step()
        time.sleep(delay)

    screen.show_cursor()
    screen.flush()
