"""Extract commands and arguments from shell scripts used by checks."""

from __future__ import annotations

import json
import shlex
from functools import cache
from typing import TYPE_CHECKING

import tree_sitter_bash
from tree_sitter import Language, Parser

from cerberus.shared.syntax_parsers.tree_sitter_nodes import get_node_text, walk_nodes

if TYPE_CHECKING:
    from collections.abc import Iterator

    from tree_sitter import Node


_SCRIPT_TOOLS = {
    "format": ("prettier", "--write"),
    "lint": ("eslint", "."),
    "lint:fix": ("eslint", ".", "--fix"),
    "typecheck": ("tsc",),
}
_PNPM_BINARIES = {command[0] for command in _SCRIPT_TOOLS.values()}
_ESLINT_FIX_FLAGS = {"--fix", "--fix-dry-run"}
_ENABLED_ESLINT_FIX_FLAGS = {f"{flag}=true": flag for flag in _ESLINT_FIX_FLAGS}


def strip_comment_lines(script: str) -> str:
    return "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))


@cache
def get_shell_parser() -> Parser:
    return Parser(Language(tree_sitter_bash.language()))


def list_command_args(command: Node) -> tuple[str, ...]:
    words = [*command.children_by_field_name("name"), *command.children_by_field_name("argument")]
    try:
        return tuple(shlex.split(get_node_text(word))[0] for word in words)
    except ValueError, IndexError:
        return ()


def parse_single_command(script: str) -> tuple[str, ...]:
    root = get_shell_parser().parse(script.encode()).root_node
    statements = [child for child in root.named_children if child.type != "comment"]
    if root.has_error or len(statements) != 1 or statements[0].type != "command":
        return ()
    if any(child.type == "&" for child in root.children):
        return ()
    parts = statements[0].named_children
    if not parts or parts[0].type != "command_name":
        return ()
    words = [*parts[0].named_children, *parts[1:]]
    if any(word.type != "word" or word.named_children for word in words):
        return ()
    return list_command_args(statements[0])


def matches_tool_command(command: tuple[str, ...], required: tuple[str, ...]) -> bool:
    if set(command) & {"--help", "-h", "--version", "-V"}:
        return False
    if "pyrefly" in required and any(arg.partition("=")[0] == "--min-severity" for arg in command):
        return False
    match required, command:
        case ("pnpm", "run", script, *options), ("pnpm", "exec", *invocation) if script in _SCRIPT_TOOLS:
            command = tuple(_ENABLED_ESLINT_FIX_FLAGS.get(arg, arg) for arg in invocation)
            if (script == "lint" and _ESLINT_FIX_FLAGS.intersection(command)) or (
                script == "typecheck" and not {"-b", "--build"}.intersection(command)
            ):
                return False
            required = (*_SCRIPT_TOOLS[script], *options)
    if required[:2] in {("uv", "run"), ("pnpm", "run")} and command[:3] != required[:3]:
        return False
    if required[:3] == ("pnpm", "run", "knip") and ("--config" in command) != ("--config" in required):
        return False
    positional = tuple(arg for arg in command if not arg.startswith("-"))
    expected = tuple(arg for arg in required if not arg.startswith("-"))
    return positional[: len(expected)] == expected and all(arg in command for arg in required if arg.startswith("-"))


def is_full_cerberus_command(command: tuple[str, ...]) -> bool:
    flags = {arg.partition("=")[0] for arg in command}
    if flags & {"--smoke", "--check", "--help", "-h", "--version", "-V"}:
        return False
    positional = tuple(arg for arg in command if not arg.startswith("-"))
    return (
        positional[:1] == ("cerberus",)
        or positional[:2] == ("uvx", "zyplux-cerberus")
        or positional[:3] == ("uv", "run", "cerberus")
    )


def _list_commands(node: Node, manifests: frozenset[str]) -> Iterator[tuple[str, ...]]:
    match node.type:
        case "command":
            yield list_command_args(node)
        case "program" | "redirected_statement":
            for index, child in enumerate(node.children):
                if index + 1 < len(node.children) and node.children[index + 1].type == "&":
                    continue
                yield from _list_commands(child, manifests)
        case "if_statement":
            yield from _list_manifest_commands(node, manifests)
        case "list":
            yield from _list_empty_pytest_commands(node)


def _list_manifest_commands(node: Node, manifests: frozenset[str]) -> Iterator[tuple[str, ...]]:
    condition = node.child_by_field_name("condition")
    if condition is None:
        return
    match list_command_args(condition):
        case ("test", "-f", manifest) if manifest in manifests:
            if any(child.type in {"else_clause", "elif_clause"} for child in node.named_children):
                return
            for child in node.named_children:
                if child != condition:
                    yield from _list_commands(child, manifests)


def _list_empty_pytest_commands(node: Node) -> Iterator[tuple[str, ...]]:
    match node.named_children:
        case [pytest, empty_exit] if any(child.type == "||" for child in node.children):
            args = list_command_args(pytest)
            if args[:3] == ("uv", "run", "pytest") and list_command_args(empty_exit) == ("test", "$?", "-eq", "5"):
                yield args


def list_required_commands(script: str, manifests: frozenset[str]) -> list[tuple[str, ...]]:
    source = "\n".join(line.removeprefix("@") for line in script.splitlines())
    root = get_shell_parser().parse(source.encode()).root_node
    if root.has_error:
        return []
    return [args for args in _list_commands(root, manifests) if args]


def read_pnpm_scripts(manifest: str) -> dict[str, str]:
    try:
        package = json.loads(manifest)
    except ValueError:
        return {}
    scripts = package.get("scripts") if isinstance(package, dict) else None
    if not isinstance(scripts, dict):
        return {}
    return {name: script for name, script in scripts.items() if isinstance(script, str)}


def _list_and_commands(node: Node) -> list[tuple[str, ...]]:
    children = [child for child in node.children if child.type != "comment"]
    match node.type, children:
        case "program", [statement]:
            return _list_and_commands(statement)
        case "command", _:
            args = list_command_args(node)
            return [args] if args and args[0] not in {"exit", "return", "exec", "set", "trap"} else []
        case "list", [left, operator, right] if operator.type == "&&":
            before = _list_and_commands(left)
            after = _list_and_commands(right)
            return before + after if before and after else []
        case _:
            return []


def expand_pnpm_command(
    command: tuple[str, ...], scripts: dict[str, str], ancestors: frozenset[str] = frozenset()
) -> Iterator[tuple[str, ...]]:
    match command:
        case ("pnpm", "run", name, *args) if name in scripts:
            if name not in _SCRIPT_TOOLS:
                yield command
            if name in ancestors:
                return
            source = f"{scripts[name]} {shlex.join(args)}"
            root = get_shell_parser().parse(source.encode()).root_node
            if root.has_error:
                return
            for child in _list_and_commands(root):
                invocation = ("pnpm", "exec", *child) if child[0] in _PNPM_BINARIES else child
                yield from expand_pnpm_command(invocation, scripts, ancestors | {name})
        case _:
            yield command


def list_shell_commands(script: str) -> list[tuple[str, ...]]:
    source = "\n".join(line.lstrip("@-") for line in script.splitlines())
    root = get_shell_parser().parse(source.encode()).root_node
    return [args for node in walk_nodes(root) if node.type == "command" and (args := list_command_args(node))]
