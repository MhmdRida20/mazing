"""Render a Maze as colored terminal text.

This class owns the entire coordinate transformation from a maze cell to
the terminal:

    cell (x, y)  ->  display-grid (dr, dc)  ->  terminal (row, col)

Centralizing the chain here means the ``(x, y)`` convention defined in
:mod:`maze` is applied in exactly one place, so the row/column order
cannot drift out of sync between drawing and animation.

The maze is drawn as a "double grid": for ``W`` x ``H`` cells the display
grid is ``(2W+1)`` x ``(2H+1)`` positions, with walls on the even rows and
columns and cell interiors on the odd ones. The solution path is a
continuous ribbon (cells plus the passages connecting them) using a
gradient that brightens toward the leading end.
"""

from .colors import RESET, RGB, Theme, bg, lerp
from .maze import Maze, WALL_EAST, WALL_NORTH, WALL_SOUTH, WALL_WEST

# How far the trail's leading end is blended toward white (0-1).
_HEAD_MIX = 0.6


class Renderer:
    """Renders a maze to colored text and computes paint positions."""

    def __init__(self, maze: Maze, block_width: int = 2) -> None:
        """Bind the renderer to a maze.

        Args:
            maze: The maze to draw.
            block_width: Characters per display position. Two keeps the
                cells roughly square; one makes a narrower maze.
        """
        self.maze = maze
        self.block_width = block_width

    # --- the single source of truth for coordinate mapping ---

    def display_dimensions(self) -> tuple[int, int]:
        """Return the ``(rows, cols)`` of the display grid."""
        return (2 * self.maze.height + 1, 2 * self.maze.width + 1)

    def _cell_to_display(self, x: int, y: int) -> tuple[int, int]:
        """Map a cell ``(x, y)`` to its display-grid ``(dr, dc)``."""
        return (2 * y + 1, 2 * x + 1)

    def _display_to_cell(self, dr: int, dc: int) -> tuple[int, int]:
        """Map a display interior ``(dr, dc)`` back to a cell ``(x, y)``."""
        return ((dc - 1) // 2, (dr - 1) // 2)

    def _display_to_terminal(self, dr: int, dc: int) -> tuple[int, int]:
        """Map a display ``(dr, dc)`` to a 1-indexed terminal cell."""
        return (dr + 1, dc * self.block_width + 1)

    # --- solution trail ---

    def _overlay(self) -> list[tuple[int, int]]:
        """Ordered display positions of the trail (cells plus slots)."""
        cells = self.maze.path
        positions: list[tuple[int, int]] = []
        if not cells:
            return positions
        previous = self._cell_to_display(*cells[0])
        positions.append(previous)
        for cell in cells[1:]:
            current = self._cell_to_display(*cell)
            slot = (
                (previous[0] + current[0]) // 2,
                (previous[1] + current[1]) // 2,
            )
            positions.append(slot)
            positions.append(current)
            previous = current
        return positions

    def _trail(self, theme: Theme) -> list[tuple[tuple[int, int], RGB]]:
        """Ordered ``(display_position, color)`` pairs for the trail.

        Entry and exit cells are skipped so they keep their own colors.
        """
        overlay = self._overlay()
        total = len(overlay)
        pairs: list[tuple[tuple[int, int], RGB]] = []
        if total == 0:
            return pairs
        head = lerp(theme.path, (255, 255, 255), _HEAD_MIX)
        entry_d = self._cell_to_display(*self.maze.entry)
        exit_d = self._cell_to_display(*self.maze.exit_)
        denom = total - 1 if total > 1 else 1
        for index, pos in enumerate(overlay):
            if pos in (entry_d, exit_d):
                continue
            pairs.append((pos, lerp(theme.path, head, index / denom)))
        return pairs

    def trail_frames(self, theme: Theme) -> list[tuple[int, int, RGB]]:
        """Ordered ``(terminal_row, terminal_col, color)`` paint steps.

        Used by the reveal animation so it never computes positions.
        """
        frames: list[tuple[int, int, RGB]] = []
        for pos, color in self._trail(theme):
            row, col = self._display_to_terminal(*pos)
            frames.append((row, col, color))
        return frames

    # --- wall and cell colors ---

    def _horizontal_wall(self, theme: Theme, dr: int, dc: int) -> RGB:
        """Color of a horizontal wall slot (boundary between rows)."""
        x = (dc - 1) // 2
        upper_y = dr // 2 - 1
        if upper_y < 0:
            closed = self.maze.wall(x, 0, WALL_NORTH)
        elif upper_y >= self.maze.height - 1:
            closed = self.maze.wall(x, self.maze.height - 1, WALL_SOUTH)
        else:
            lower_y = upper_y + 1
            if (
                self.maze.is_pattern(x, upper_y)
                and self.maze.is_pattern(x, lower_y)
            ):
                return theme.pattern
            closed = self.maze.wall(x, upper_y, WALL_SOUTH)
        return theme.wall if closed else theme.passage

    def _vertical_wall(self, theme: Theme, dr: int, dc: int) -> RGB:
        """Color of a vertical wall slot (boundary between columns)."""
        y = (dr - 1) // 2
        left_x = dc // 2 - 1
        if left_x < 0:
            closed = self.maze.wall(0, y, WALL_WEST)
        elif left_x >= self.maze.width - 1:
            closed = self.maze.wall(self.maze.width - 1, y, WALL_EAST)
        else:
            right_x = left_x + 1
            if (
                self.maze.is_pattern(left_x, y)
                and self.maze.is_pattern(right_x, y)
            ):
                return theme.pattern
            closed = self.maze.wall(left_x, y, WALL_EAST)
        return theme.wall if closed else theme.passage

    def _interior(self, theme: Theme, dr: int, dc: int) -> RGB:
        """Color of a cell interior position."""
        x, y = self._display_to_cell(dr, dc)
        if self.maze.is_entry(x, y):
            return theme.entry
        if self.maze.is_exit(x, y):
            return theme.exit_
        if self.maze.is_pattern(x, y):
            return theme.pattern
        return theme.passage

    def render(self, theme: Theme, show_path: bool) -> str:
        """Return the maze as a newline-separated colored string."""
        block = " " * self.block_width
        trail = dict(self._trail(theme)) if show_path else {}
        rows, cols = self.display_dimensions()
        lines: list[str] = []
        for dr in range(rows):
            row_even = dr % 2 == 0
            chunks: list[str] = []
            for dc in range(cols):
                if (dr, dc) in trail:
                    color = trail[(dr, dc)]
                elif row_even and dc % 2 == 0:
                    color = theme.wall
                elif row_even:
                    color = self._horizontal_wall(theme, dr, dc)
                elif dc % 2 == 0:
                    color = self._vertical_wall(theme, dr, dc)
                else:
                    color = self._interior(theme, dr, dc)
                chunks.append(bg(color) + block)
            lines.append("".join(chunks) + RESET)
        return "\n".join(lines)
