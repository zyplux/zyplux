"""Generate the repository statistics report."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated

import typer
from airlock.errors import RELEASE_ERRORS
from airlock.proc import CommandError, find_root

from cerberus.commands.presentation.console import console, err
from cerberus.commands.stats.metrics_report import REPORT_NAME, build_report, list_report_paths, save_report
from cerberus.shared.cerberus_config.config import load_source_oracle
from cerberus.shared.repository.git_commands import (
    GitHistoryUnavailableError,
    checkout_staged_files,
    list_tracked_paths,
)


def find_work_tree(directory: Path) -> Path:
    try:
        return find_root(directory)
    except CommandError as exc:
        message = f"{directory} is not inside a git repository"
        raise ValueError(message) from exc


def generate_report(directory: Path, *, title: str | None, out: Path | None) -> Path:
    directory = directory.resolve()
    report_path = directory / REPORT_NAME if out is None else out.parent.resolve() / out.name
    root = find_work_tree(directory)
    scope = directory.relative_to(root)
    heading = title or (str(scope) if scope.parts else root.name)
    tracked = [
        path
        for path in list_report_paths(list_tracked_paths(root))
        if path.is_relative_to(scope) and root / path != report_path
    ]
    with TemporaryDirectory() as folder:
        snapshot = Path(folder)
        checkout_staged_files(root, snapshot)
        report = build_report(snapshot, tracked, heading, load_source_oracle(snapshot))
    save_report(report_path, report)
    return report_path


def stats(
    directory: Annotated[Path, typer.Argument(help="Directory to measure.")] = Path(),
    out: Annotated[Path | None, typer.Option("--out", "-o", help="Report destination.")] = None,
    title: Annotated[str | None, typer.Option(help="Measured scope name in the report heading.")] = None,
) -> None:
    """Write line and token counts for the Git index, including unchanged files."""
    try:
        report = generate_report(directory, title=title, out=out)
    except (*RELEASE_ERRORS, GitHistoryUnavailableError) as exc:
        err.print(str(exc), markup=False, soft_wrap=True)
        raise typer.Exit(1) from exc
    console.print(f"wrote {report}", markup=False, soft_wrap=True)
