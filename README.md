*This project has been created as part of the 42 curriculum by ahaj-you, mrida.*

---

# A-Maze-ing

A Python maze generator and visualizer built as part of the 42 curriculum.

---

## Description

A-Maze-ing is a configurable maze generator written in Python. Given a configuration file, it produces a randomly generated maze — optionally perfect (exactly one path between entry and exit) — and writes it to an output file using a hexadecimal wall encoding. The maze also embeds a visible **"42" pattern** made of fully closed cells. A visual representation is provided both via terminal ASCII rendering. The generation logic is packaged as a reusable pip-installable module (`mazegen`).

The project covers graph theory concepts (BFS/DFS), bitwise wall encoding via `IntFlag`, Pydantic-based configuration validation, and clean Python software engineering practices (type hints, flake8, mypy, docstrings).

---

## Instructions

### Requirements

- Python 3.10 or later
- `pip`, `uv`, or `pipx` for dependency management
- A virtual environment is strongly recommended

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd a-maze-ing

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
make install
```

### Running the program

```bash
make run
# or directly:
python3 a_maze_ing.py config.txt
```

### Debug mode

```bash
make debug
```

### Linting

```bash
make lint
# optional strict mode:
make lint-strict
```

### Cleanup

```bash
make clean
```

---

## Configuration File Format

The configuration file uses one `KEY=VALUE` pair per line. Lines starting with `#` are treated as comments and ignored. Blank lines are also ignored.

The following keys are **mandatory**:

| Key | Description | Example |
|---|---|---|
| `WIDTH` | Maze width in cells (≥ 2) | `WIDTH=20` |
| `HEIGHT` | Maze height in cells (≥ 2) | `HEIGHT=15` |
| `ENTRY` | Entry coordinates as `x,y` | `ENTRY=0,0` |
| `EXIT` | Exit coordinates as `x,y` | `EXIT=14,19` |
| `OUTPUT_FILE` | Output filename | `OUTPUT_FILE=maze.txt` |
| `PERFECT` | Whether the maze is perfect (`True`/`False`) | `PERFECT=True` |

The following keys are **optional**:

| Key | Description | Example |
|---|---|---|
| `SEED` | Integer seed for reproducibility | `SEED=42` |

> **Note on coordinates:** `x` is the **row** index and `y` is the **column** index, consistent with `grid[x][y]` indexing used internally.

**Example `config.txt`:**

```
# A-Maze-ing default configuration
WIDTH=20
HEIGHT=15
ENTRY=0,0
EXIT=14,19
OUTPUT_FILE=maze.txt
PERFECT=True
SEED=42
```

Pydantic validates all values on instantiation. Any malformed line (missing `=`, unknown key, bad coordinate format) raises a `BadConfigurationSyntax` exception with a descriptive message and exits cleanly.

---

## Output File Format

Each cell is encoded as a single hexadecimal digit representing its closed walls via bitmask, matching the `Wall` `IntFlag` enum:

| Bit | `Wall` flag | Direction |
|---|---|---|
| 0 (LSB) | `Wall.NORTH = 0b0001` | North |
| 1 | `Wall.EAST  = 0b0010` | East  |
| 2 | `Wall.SOUTH = 0b0100` | South |
| 3 | `Wall.WEST  = 0b1000` | West  |

A `1` bit means the wall is **closed**; `0` means **open**. A fully walled cell has value `F` (= `Wall.ALL = 0b1111`); a fully open cell has value `0` (= `Wall.NONE`).

Cells are written row by row, one row per line. After an empty line, three additional lines follow:

1. Entry coordinates (`x,y`)
2. Exit coordinates (`x,y`)
3. Shortest path from entry to exit as a string of `N`, `E`, `S`, `W` letters

---

## Maze Generation Algorithm

We used **Iterative DFS with Backtracking** as the primary generation algorithm.

### How it works

The maze is built in three phases:

1. **Main path** (`_generate_main_path`): DFS from entry to exit, backtracking on dead ends, until a valid path connects the two. All cells on this path are marked as `is_main_path_cell`.

2. **Additional paths** (`_generate_multi_paths`, imperfect mode only): Extra paths are grown from existing path cells and reconnected to the maze, creating multiple valid routes. The number of extra paths scales with `max(width, height) // 2`.

3. **Branches** (`_generate_branches`): All remaining unvisited cells are connected to the existing maze structure through random DFS branches, guaranteeing full connectivity.

The **"42" pattern** is embedded passively: cells belonging to the pattern are excluded from all DFS neighbor lookups, so they are never visited and retain `Wall.ALL` (fully closed). The pattern is centered in the maze and requires a minimum size of 13×11 to be rendered.

The **shortest path** is computed after generation using **BFS** (`get_solution`), which guarantees the optimal route.

### Why DFS?

- It naturally produces **perfect mazes** (a spanning tree of the cell graph) in a single pass, directly satisfying `PERFECT=True`.
- Backtracking using stack approach prevents having cycles in the main path.

---

## Reusable Module (`mazegen`)

The maze generation logic is packaged as a standalone pip-installable Python package located at the root of the repository.

### Installation

