"""Domain model for a parsed maze and its coordinate convention.

Cell coordinates are ``(x, y)``: ``x`` is the column (``0 .. width-1``)
and ``y`` is the row (``0 .. height-1``), matching the order used by the
configuration and output files. This module is the single place where
that convention is defined, so the rest of the program asks the maze
questions in ``(x, y)`` terms and never reinterprets the order.
"""

from collections.abc import Iterator

# Wall bit masks. A set bit means the corresponding wall is closed.
WALL_NORTH = 1
WALL_EAST = 2
WALL_SOUTH = 4
WALL_WEST = 8

# A cell with all four walls closed is part of the "42" pattern.
FULLY_CLOSED = 0xF

# Mapping from a path letter to the (dx, dy) step it represents.
_MOVES: dict[str, tuple[int, int]] = {
    "N": (0, -1),
    "S": (0, 1),
    "E": (1, 0),
    "W": (-1, 0),
}


def _parse_coordinate(line: str) -> tuple[int, int]:
    """Parse an ``"x,y"`` coordinate line into an ``(int, int)`` tuple."""
    parts = line.split(",")
    if len(parts) != 2:
        raise ValueError(f"Invalid coordinate line: {line!r}")
    try:
        return int(parts[0]), int(parts[1])
    except ValueError as exc:
        raise ValueError(f"Invalid coordinate line: {line!r}") from exc


def _parse_grid(grid_lines: list[str]) -> list[list[int]]:
    """Convert hexadecimal grid lines into a 2D list of wall masks."""
    if not grid_lines:
        raise ValueError("Maze file contains no grid data")
    width = len(grid_lines[0])
    grid: list[list[int]] = []
    for index, line in enumerate(grid_lines):
        if len(line) != width:
            raise ValueError(
                f"Row {index} has length {len(line)}, expected {width}"
            )
        try:
            grid.append([int(char, 16) for char in line])
        except ValueError as exc:
            raise ValueError(
                f"Row {index} contains a non-hexadecimal digit"
            ) from exc
    return grid


class Maze:
    """A parsed maze: its walls, entry, exit and solution path.

    Every coordinate exposed or accepted by this class is ``(x, y)``
    with ``x`` the column and ``y`` the row.
    """

    def __init__(
        self,
        grid: list[list[int]],
        entry: tuple[int, int],
        exit_: tuple[int, int],
        path: list[tuple[int, int]],
    ) -> None:
        """Store the grid and key cells; size is derived from the grid."""
        self._grid = grid
        self.entry = entry
        self.exit_ = exit_
        self.path = path
        self.height = len(grid)
        self.width = len(grid[0]) if grid else 0

    @classmethod
    def from_file(cls, file_name: str) -> "Maze":
        """Build a maze by parsing an output file.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file content is malformed.
        """
        with open(file_name, "r", encoding="utf-8") as maze_file:
            lines = maze_file.read().splitlines()

        grid_lines: list[str] = []
        separator = len(lines)
        for index, line in enumerate(lines):
            if line.strip() == "":
                separator = index
                break
            grid_lines.append(line)

        grid = _parse_grid(grid_lines)
        trailer = [
            line for line in lines[separator + 1:] if line.strip() != ""
        ]
        if len(trailer) < 2:
            raise ValueError("Maze file is missing entry/exit coordinates")

        # The file stores coordinates as "row,col": the first number is
        # the row (y) and the second is the column (x). Internally the
        # maze uses (x, y), so the two components are swapped here. This
        # is the single place the file's coordinate order is interpreted.
        entry_row, entry_col = _parse_coordinate(trailer[0])
        exit_row, exit_col = _parse_coordinate(trailer[1])
        entry = (entry_col, entry_row)
        exit_ = (exit_col, exit_row)
        moves = trailer[2] if len(trailer) > 2 else ""
        return cls(grid, entry, exit_, cls._trace_path(entry, moves))

    @staticmethod
    def _trace_path(
        entry: tuple[int, int], moves: str
    ) -> list[tuple[int, int]]:
        """Turn a move string into the ordered list of visited cells."""
        x, y = entry
        cells = [(x, y)]
        for letter in moves:
            if letter not in _MOVES:
                raise ValueError(f"Invalid path direction: {letter!r}")
            dx, dy = _MOVES[letter]
            x, y = x + dx, y + dy
            cells.append((x, y))
        return cells

    def value(self, x: int, y: int) -> int:
        """Return the raw wall mask of the cell at ``(x, y)``."""
        return self._grid[y][x]

    def wall(self, x: int, y: int, mask: int) -> bool:
        """Return True if the given wall of cell ``(x, y)`` is closed."""
        return bool(self._grid[y][x] & mask)

    def is_entry(self, x: int, y: int) -> bool:
        """Return True if ``(x, y)`` is the entry cell."""
        return (x, y) == self.entry

    def is_exit(self, x: int, y: int) -> bool:
        """Return True if ``(x, y)`` is the exit cell."""
        return (x, y) == self.exit_

    def is_pattern(self, x: int, y: int) -> bool:
        """Return True if ``(x, y)`` is a fully closed "42" pattern cell."""
        return self._grid[y][x] == FULLY_CLOSED

    def cells(self) -> Iterator[tuple[int, int]]:
        """Yield every cell coordinate as ``(x, y)``."""
        for y in range(self.height):
            for x in range(self.width):
                yield x, y
