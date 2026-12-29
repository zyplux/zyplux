"""Build, explain and query dependency graphs."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Annotated

import typer

from cerberus.commands.console import console
from cerberus.commands.graph.build import build as build_graph
from cerberus.commands.graph.explain import explain_text
from cerberus.commands.graph.load import load as load_graph
from cerberus.commands.graph.query import query_text
from cerberus.commands.graph.report import write as write_graph
from cerberus.core import config, context

if TYPE_CHECKING:
    import networkx as nx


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


GraphOpt = Annotated[Path, typer.Option("--graph", help="Path to a graph.json built by `cerberus graph`.")]


class _GraphNotFoundError(typer.BadParameter):
    def __init__(self, graph_path: Path) -> None:
        super().__init__(f"graph file not found: {graph_path} (run `cerberus graph` first)")


def _load_graph_or_exit(graph_path: Path) -> nx.DiGraph[str]:
    if not graph_path.is_file():
        raise _GraphNotFoundError(graph_path)
    return load_graph(graph_path)


def graph_explain(
    node: Annotated[str, typer.Argument(help="Node id, source path, or label to explain.")],
    graph_path: GraphOpt = Path("graph.json"),
) -> None:
    """Explain a single node from a graph built by `cerberus graph`."""
    console.print(explain_text(_load_graph_or_exit(graph_path), node), markup=False, soft_wrap=True)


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
