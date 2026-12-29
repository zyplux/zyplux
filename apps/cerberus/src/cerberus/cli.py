"""Register the Cerberus command line interface."""

from __future__ import annotations

from typing import Any, override

import typer
from typer.core import TyperGroup

from cerberus import __version__
from cerberus.commands.console import console
from cerberus.commands.graph.cli import graph, graph_explain, graph_query
from cerberus.commands.lint import lint
from cerberus.commands.list_checks import list_checks
from cerberus.commands.pre_commit import check_staged_files
from cerberus.commands.source_oracle import classify_sources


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

app.callback(invoke_without_command=True)(lint)
app.command(name="pre-commit")(check_staged_files)


@app.command()
def version() -> None:
    """Print the cerberus version."""
    console.print(__version__)


app.command(name="list")(list_checks)
app.command()(graph)
app.command(name="source-oracle")(classify_sources)
app.command(name="graph-explain")(graph_explain)
app.command(name="graph-query")(graph_query)
