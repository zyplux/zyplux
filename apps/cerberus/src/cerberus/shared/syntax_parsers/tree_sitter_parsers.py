"""Load Tree-sitter grammars once per language, on first use."""

from ctypes import PYFUNCTYPE, c_char_p, c_void_p, py_object, pythonapi
from functools import cache
from importlib import import_module

from tree_sitter import Language, Parser


@cache
def get_language(name: str) -> Language:
    module = "typescript" if name == "tsx" else name
    factory = f"language_{name}" if module == "typescript" else "language"
    grammar: object = getattr(import_module(f"tree_sitter_{module}"), factory)()
    if isinstance(grammar, int):
        # tree-sitter-dockerfile still exposes the pre-0.25 pointer ABI; Language now expects the
        # PyCapsule emitted by current grammar bindings.
        capsule_new = PYFUNCTYPE(py_object, c_void_p, c_char_p, c_void_p)(("PyCapsule_New", pythonapi))
        grammar = capsule_new(c_void_p(grammar), b"tree_sitter.Language", None)
    return Language(grammar)


@cache
def get_parser(name: str) -> Parser:
    return Parser(get_language(name))
