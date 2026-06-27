"""Interactive terminal front-end for the maze visualizer.

A :class:`MazeApp` owns the UI state (current maze, renderer, palette
and path visibility) and runs the menu loop. Drawing happens in place
so theme changes and the path reveal do not flicker. The program is
designed never to crash: malformed and interrupted input are handled
gracefully.
"""

import sys

from pydantic import ValidationError

from mazegen import MazeGenerator

from . import screen
from .animation import reveal_path
from .colors import Palette
from .maze import Maze
from .renderer import Renderer

MENU = (
    "=== A-Maze-ing ===\n"
    "1. Re-generate a new maze\n"
    "2. Show/Hide path from entry to exit\n"
    "3. Rotate maze colors\n"
    "4. Quit"
)


class MazeApp:
    """Holds the visualizer state and drives the interaction loop."""

    def __init__(self, file_name: str) -> None:
        """Bind the app to a maze file (loaded when :meth:`run` starts)."""
        self.file_name = file_name
        self.palette = Palette()
        self.show_path = False
        self.message = ""
        self.maze: Maze | None = None
        self.renderer: Renderer | None = None

    def _load(self) -> bool:
        """Load (or reload) the maze, recording any error message."""
        try:
            self.maze = Maze.from_file(self.file_name)
            self.renderer = Renderer(self.maze)
            return True
        except (FileNotFoundError, ValueError) as error:
            self.message = f"Could not load maze: {error}"
            return False

    def _regenerate(self) -> None:
        """Generate a brand-new random maze with
        the same layout and load it."""
        assert self.maze is not None
        entry = (self.maze.entry[1], self.maze.entry[0])
        exit_ = (self.maze.exit_[1], self.maze.exit_[0])
        try:
            generator = MazeGenerator(
                width=self.maze.width,
                height=self.maze.height,
                entry=entry,
                exit=exit_,
                perfect=True,
                output_file=self.file_name,
            )
            generator.generate()
            generator.generate_hexa_file()
        except (ValidationError, RuntimeError, OSError) as error:
            self.message = f"Could not regenerate maze: {error}"
            return
        self.show_path = False
        self._load()

    def _draw(self) -> None:
        """Redraw the maze, menu and status line in place (no flicker)."""
        assert self.renderer is not None
        screen.hide_cursor()
        screen.clear_screen()
        screen.home()
        rendered = self.renderer.render(
            self.palette.current, self.show_path
        )
        screen.write(rendered)
        screen.write("\n" + MENU + "\n")
        if self.message:
            screen.write(self.message + "\n")
        screen.clear_to_end()
        screen.show_cursor()
        screen.flush()

    def _handle(self, choice: str) -> None:
        """Apply a single menu choice (excluding quit)."""
        assert self.renderer is not None
        if choice == "1":
            screen.clear_screen()
            self._regenerate()
        elif choice == "2":
            screen.clear_screen()
            self.show_path = not self.show_path
            if self.show_path:
                reveal_path(self.renderer, self.palette.current)
        elif choice == "3":
            screen.clear_screen()
            self.palette.rotate()
        else:
            screen.clear_screen()
            self.message = "Invalid choice, please enter a number 1 to 4."

    def run(self) -> None:
        """Load the maze and run the interaction loop until quit."""
        if not self._load():
            print(self.message)
            return
        screen.clear_screen()
        try:
            while True:
                self._draw()
                self.message = ""
                try:
                    choice = input("Choice? (1-4): ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    return
                if choice == "4":
                    return
                self._handle(choice)
        finally:
            screen.show_cursor()
            screen.flush()


def run_visualizer(file_name: str) -> None:
    """Run the interactive visualizer on the given maze file."""
    MazeApp(file_name).run()


def main() -> None:
    """Entry point for running the visualizer as a standalone script."""
    if len(sys.argv) != 2:
        print("Usage: python3 -m visualizer <maze_file>")
        return
    run_visualizer(sys.argv[1])


if __name__ == "__main__":
    main()
