"""Print the installed Cerberus version."""

from cerberus import __version__
from cerberus.commands.presentation.console import console


def version() -> None:
    """Print the cerberus version."""
    console.print(__version__)
