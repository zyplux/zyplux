from __future__ import annotations

import json
import os
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, Annotated

import typer
from rich.console import Console

from airlock.content_hash import build_archives
from airlock.contracts import ReleaseBatch
from airlock.errors import RELEASE_ERRORS
from airlock.notes import prepare_release
from airlock.releases import build_batch, load_pending, publish_batch
from airlock.targets import load_targets

if TYPE_CHECKING:
    from collections.abc import Generator

__all__ = ["app"]

app = typer.Typer(
    help="Prepare and publish reviewed workspace releases.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


@contextmanager
def report_release_errors() -> Generator[None]:
    try:
        yield
    except RELEASE_ERRORS as exc:
        prefix = "ENOENT: " if isinstance(exc, FileNotFoundError) else ""
        Console(stderr=True, markup=False, highlight=False, soft_wrap=True).print(f"error: {prefix}{exc}")
        raise typer.Exit(1) from exc


def print_version(*, is_requested: bool) -> None:
    if is_requested:
        typer.echo(version("zyplux-airlock"))
        raise typer.Exit


@app.callback()
def configure_cli(
    *,
    _show_version: Annotated[bool, typer.Option("--version", callback=print_version, is_eager=True)] = False,
) -> None:
    pass


@app.command(help="Prepare versions, changelogs, lockfiles and content fingerprints for review.")
@report_release_errors()
def prepare() -> None:
    prepare_release()


@app.command(help="Build a local npm release archive for the named target.")
@report_release_errors()
def pack(target: str, out: Annotated[Path, typer.Option(dir_okay=False)]) -> None:
    release = next((release for release in load_targets() if release.spec.name == target), None)
    if release is None or release.spec.kind != "npm":
        msg = f"{target}: expected an npm release target from airlock_targets.toml"
        raise ValueError(msg)
    with TemporaryDirectory(prefix="airlock-pack-") as directory:
        [archive] = build_archives(release, Path(directory))
        copyfile(archive, out)


@app.command(help="Select pending releases and emit isolated publication batches.")
@report_release_errors()
def plan(tag: Annotated[str | None, typer.Option()] = None) -> None:
    batches = [build_batch(target) for target in load_pending(tag)]
    matrix = json.dumps({"include": [batch.model_dump() for batch in batches]}, separators=(",", ":"))
    typer.echo(matrix)
    destination = os.getenv("GITHUB_OUTPUT")
    if destination:
        with Path(destination).open("a", encoding="utf-8") as stream:
            stream.write(f"matrix={matrix}\npending={str(bool(batches)).lower()}\n")


@app.command(help="Publish exactly one planned batch and finalize its GitHub release.")
@report_release_errors()
def publish(batch: Annotated[str, typer.Option()]) -> None:
    publish_batch(ReleaseBatch.model_validate_json(batch))


def main() -> None:
    app()
