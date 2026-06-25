"""Low-level terminal screen control via ANSI escape sequences.

Centralizes cursor movement and clearing so the rest of the program
can redraw in place (no full-screen clears mid-animation), which is
what keeps motion smooth and flicker-free.
"""

import sys

_HOME = "\033[H"
_CLEAR_TO_END = "\033[J"
_HIDE_CURSOR = "\033[?25l"
_SHOW_CURSOR = "\033[?25h"
_CLEAR_FULL_VISIBLE_SCREEN = "\033[2J"
_CLEAR_SCROLLBACK_BUFFER = "\033[3J"


def write(text: str) -> None:
    """Write text to standard output without flushing."""
    sys.stdout.write(text)


def flush() -> None:
    """Flush standard output."""
    sys.stdout.flush()


def home() -> None:
    """Move the cursor to the top-left corner without clearing."""
    sys.stdout.write(_HOME)


def clear_to_end() -> None:
    """Clear everything from the cursor to the end of the screen."""
    sys.stdout.write(_CLEAR_TO_END)


def clear_screen() -> None:
    """Move home, clear the whole screen, and flush."""
    sys.stdout.write(_HOME + _CLEAR_TO_END +
                     _CLEAR_SCROLLBACK_BUFFER +
                     _CLEAR_FULL_VISIBLE_SCREEN)
    sys.stdout.flush()


def hide_cursor() -> None:
    """Hide the terminal cursor."""
    sys.stdout.write(_HIDE_CURSOR)


def show_cursor() -> None:
    """Show the terminal cursor."""
    sys.stdout.write(_SHOW_CURSOR)


def move_to(row: int, col: int) -> None:
    """Move the cursor to a 1-indexed ``(row, col)`` position."""
    sys.stdout.write(f"\033[{row};{col}H")
