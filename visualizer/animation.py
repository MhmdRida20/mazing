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
_MIN_DELAY = 0.08
_MAX_DELAY = 0.35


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

    # Redraw the base maze (without the path) at the top of the screen
    # so the paint positions stay correct even if the input line caused
    # the terminal to scroll.
    screen.hide_cursor()
    screen.home()
    screen.write(renderer.render(theme, False))
    screen.flush()

    # If the maze is taller than the terminal, writing it scrolled the
    # screen, so row 1 of the maze is no longer row 1 of the viewport.
    # Shift paint positions by that scroll offset, skipping frames that
    # landed off-screen (they're still drawn correctly by the final,
    # non-animated render).
    display_rows, _ = renderer.display_dimensions()
    terminal_lines = shutil.get_terminal_size().lines
    offset = max(0, display_rows - terminal_lines)

    block = " " * renderer.block_width
    delay = _delay_for(len(frames))
    for row, col, color in frames:
        visible_row = row - offset
        if 1 <= visible_row <= terminal_lines:
            screen.move_to(visible_row, col)
            screen.write(bg(color) + block + RESET)
            screen.flush()
        if on_step is not None:
            on_step()
        time.sleep(delay)

    screen.show_cursor()
    screen.flush()
