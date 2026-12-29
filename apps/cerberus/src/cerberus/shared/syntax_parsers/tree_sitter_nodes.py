"""Traverse Tree-sitter nodes and read their source text."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator

    from tree_sitter import Node


def walk_nodes(node: Node, *, named_only: bool = True, atomic: frozenset[str] = frozenset()) -> Iterator[Node]:
    yield node
    if node.type not in atomic:
        for child in node.named_children if named_only else node.children:
            yield from walk_nodes(child, named_only=named_only, atomic=atomic)


def get_node_text(node: Node) -> str:
    return node.text.decode() if node.text is not None else ""
