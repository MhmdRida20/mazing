from enum import IntFlag


class Wall(IntFlag):
    """Represents the walls of a maze cell using bit flags."""
    NONE = 0b0000
    NORTH = 0b0001
    EAST = 0b0010
    SOUTH = 0b0100
    WEST = 0b1000
    ALL = 0b1111

    def letter(self) -> str:
        """Return a single-letter representation for a single-direction Wall.

        Returns one of 'N', 'E', 'S', 'W'. If called on a combined mask, the
        first matching direction in NESW order is returned.
        """
        mapping = {
            Wall.NORTH: 'N',
            Wall.EAST: 'E',
            Wall.SOUTH: 'S',
            Wall.WEST: 'W',
        }
        for w, ch in mapping.items():
            if w == self:
                return ch
        return '?'


class Cell:
    """Represents a single maze cell with walls and visitation state.

    Attributes:
        walls: Current wall flags for the cell.
        visited: Whether the cell has been visited during maze generation.
        x: Row coordinate of the cell in the maze grid.
        y: Column coordinate of the cell in the maze grid.
    """

    def __init__(self, x: int, y: int) -> None:
        self.walls: Wall = Wall.ALL
        self.visited: bool = False
        self.x: int = x
        self.y: int = y
        self.is_main_path_cell: bool = False
        self.is_other_path_cell: bool = False
        self.is_branch_cell: bool = False

    def to_hex(self) -> str:
        """Return hex value of wall status."""
        return format(self.walls.value, 'X')

    def has_wall(self, direction: Wall) -> bool:
        """Check if a specific wall exists."""
        return bool(self.walls & direction)

    def remove_wall(self, direction: Wall) -> None:
        """Open/remove a specific wall."""
        self.walls &= ~direction
