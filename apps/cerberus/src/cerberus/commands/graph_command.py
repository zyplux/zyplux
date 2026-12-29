"""Build a repository dependency graph."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from cerberus.commands.graph.build import build as build_graph
from cerberus.commands.graph.report import write as write_graph
from cerberus.commands.presentation.console import console
from cerberus.shared.cerberus_config import config
from cerberus.shared.repository import context


def graph(
    path: Annotated[Path, typer.Argument(help="Repo checkout to graph (default: current directory).")] = Path(),
    out: Annotated[
        Path | None, typer.Option("--out", help="Directory to write graph.json into (default: repo root).")
    ] = None,
) -> None:
    """Build a dependency graph of a repo's own Python and TypeScript source."""
    ctx = context.local_context(config.load(), path)
    repo = ctx.repos()[0]
    result = build_graph(repo, ctx)
    out_dir = out if out is not None else path
    write_graph(result, out_dir)
    console.print(f"wrote {out_dir / 'graph.json'}")
