"""
Configuration file parser and maze generation entry point.

This module reads a maze configuration file, validates its syntax,
creates a MazeGenerator instance, and generates the corresponding
maze output file.
"""

import sys
from mazegen import MazeGenerator


class BadConfigurationSyntax(Exception):
    """
    Raised when a configuration file line does not follow the
    expected syntax or contains invalid data.
    """
    default_message = "expected 'KEY=VALUE' format"

    def __init__(self, message: str = default_message):
        super().__init__("Invalid configuration line: " + message)


def get_config_file_name() -> str:
    """Get the configuration file name from command-line arguments."""
    if len(sys.argv) != 2:
        raise ValueError("Usage: python3 a_maze_ing.py <configuration_file>")
    return sys.argv[1]


def read_configuration(file_name: str) -> dict[str, str | tuple[str, str]]:
    """
    Read and validate a maze configuration file.

    Blank lines and comments beginning with '#' are ignored.

    Returns
    -------
    dict
        Configuration values formatted for MazeGenerator validation.

    Raises
    ------
    BadConfigurationSyntax
        If a configuration line is malformed or contains an invalid key.
    """
    valid_keys = {
        'WIDTH',
        'HEIGHT',
        'ENTRY',
        'EXIT',
        'OUTPUT_FILE',
        'PERFECT'
    }

    maze_characteristics: dict[str, str | tuple[str, str]] = {}

    with open(file_name, 'r') as config_file:
        for raw_line in config_file:
            line = raw_line.strip()

            # Ignore empty lines and comments.
            if not line or line.startswith('#'):
                continue
            if line.count('=') != 1:
                raise BadConfigurationSyntax()
            key, value = [part.strip() for part in line.split('=')]
            if not key or not value:
                raise BadConfigurationSyntax()
            if key not in valid_keys:
                raise BadConfigurationSyntax(f"invalid key '{key}'")
            if key in {"ENTRY", "EXIT"}:
                if value.count(',') != 1:
                    raise BadConfigurationSyntax(
                        f"expected 2 coordinates for key '{key}'"
                    )
                coordinates = [coord.strip() for coord in value.split(',')]
                if not coordinates[0] or not coordinates[1]:
                    raise BadConfigurationSyntax(
                        f"expected 2 coordinates for key '{key}'"
                    )
                maze_characteristics[key.lower()] = (
                    coordinates[0],
                    coordinates[1]
                )
            else:
                maze_characteristics[key.lower()] = value
    return maze_characteristics


def generate_maze() -> None:
    """
    Generate a maze using the configuration file provided on the
    command line and write the result to the configured output file.
    """
    config_file_name = get_config_file_name()
    maze_characteristics = read_configuration(config_file_name)

    # Let Pydantic validate and convert configuration values.
    maze = MazeGenerator.model_validate(maze_characteristics)
    maze.generate()
    maze.generate_hexa_file()
