"""Traverse a dependency graph from a question."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from cerberus.commands.graph.graph_input import GraphPathOption, load_graph_input
from cerberus.commands.graph.query import query_text
from cerberus.commands.presentation.console import console


def graph_query(
    question: Annotated[str, typer.Argument(help="Free-text question to seed the traversal.")],
    graph_path: GraphPathOption = Path("graph.json"),
    depth: Annotated[int, typer.Option("--depth", help="Traversal depth.")] = 2,
    budget: Annotated[int, typer.Option("--budget", help="Approximate character budget for the output.")] = 2000,
    *,
    dfs: Annotated[bool, typer.Option("--dfs", help="Traverse depth-first instead of breadth-first.")] = False,
) -> None:
    """Traverse a graph built by `cerberus graph`, seeded by a free-text question."""
    graph = load_graph_input(graph_path)
    console.print(query_text(graph, question, depth=depth, dfs=dfs, budget=budget), markup=False, soft_wrap=True)
