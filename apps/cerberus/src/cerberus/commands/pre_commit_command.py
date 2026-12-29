"""Run the pre-commit checks."""

from pathlib import Path

import typer

from cerberus.commands.pre_commit.staged_checks import run_staged_checks
from cerberus.commands.presentation.console import err


def check_staged_files() -> None:
    """Check staged files or run the repository's CI validation commands on the staged snapshot."""
    try:
        run_staged_checks(Path.cwd())
    except (OSError, RuntimeError, ValueError) as exc:
        err.print(str(exc), markup=False)
        raise typer.Exit(code=1) from exc
