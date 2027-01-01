"""Explain one node in a dependency graph."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from cerberus.commands.graph.explain import explain_text
from cerberus.commands.graph.graph_input import GraphPathOption, load_graph_input
from cerberus.commands.presentation.console import console


def graph_explain(
    node: Annotated[str, typer.Argument(help="Node id, source path, or label to explain.")],
    graph_path: GraphPathOption = Path("graph.json"),
) -> None:
    """Explain a single node from a graph built by `cerberus graph`."""
    console.print(explain_text(load_graph_input(graph_path), node), markup=False, soft_wrap=True)
