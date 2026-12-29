"""Render bite results, timing and the problem count."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus import __version__
from cerberus.commands.presentation.console import console
from cerberus.models import Status

if TYPE_CHECKING:
    from cerberus.commands.lint.bite_execution import BiteRun
    from cerberus.models import Repo

_GLYPH = {
    Status.PASS: "[green]🐾[/green]",
    Status.SKIP: "[dim]○[/dim]",
    Status.FAIL: "[red]💢[/red]",
    Status.ERROR: "[magenta]‼[/magenta]",
}


def render_lint(repo: Repo, runs: list[BiteRun], *, verbose: bool) -> None:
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
