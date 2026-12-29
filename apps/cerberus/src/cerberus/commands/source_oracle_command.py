"""Report source classifications for a repository."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from airlock.errors import RELEASE_ERRORS
from airlock.proc import find_root

from cerberus.commands.presentation.console import err
from cerberus.shared.cerberus_config import config
from cerberus.shared.repository import context


def classify_sources(
    path: Annotated[Path, typer.Argument(help="Path inside the repository.")] = Path(),
) -> None:
    """Print source classifications for repository checks and reports as JSON."""
    try:
        root = find_root(path)
        ctx = context.local_context(config.load(repo_root=root), root)
        repo = ctx.repos()[0]
        typer.echo(ctx.config.source_oracle.serialize_classifications(ctx.paths(repo)))
    except RELEASE_ERRORS as exc:
        err.print(str(exc), markup=False)
        raise typer.Exit(code=1) from exc
