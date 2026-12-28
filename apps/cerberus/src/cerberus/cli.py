"""Expose commands for running bites, classifying sources and exploring dependency graphs."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Annotated, Any, override

import typer
from airlock.errors import RELEASE_ERRORS
from airlock.proc import find_root
from rich.console import Console
from rich.table import Table
from typer.core import TyperGroup

from cerberus import __version__, bite_registry, config, context
from cerberus.graph import build as build_graph
from cerberus.graph import explain_text, query_text
from cerberus.graph import load as load_graph
from cerberus.graph import write as write_graph
from cerberus.model import CheckResult, Repo, Scope, Status
from cerberus.toolchain.pre_commit_checks import run_pre_commit
from cerberus.toolchain.source_languages import has_source

if TYPE_CHECKING:
    import networkx as nx

    from cerberus.context import Context


class LinterGroup(TyperGroup):
    """Keep the optional repository path from consuming a named command."""

    @override
    def parse_args(self, ctx: Any, args: list[str]) -> list[str]:
        ctx.allow_interspersed_args = not args or args[0] not in self.commands
        if not ctx.allow_interspersed_args:
            args = [".", *args]
        return super().parse_args(ctx, args)


app = typer.Typer(
    cls=LinterGroup,
    no_args_is_help=False,
    add_completion=False,
    subcommand_metavar="[COMMAND [ARGS]...]",
    help="🐺 Lint a repo checkout against org invariants.",
)

console = Console(highlight=False)
err = Console(stderr=True, highlight=False)
logger = logging.getLogger(__name__)

_GLYPH = {
    Status.PASS: "[green]🐾[/green]",
    Status.SKIP: "[dim]○[/dim]",
    Status.FAIL: "[red]💢[/red]",
    Status.ERROR: "[magenta]‼[/magenta]",
}

ConfigOpt = Annotated[
    Path | None, typer.Option("--config", help="Overlay file applied in place of the repo root cerberus.toml.")
]
CheckOpt = Annotated[list[str] | None, typer.Option("--check", help="Limit to named bite(s).")]


@dataclass(frozen=True)
class _BiteRun:
    result: CheckResult
    elapsed_seconds: float


class _UnknownCheckError(typer.BadParameter):
    def __init__(self, check_id: str) -> None:
        message = (
            f"retired bite `{check_id}`; use {bite_registry.RETIRED[check_id]}"
            if check_id in bite_registry.RETIRED
            else f"unknown bite `{check_id}` (known: {', '.join(bite_registry.BY_ID)})"
        )
        super().__init__(message)


def _select_checks(only: list[str] | None, *, smoke: bool) -> list[bite_registry.Check]:
    if smoke:
        if only:
            message = "--smoke and --check cannot be used together"
            raise typer.BadParameter(message)
        return [check for check in bite_registry.ALL if check.is_smoke]
    if not only:
        return list(bite_registry.ALL)
    selected = []
    for cid in only:
        if cid not in bite_registry.BY_ID:
            raise _UnknownCheckError(cid)
        selected.append(bite_registry.BY_ID[cid])
    return selected


def _run_check(check: bite_registry.Check, repo: Repo, ctx: Context) -> CheckResult:
    try:
        if check.languages and not any(has_source(repo, ctx, language) for language in check.languages):
            skipped = CheckResult(check.id, repo.name)
            skipped.skip(f"no {' or '.join(check.languages)} source files")
            return skipped
        return check.run(repo, ctx)
    except Exception as exc:
        logger.exception("bite %s crashed for %s", check.id, repo.name)
        crashed = CheckResult(check.id, repo.name)
        crashed.error(f"bite crashed: {exc}")
        return crashed


def _time_check(check: bite_registry.Check, repo: Repo, ctx: Context) -> _BiteRun:
    started = monotonic()
    result = _run_check(check, repo, ctx)
    return _BiteRun(result, monotonic() - started)


@app.command(name="pre-commit")
def check_staged_files() -> None:
    """Check staged files or run the repository's CI validation commands on the staged snapshot."""
    try:
        run_pre_commit(Path.cwd())
    except (OSError, RuntimeError, ValueError) as exc:
        err.print(str(exc), markup=False)
        raise typer.Exit(code=1) from exc


@app.command()
def version() -> None:
    """Print the cerberus version."""
    console.print(__version__)


@app.command(name="list")
def list_checks() -> None:
    """List every bite, its scope, and whether it runs in smoke mode."""
    table = Table(title="cerberus bites")
    table.add_column("id", no_wrap=True)
    table.add_column("scope")
    table.add_column("smoke")
    table.add_column("verifies")
    scope_label = {
        Scope.CONTENT: "content",
        Scope.GIT_HISTORY: "git-history",
    }
    for chk in bite_registry.ALL:
        table.add_row(chk.id, scope_label[chk.scope], "yes" if chk.is_smoke else "", chk.summary)
    console.print(table)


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


