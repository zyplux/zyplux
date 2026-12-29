"""Load the dependency graph used by the exploration commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import networkx as nx
import typer

GraphPathOption = Annotated[Path, typer.Option("--graph", help="Path to a graph.json built by `cerberus graph`.")]


class _GraphNotFoundError(typer.BadParameter):
    def __init__(self, graph_path: Path) -> None:
        super().__init__(f"graph file not found: {graph_path} (run `cerberus graph` first)")


def load_graph_input(graph_path: Path) -> nx.DiGraph[str]:
    if not graph_path.is_file():
        raise _GraphNotFoundError(graph_path)
    # Keep edge direction for graph-explain. Only graph-query traverses in both directions.
    data = json.loads(graph_path.read_text(encoding="utf-8"))
    graph: nx.DiGraph[str] = nx.DiGraph()
    for node in data["nodes"]:
        graph.add_node(node["id"], **node)
    for edge in data["edges"]:
        graph.add_edge(edge["source"], edge["target"], relation=edge["relation"], confidence=edge["confidence"])
    return graph
