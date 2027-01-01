"""Extract test cases and criterion IDs from Python and Vitest sources."""

from __future__ import annotations

import ast
import re
from typing import TYPE_CHECKING

from cerberus.bites.story_tests.story_source_discovery import CASE_ID, FILE_ID
from cerberus.shared.syntax_parsers.source_parser import parse_typescript
from cerberus.shared.syntax_parsers.tree_sitter_nodes import get_node_text, walk_nodes
from cerberus.shared.syntax_parsers.typescript_syntax import string_literal

if TYPE_CHECKING:
    from collections.abc import Iterator

    from tree_sitter import Node

_PY_TEST_NAME = re.compile(rf"test_({FILE_ID}(?:_[0-9]+)+)_(.+)")
_TS_CASE_ID = re.compile(rf"^({CASE_ID})(?=\s|$)")
_TS_ID_PLACEHOLDER = re.compile(r"%[sdif#$]")
_TS_TEST_CALL = re.compile(
    r"([\w$]+(?:\.(?:test|it))?)((?:\.(?:concurrent|each|fails|for|only|runIf|sequential|skip|skipIf|todo))*)"
)
_TS_TEST_FACTORIES = (".each", ".for", ".runIf", ".skipIf")


def _list_unittest_bases(body: list[ast.stmt]) -> set[str]:
    bases = set()
    for node in body:
        if isinstance(node, ast.Import):
            bases.update(f"{alias.asname or alias.name}.TestCase" for alias in node.names if alias.name == "unittest")
        elif isinstance(node, ast.ImportFrom) and node.module == "unittest" and node.level == 0:
            bases.update(alias.asname or alias.name for alias in node.names if alias.name == "TestCase")
    return bases


def _list_pytest_cases(
    body: list[ast.stmt], unittest_bases: set[str]
) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            yield node
        elif isinstance(node, ast.ClassDef):
            is_unittest = any(ast.unparse(base) in unittest_bases for base in node.bases)
            is_pytest = node.name.startswith("Test") and not any(
                isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)) and member.name in {"__init__", "__new__"}
                for member in node.body
            )
            if is_unittest or is_pytest:
                yield from _list_pytest_cases(node.body, unittest_bases)


def list_python_tests(content: str) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    body = ast.parse(content).body
    return _list_pytest_cases(body, _list_unittest_bases(body))


def split_python_test_name(name: str) -> tuple[str, str]:
    match = _PY_TEST_NAME.fullmatch(name)
    if not match:
        return "", name.removeprefix("test_").replace("_", " ")
    return match.group(1).replace("_", "."), match.group(2).replace("_", " ")


def _find_table(call: Node, name: str) -> Node | None:
    parent = call.parent
    while parent is not None:
        for declaration in parent.named_children:
            if declaration.type != "lexical_declaration":
                continue
            for binding in declaration.named_children:
                identifier = binding.child_by_field_name("name")
                value = binding.child_by_field_name("value")
                if (
                    identifier is not None
                    and get_node_text(identifier) == name
                    and value is not None
                    and value.type == "array"
                ):
                    return value
        parent = parent.parent
    return None


def _expand_titles(call: Node, function: Node, title: str) -> list[str]:
    placeholder = _TS_ID_PLACEHOLDER.search(title.split(" ", 1)[0])
    if placeholder is None:
        return [title]
    arrays = [node for node in walk_nodes(function) if node.type == "array"]
    if not arrays:
        arrays = [
            table
            for node in walk_nodes(function)
            if node.type == "identifier" and (table := _find_table(call, get_node_text(node))) is not None
        ]
    if not arrays:
        return [""]
    specifier = placeholder.group()
    titles = []
    for index, row in enumerate(arrays[0].named_children):
        cell = row.named_children[0] if row.type == "array" and row.named_children else row
        if specifier in {"%#", "%$"}:
            label = str(index + (specifier == "%$"))
        elif cell.type == "number" and get_node_text(cell).isdecimal():
            label = get_node_text(cell)
        else:
            label = string_literal(cell)
            if specifier != "%s" and label is not None and not label.isdecimal():
                label = None
        titles.append(title.replace(specifier, label, 1) if label is not None else "")
    return titles