@app.callback(invoke_without_command=True)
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
    schema_run = _time_check(bite_registry.BY_ID["cerberus_schema"], repo, ctx)
    if schema_run.result.problems:
        _render_lint(repo, [schema_run], verbose=options.verbose)
        raise typer.Exit(code=1)
    ctx.config = config.load(config_path, repo_root=path)
    off = ctx.config.disabled_bites
    active = selected if check else [chk for chk in selected if chk.id not in off]

    runs = [schema_run, *(_time_check(chk, repo, ctx) for chk in active if chk.id != "cerberus_schema")]

    _render_lint(repo, runs, verbose=options.verbose)
    if any(run.result.status >= Status.FAIL for run in runs):
        raise typer.Exit(code=1)


@app.command()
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


@app.command(name="source-oracle", help="Print source classifications for repository checks and reports as JSON.")
def classify_sources(
    path: Annotated[Path, typer.Argument(help="Path inside the repository.")] = Path(),
) -> None:
    try:
        root = find_root(path)
        ctx = context.local_context(config.load(repo_root=root), root)
        repo = ctx.repos()[0]
        classifications = {path: asdict(ctx.config.source_oracle.classify(path)) for path in ctx.paths(repo)}
        typer.echo(json.dumps(classifications, separators=(",", ":")))
    except RELEASE_ERRORS as exc:
        err.print(str(exc), markup=False)
        raise typer.Exit(code=1) from exc


GraphOpt = Annotated[Path, typer.Option("--graph", help="Path to a graph.json built by `cerberus graph`.")]


class _GraphNotFoundError(typer.BadParameter):
    def __init__(self, graph_path: Path) -> None:
        super().__init__(f"graph file not found: {graph_path} (run `cerberus graph` first)")


def _load_graph_or_exit(graph_path: Path) -> nx.DiGraph[str]:
    if not graph_path.is_file():
        raise _GraphNotFoundError(graph_path)
    return load_graph(graph_path)


@app.command(name="graph-explain")
def graph_explain(
    node: Annotated[str, typer.Argument(help="Node id, source path, or label to explain.")],
    graph_path: GraphOpt = Path("graph.json"),
) -> None:
    """Explain a single node from a graph built by `cerberus graph`."""
    console.print(explain_text(_load_graph_or_exit(graph_path), node), markup=False, soft_wrap=True)


@app.command(name="graph-query")
def graph_query(
    question: Annotated[str, typer.Argument(help="Free-text question to seed the traversal.")],
    graph_path: GraphOpt = Path("graph.json"),
    depth: Annotated[int, typer.Option("--depth", help="Traversal depth.")] = 2,
    budget: Annotated[int, typer.Option("--budget", help="Approximate character budget for the output.")] = 2000,
    *,
    dfs: Annotated[bool, typer.Option("--dfs", help="Traverse depth-first instead of breadth-first.")] = False,
) -> None:
    """Traverse a graph built by `cerberus graph`, seeded by a free-text question."""
    graph = _load_graph_or_exit(graph_path)
    console.print(query_text(graph, question, depth=depth, dfs=dfs, budget=budget), markup=False, soft_wrap=True)


def _render_lint(repo: Repo, runs: list[_BiteRun], *, verbose: bool) -> None:
    console.print(f"🐺 cerberus v{__version__}")
    console.print(f"[bold]{repo.name}[/bold]")
    problem_count = 0
    for run in runs:
        result = run.result
        problems = result.problems
        problem_count += len(problems)
        detail = f" {result.detail}" if result.detail else ""
        timing = f" [dim]{run.elapsed_seconds * 1_000:.0f}ms[/dim]"
        if not problems:
            if result.status is Status.SKIP:
                reason = "; ".join(f.message for f in result.findings if f.status is Status.SKIP)
                console.print(f"  {_GLYPH[Status.SKIP]} {result.check}: {reason}{detail}{timing}")
            else:
                console.print(f"  {_GLYPH[Status.PASS]} {result.check}{detail}{timing}")
        else:
            for index, finding in enumerate(problems):
                headline, _, rest = finding.message.partition("\n")
                console.print(
                    f"error: {_GLYPH[finding.status]} {result.check}: {headline}{detail}{timing if index == 0 else ''}"
                )
                if rest:
                    console.print(rest)
        if verbose:
            for line in result.verbose_lines:
                console.print(line, markup=False)

    if not problem_count:
        console.print("  [green]🐾 all bites pass[/green]")
    else:
        console.print(f"\n[bold]error: 💢 {problem_count} problems[/bold]")
