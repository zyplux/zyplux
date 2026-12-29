"""Select, run and report repository checks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer

from cerberus.bites import registry
from cerberus.commands.lint.bite_execution import time_check
from cerberus.commands.presentation.lint_report import render_lint
from cerberus.models import Status
from cerberus.shared.cerberus_config import config
from cerberus.shared.repository import context

ConfigOpt = Annotated[
    Path | None, typer.Option("--config", help="Overlay file applied in place of the repo root cerberus.toml.")
]
CheckOpt = Annotated[list[str] | None, typer.Option("--check", help="Limit to named bite(s).")]


def _select_checks(only: list[str] | None, *, smoke: bool) -> list[registry.Check]:
    if smoke:
        if only:
            message = "--smoke and --check cannot be used together"
            raise typer.BadParameter(message)
        return [check for check in registry.ALL if check.is_smoke]
    if not only:
        return list(registry.ALL)
    selected = []
    for cid in only:
        if cid not in registry.BY_ID:
            message = f"unknown bite `{cid}` (known: {', '.join(registry.list_bites())})"
            raise typer.BadParameter(message)
        selected.append(registry.BY_ID[cid])
    return selected


def _find_lint_path(command_ctx: typer.Context, path: Path) -> Path | None:
    return path if command_ctx.allow_interspersed_args else None


@dataclass
class _LintOptions:
    fix: bool = False
    verbose: bool = False


def _set_fix(command_ctx: typer.Context, *, fix: bool) -> None:
    command_ctx.ensure_object(_LintOptions).fix = fix


def _set_verbose(command_ctx: typer.Context, *, verbose: bool) -> None:
    command_ctx.ensure_object(_LintOptions).verbose = verbose


def lint(
    command_ctx: typer.Context,
    path: Annotated[
        Path | None,
        typer.Argument(callback=_find_lint_path, help="Repo checkout to lint (default: current directory)."),
    ] = Path(),
    config_path: ConfigOpt = None,
    check: CheckOpt = None,
    *,
    smoke: Annotated[
        bool, typer.Option("--smoke", help="Run bites that can run after dependency installation.")
    ] = False,
    _fix: Annotated[
        bool, typer.Option("--fix", callback=_set_fix, expose_value=False, help="Auto-fix fixable problems in place.")
    ] = False,
    _verbose: Annotated[
        bool,
        typer.Option(
            "--verbose", "-v", callback=_set_verbose, expose_value=False, help="Itemize what each bite measured."
        ),
    ] = False,
) -> None:
    """Lint a repository checkout against org invariants.

    Exits non-zero on any FAIL or ERROR, so it drops straight into CI like any
    linter. `--fix` rewrites what it can (trailing whitespace) and leaves the
    rest to report. A repo adjusts org defaults via a `cerberus.toml` at its
    root, overlaid key by key onto the bundled configuration (`--config` names
    a file to overlay in its place); `off = true` in a bite's table switches
    it off entirely, unless `--check` names it.
    """
    if path is None:
        return
    selected = _select_checks(check, smoke=smoke)
    options: _LintOptions = command_ctx.ensure_object(_LintOptions)
    ctx = context.local_context(config.load(), path, fix=options.fix, verbose=options.verbose, config_path=config_path)
    repo = ctx.repos()[0]
    schema_run = time_check(registry.BY_ID["cerberus_schema"], repo, ctx)
    if schema_run.result.problems:
        render_lint(repo, [schema_run], verbose=options.verbose)
        raise typer.Exit(code=1)
    ctx.config = config.load(config_path, repo_root=path)
    off = ctx.config.disabled_bites
    active = selected if check else [chk for chk in selected if chk.id not in off]

    runs = [schema_run, *(time_check(chk, repo, ctx) for chk in active if chk.id != "cerberus_schema")]

    render_lint(repo, runs, verbose=options.verbose)
    if any(run.result.status >= Status.FAIL for run in runs):
        raise typer.Exit(code=1)