def _find_test_source(node: Node | None) -> str:
    if node is None:
        return ""
    if node.type in {"identifier", "member_expression"}:
        return get_node_text(node)
    function = node.child_by_field_name("function")
    if (
        function is not None
        and (method := function.child_by_field_name("property")) is not None
        and get_node_text(method) == "extend"
    ):
        return _find_test_source(function.child_by_field_name("object"))
    return ""


def _forget_test_binding(bindings: set[str], name: str) -> None:
    bindings.difference_update((name, f"{name}.test", f"{name}.it"))


def _bind_test_imports(statement: Node, bindings: set[str]) -> None:
    is_vitest = string_literal(statement.child_by_field_name("source")) == "vitest"
    for node in walk_nodes(statement):
        if node.type == "namespace_import" and node.named_children:
            namespace = get_node_text(node.named_children[0])
            _forget_test_binding(bindings, namespace)
            if is_vitest:
                bindings.update((f"{namespace}.test", f"{namespace}.it"))
        elif node.type == "import_specifier" and (name := node.child_by_field_name("name")) is not None:
            local = get_node_text(node.child_by_field_name("alias") or name)
            _forget_test_binding(bindings, local)
            if get_node_text(name) in {"test", "it"}:
                bindings.add(local)


def _list_test_bindings(scope: Node, inherited: set[str]) -> set[str]:
    bindings = inherited.copy()
    for statement in scope.named_children:
        if statement.type == "import_statement":
            _bind_test_imports(statement, bindings)
        elif statement.type in {"lexical_declaration", "variable_declaration"}:
            for declaration in statement.named_children:
                name = declaration.child_by_field_name("name")
                if name is not None and name.type == "identifier":
                    is_test = _find_test_source(declaration.child_by_field_name("value")) in bindings
                    local = get_node_text(name)
                    _forget_test_binding(bindings, local)
                    if is_test:
                        bindings.add(local)
        elif statement.type == "function_declaration" and (name := statement.child_by_field_name("name")) is not None:
            _forget_test_binding(bindings, get_node_text(name))
    return bindings


def _test_titles(call: Node, bindings: set[str]) -> list[str]:
    function = call.child_by_field_name("function")
    arguments = call.child_by_field_name("arguments")
    if function is None or arguments is None:
        return []
    is_factory_call = function.type == "call_expression"
    callee_node = function.child_by_field_name("function") if is_factory_call else function
    if callee_node is None:
        return []
    callee = _TS_TEST_CALL.fullmatch(get_node_text(callee_node))
    if not callee or callee[1] not in bindings or callee[2].endswith(_TS_TEST_FACTORIES) != is_factory_call:
        return []
    title = string_literal(arguments.named_children[0]) if arguments.named_children else None
    return _expand_titles(call, function, title) if title is not None else [""]


def _list_typescript_cases(node: Node, bindings: set[str]) -> Iterator[tuple[int, str]]:
    parameters = node.child_by_field_name("parameters") or node.child_by_field_name("parameter")
    if parameters is not None:
        names = {
            get_node_text(parameter)
            for parameter in walk_nodes(parameters)
            if parameter.type in {"identifier", "shorthand_property_identifier_pattern"}
        }
        bindings = {binding for binding in bindings if binding.partition(".")[0] not in names}
    if node.type in {"program", "statement_block"}:
        bindings = _list_test_bindings(node, bindings)
    if node.type == "call_expression" and (titles := _test_titles(node, bindings)):
        for title in titles:
            match = _TS_CASE_ID.match(title)
            yield node.start_point.row + 1, match.group(1) if match else ""
        return
    for child in node.named_children:
        yield from _list_typescript_cases(child, bindings)


def list_typescript_cases(path: str, content: str) -> Iterator[tuple[int, str]]:
    return _list_typescript_cases(parse_typescript(path, content).root_node, {"test", "it"})
