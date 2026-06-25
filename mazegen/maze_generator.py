from functools import cached_property, reduce
from collections import deque
from random import choice
from typing import Annotated, Deque
from pydantic import BaseModel, Field, model_validator
from .entities import Cell, Wall

NonNegativeInt = Annotated[int, Field(ge=0)]


class MazeGenerator(BaseModel):
    """
    Generates a random maze and computes its solution.

    The generator supports two modes:

    - Perfect maze:
        Contains exactly one path between the entry and exit.

    - Imperfect maze:
        Contains multiple valid paths between the entry and exit.

    Optionally embeds a "42" pattern in sufficiently large mazes.
    The generated maze can be exported as a hexadecimal file and
    solved using breadth-first search.
    """

    width: int = Field(ge=2)
    height: int = Field(ge=2)
    entry: tuple[NonNegativeInt, NonNegativeInt]
    exit: tuple[NonNegativeInt, NonNegativeInt]
    perfect: bool
    output_file: str
    seed: int | None = None

    @model_validator(mode="after")
    def _validate_maze(self) -> "MazeGenerator":
        width, height = self.width, self.height
        entry_x, entry_y = self.entry
        exit_x, exit_y = self.exit

        if self.entry == self.exit:
            raise ValueError("entry and exit must be different")
        if not self._is_within_bounds(entry_x, entry_y, width, height):
            raise ValueError("entry must be within maze bounds")
        if not self._is_within_bounds(exit_x, exit_y, width, height):
            raise ValueError("exit must be within maze bounds")
        if self._has_42_pattern:
            if self.entry in self._pattern_42_cells_coords:
                raise ValueError("entry cannot be within the 42 pattern area")
            if self.exit in self._pattern_42_cells_coords:
                raise ValueError("exit cannot be within the 42 pattern area")
        return self

    @cached_property
    def _has_42_pattern(self) -> bool:
        """Computed value: True if maze dimensions are large enough
        (width >= 13 and height >= 11)"""
        return self.width >= 13 and self.height >= 11

    @cached_property
    def _pattern_42_cells_coords(self) -> list[tuple[int, int]]:
        """
        Return the coordinates of the cells forming the hidden
        '42' pattern placed at the center of the maze.
        """

        pattern_width = 7
        pattern_height = 5

        center_row = self.height // 2
        center_col = self.width // 2

        start_row = center_row - pattern_height // 2
        start_col = center_col - pattern_width // 2

        return [
            (start_row, start_col), (start_row + 1, start_col),
            (start_row + 2, start_col), (start_row + 2, start_col + 1),
            (start_row + 2, start_col + 2), (start_row + 3, start_col + 2),
            (start_row + 4, start_col + 2), (start_row, start_col + 4),
            (start_row, start_col + 5), (start_row, start_col + 6),
            (start_row + 1, start_col + 6), (start_row + 2, start_col + 6),
            (start_row + 2, start_col + 5), (start_row + 2, start_col + 4),
            (start_row + 3, start_col + 4), (start_row + 4, start_col + 4),
            (start_row + 4, start_col + 5), (start_row + 4, start_col + 6),
        ]

    @staticmethod
    def _is_within_bounds(x: int, y: int, width: int, height: int) -> bool:
        """
        Check whether a cell coordinate lies within maze boundaries.
        """
        return 0 <= x < height and 0 <= y < width

    def _get_neighbors(
            self, cell: Cell, building_path_to_exit: bool = True
    ) -> dict[Wall, Cell]:
        """Return dict of possible neighbor Cells by wall direction."""
        neighbors = {}
        x, y = cell.x, cell.y
        end_row = self.height - 1
        end_col = self.width - 1

        directions = [
            (Wall.NORTH, x > 0, x - 1, y),
            (Wall.SOUTH, x < end_row, x + 1, y),
            (Wall.WEST, y > 0, x, y - 1),
            (Wall.EAST, y < end_col, x, y + 1),
        ]

        for direction, in_bounds, nx, ny in directions:
            if not in_bounds:
                continue
            neighbor_cell = self._grid[nx][ny]
            if not neighbor_cell.visited and (
                not self._has_42_pattern
                or (nx, ny) not in self._pattern_42_cells_coords
            ):
                neighbors[direction] = neighbor_cell
            if not building_path_to_exit:
                if (
                    neighbor_cell.is_main_path_cell or
                    neighbor_cell.is_other_path_cell or
                    neighbor_cell.is_branch_cell
                ) and cell.has_wall(direction):
                    neighbors[direction] = neighbor_cell
        return neighbors

    @property
    def _non_visited_cells(self) -> list[Cell]:
        """
        Return all cells that have not yet been integrated into
        the maze structure.
        """
        return [
                cell for row in self._grid for cell in row
                if not cell.visited and (
                    not self._has_42_pattern
                    or (cell.x, cell.y) not in self._pattern_42_cells_coords
                )
            ]

    def _reset_unused_visited_cells(
            self) -> None:
        """
        Reset visited flags for cells explored during a failed
        path search.

        Cells that already belong to the maze (main path,
        secondary path, or branch) remain marked.
        """
        ignored_cells = filter(
            lambda cell: (
                cell.visited and not cell.is_main_path_cell
                and not cell.is_other_path_cell and not cell.is_branch_cell
            ), [cell for row in self._grid for cell in row]
        )
        for cell in ignored_cells:
            cell.visited = False

    def _open_corridor(
            self, cells: list[Cell], directions: list[Wall],
            is_main_path: bool = False, is_other_path: bool = False
    ) -> None:
        """
        Remove walls between consecutive cells to create a corridor.

        The corridor can be marked as:
            - main path
            - secondary path
            - branch

        Parameters
        ----------
        cells:
            Ordered list of connected cells.

        directions:
            Direction taken from each cell to the next.

        is_main_path:
            Whether the corridor belongs to the main solution path.

        is_other_path:
            Whether the corridor belongs to an alternative path.
        """
        path_point_type = (
            "is_main_path_cell"
            if is_main_path else
            "is_other_path_cell"
            if is_other_path else
            "is_branch_cell"
        )
        for i in range(len(cells) - 1):
            cells[i].remove_wall(directions[i])

            # Compute the wall opposite to the current direction
            # (N <-> S, E <-> W).
            opposite_direction = Wall(
                (directions[i].value << 2) % 0b1111
            )
            cells[i + 1].remove_wall(opposite_direction)
            setattr(cells[i], path_point_type, True)
        setattr(cells[-1], path_point_type, True)

    def _generate_main_path(self) -> None:
        """
        Generate a random path connecting the maze entry to the exit.

        Uses a depth-first search with backtracking until a valid
        route reaches the exit.
        """
        cells: list[Cell] = []
        directions: list[Wall] = []

        start = self._grid[self.entry[0]][self.entry[1]]
        end = self._grid[self.exit[0]][self.exit[1]]

        current_cell = start

        while True:
            current_cell.visited = True
            neighbors = self._get_neighbors(
                current_cell, building_path_to_exit=True
            )
            if neighbors:
                cells.append(current_cell)

                # Choose a random neighbor
                direction, neighbor_cell = choice(list(neighbors.items()))
                directions.append(direction)

                if neighbor_cell == end:
                    neighbor_cell.visited = True
                    cells.append(neighbor_cell)
                    self._open_corridor(cells, directions, is_main_path=True)
                    self._reset_unused_visited_cells()
                    return
                current_cell = neighbor_cell
            # Dead end reached -> backtrack to previous cell.
            elif cells:
                current_cell = cells.pop()
                directions.pop()
            else:
                return

    def _generate_other_path(self) -> None:
        """
        Generate an additional path that connects two already
        existing maze paths.

        This is used only for non-perfect mazes to create
        multiple possible routes.
        """
        cells: list[Cell] = []
        directions: list[Wall] = []

        start = choice(
            [cell for row in self._grid for cell in row
                if cell.is_main_path_cell or cell.is_other_path_cell]
        )
        current_cell = start

        while True:
            current_cell.visited = True
            neighbors = self._get_neighbors(
                current_cell, building_path_to_exit=False
            )
            if neighbors:
                cells.append(current_cell)
                direction, neighbor_cell = choice(list(neighbors.items()))

                # Avoid immediately reconnecting to the starting cell,
                # which would create a trivial loop.
                while neighbor_cell == start:
                    if len(neighbors.items()) == 1:
                        break
                    direction, neighbor_cell = choice(list(neighbors.items()))
                directions.append(direction)

                if (neighbor_cell.is_main_path_cell or
                        neighbor_cell.is_other_path_cell):
                    neighbor_cell.visited = True
                    cells.append(neighbor_cell)
                    self._open_corridor(cells, directions, is_other_path=True)
                    self._reset_unused_visited_cells()
                    return
                current_cell = neighbor_cell
            elif cells:
                current_cell = cells.pop()
                directions.pop()
            else:
                break
        self._generate_other_path()

    def _generate_multi_paths(self) -> None:
        """
        Generate the main solution path and several additional
        paths to create an imperfect maze.
        """
        self._generate_main_path()

        other_paths_nb = max(self.width, self.height) // 2
        for _ in range(other_paths_nb):
            self._generate_other_path()

    def _generate_branches(self) -> None:
        """
        Connect all remaining unvisited cells to the maze.

        Each generated branch eventually joins an existing
        corridor, ensuring the maze becomes fully connected.
        """
        while self._non_visited_cells:
            current_cell = choice(self._non_visited_cells)

            cells = []
            directions = []
            while True:
                current_cell.visited = True
                neighbors = self._get_neighbors(
                    current_cell, building_path_to_exit=False
                )
                if neighbors:
                    cells.append(current_cell)
                    # Choose a random neighbor
                    direction, neighbor_cell = choice(list(neighbors.items()))
                    directions.append(direction)

                    if (neighbor_cell.is_main_path_cell or
                            neighbor_cell.is_other_path_cell or
                            neighbor_cell.is_branch_cell):
                        neighbor_cell.visited = True
                        cells.append(neighbor_cell)
                        self._open_corridor(cells, directions)
                        self._reset_unused_visited_cells()
                        break
                    current_cell = neighbor_cell
                elif cells:
                    current_cell = cells.pop()
                    directions.pop()
                else:
                    break

    def generate(self) -> None:
        """
        Build the complete maze structure.

        Creates the grid, generates the required paths,
        and attaches all remaining branches.
        """
        self._grid = [
            [Cell(x, y) for y in range(self.width)]
            for x in range(self.height)
        ]
        if self.perfect:
            self._generate_main_path()
        else:
            self._generate_multi_paths()
        self._generate_branches()

    def generate_hexa_file(self) -> None:
        """
        Export the generated maze to a hexadecimal file.

        The file contains:
            - the maze grid
            - entry coordinates
            - exit coordinates
            - solution path
        """
        with open(self.output_file, 'w') as f:
            for row in self._grid:
                line = ''.join(cell.to_hex() for cell in row)
                f.write(line + '\n')

            f.write(f"\n{self.entry[0]},{self.entry[1]}\n")
            f.write(f"{self.exit[0]},{self.exit[1]}\n")
            f.write(reduce(lambda a, b: a + b, self.get_solution()))

    def get_solution(self) -> list[str]:
        """Return shortest path as list of direction letters
        (e.g. ['N', 'E', 'S'])."""
        start = self._grid[self.entry[0]][self.entry[1]]
        end = self._grid[self.exit[0]][self.exit[1]]

        queue: Deque[tuple[Cell, list[str]]] = deque([(start, [])])
        visited = {(start.x, start.y)}

        moves = {
            Wall.EAST:  (0, +1),
            Wall.WEST:  (0, -1),
            Wall.NORTH: (-1, 0),
            Wall.SOUTH: (+1, 0),
        }
        path: list[str]
        while queue:
            cell, path = queue.popleft()
            if cell is end:
                return path
            for wall, (dx, dy) in moves.items():
                if cell.has_wall(wall):
                    continue
                nx, ny = cell.x + dx, cell.y + dy
                if (nx, ny) in visited:
                    continue
                visited.add((nx, ny))
                queue.append((self._grid[nx][ny], path + [wall.letter()]))

        return []  # No path found

    def get_grid(self) -> list[list[Cell]]:
        """
        Return the generated maze grid.
        """
        return self._grid