```bash
pip install mazegen-1.0.0-py3-none-any.whl
# or from the source archive:
pip install mazegen-1.0.0.tar.gz
```

### Basic Usage

```python
from mazegen import MazeGenerator

# All parameters are validated by Pydantic on instantiation
gen = MazeGenerator(
    width=20,
    height=15,
    entry=(0, 0),
    exit=(14, 19),
    perfect=True,
    output_file="maze.txt",
    seed=42,
)

# Generate the maze structure
gen.generate()

# Export to hexadecimal file (grid + entry + exit + solution path)
gen.generate_hexa_file()

# Access the grid directly (list[list[Cell]])
grid = gen.get_grid()

# Get the shortest path as a list of direction letters
path = gen.get_solution()
print(path)  # e.g. ['S', 'E', 'E', 'N', ...]
```

### Constructor Parameters

| Parameter | Type | Required | Description |
|---|---|---|---|
| `width` | `int` (≥ 2) | yes | Number of columns |
| `height` | `int` (≥ 2) | yes | Number of rows |
| `entry` | `tuple[int, int]` | yes | Entry cell as `(row, col)` |
| `exit` | `tuple[int, int]` | yes | Exit cell as `(row, col)` |
| `perfect` | `bool` | yes | `True` for a single-path maze |
| `output_file` | `str` | yes | Path of the output hex file |
| `seed` | `int \| None` | no | Random seed (default: `None`) |

### Accessing the Structure

After calling `gen.generate()`:

- `gen.get_grid()` — returns `list[list[Cell]]`, the full maze grid indexed as `grid[row][col]`.
- `gen.get_solution()` — returns `list[str]`, the BFS shortest path as a sequence of `'N'`, `'E'`, `'S'`, `'W'` letters.

Each `Cell` object exposes:

| Attribute / Method | Description |
|---|---|
| `cell.walls` | `Wall` `IntFlag` — the current closed walls |
| `cell.x`, `cell.y` | Row and column coordinates |
| `cell.has_wall(direction)` | `True` if the given `Wall` flag is set |
| `cell.remove_wall(direction)` | Clears the given `Wall` flag (opens the wall) |
| `cell.to_hex()` | Returns the single hex character for the cell |
| `cell.is_main_path_cell` | `True` if cell is on the main entry→exit path |
| `cell.is_other_path_cell` | `True` if cell is on a secondary path (imperfect mode) |
| `cell.is_branch_cell` | `True` if cell belongs to a branch corridor |

The `Wall` `IntFlag` enum:

```python
Wall.NONE  = 0b0000  # no walls
Wall.NORTH = 0b0001
Wall.EAST  = 0b0010
Wall.SOUTH = 0b0100
Wall.WEST  = 0b1000
Wall.ALL   = 0b1111  # fully closed cell
```

> The grid format is independent of the output file format. Hexadecimal export is handled by `generate_hexa_file()`, not by the grid itself.

### Building from Source

```bash
pip install build
python3 -m build
# Produces:
#   dist/mazegen-1.0.0-py3-none-any.whl
#   dist/mazegen-1.0.0.tar.gz
```

---

## Team & Project Management

### Roles

| Member | Role |
|---|---|
| **ahaj-you** | Core logic — `Wall`/`Cell` model (`IntFlag` bitwise design), `MazeGenerator` class (DFS main path, multi-path, branch generation), BFS solver, hexadecimal file export, config parser (`a_maze_ing.py`), Pydantic validation, `mazegen` pip package |
| **mrida** | Visualization — terminal ASCII renderer, user interactions (regenerate, show/hide path, color cycling) |

**Planning**

**Step 1:** Create a matrix (list of lists) filled with `Cell` objects.

**Step 2:** Get the list of coordinates of the "42" pattern area and exclude them from generation.

**Step 3:** Generate the main path connecting entry to exit, ensuring cells from the "42" pattern are never chosen.

**Step 4:** Generate alternative paths (if `perfect=False`) by starting from a cell in the main path and opening cells until reaching another main path cell or alternative path cell.

**Step 5:** Generate branches to ensure full maze connectivity. Start from unvisited cells and open cells until reaching a main path cell, alternative path cell, or another branch.


### What Worked Well

- Deferring wall removal until the final path is confirmed eliminated both backtracking overhead and wall-coherence bugs.
- The four-phase structure (init → main path → alternative paths → branches) is easy to reason about and test independently.
- Excluding the "42" pattern upfront kept generation logic clean with no special cases.
- Pydantic validation of configuration parameters caught errors early with descriptive messages.
- The `IntFlag`-based `Wall` enum made wall operations (check, remove, export to hex) concise and readable.

### What Could Be Improved

- **Alternative generation algorithm:** Add support for Prim's algorithm as an option alongside DFS. Prim's produces mazes with shorter corridors and more uniform branching, giving a visually distinct result compared to DFS's long winding paths.

- **Smarter path solver:** BFS guarantees the shortest path but explores in all directions equally. Replacing it with A* (A-star) using Manhattan distance as a heuristic would find the solution faster on large mazes.

### Tools Used

- **Pydantic** — for `MazeGenerator` configuration validation.
- **mypy** and **flake8** — enforced throughout development.

---

## Resources

- Project Subject
- AI tools
