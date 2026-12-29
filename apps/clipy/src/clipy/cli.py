from __future__ import annotations

from importlib.metadata import version
from pathlib import Path
from typing import Annotated

import typer
from airlock.errors import RELEASE_ERRORS
from rich.console import Console

from clipy import code_metrics

__all__ = ["app"]

app = typer.Typer(help="Python repository and terminal helpers.", no_args_is_help=True)


@app.callback(invoke_without_command=True)
def configure_cli(
    *,
    show_version: Annotated[bool, typer.Option("--version", is_eager=True)] = False,
) -> None:
    if show_version:
        typer.echo(version("zyplux-clipy"))
        raise typer.Exit


@app.command(help="Write tracked code metrics, production scope and BPE token counts as Markdown.")
def stats(
    directory: Annotated[Path, typer.Argument(help="Directory to measure.")] = Path(),
    out: Annotated[Path | None, typer.Option("--out", "-o", help="Report destination.")] = None,
    title: Annotated[str | None, typer.Option(help="Measured scope name in the report heading.")] = None,
    *,
    staged: Annotated[bool, typer.Option(help="Measure staged file contents instead of working files.")] = False,
) -> None:
    try:
        report = code_metrics.write_report(directory, title=title, out=out, staged=staged)
    except (*RELEASE_ERRORS, code_metrics.GitError) as exc:
        Console(stderr=True, markup=False, highlight=False, soft_wrap=True).print(str(exc))
        raise typer.Exit(1) from exc
    Console(markup=False, highlight=False, soft_wrap=True).print(f"wrote {report}")


def main() -> None:
    app()
