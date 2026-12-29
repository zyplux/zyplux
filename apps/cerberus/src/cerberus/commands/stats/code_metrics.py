"""Measure source files and group the counts by language and source classification."""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from importlib import import_module
from typing import TYPE_CHECKING

from cerberus.commands.stats.report_columns import PARSED_KEYS, SUMMED_KEYS
from cerberus.shared.source_classification.source_oracle import SourceKind
from cerberus.shared.syntax_parsers.tree_sitter_nodes import walk_nodes
from cerberus.shared.syntax_parsers.tree_sitter_parsers import get_parser

if TYPE_CHECKING:
    from pathlib import Path

    from tiktoken import Encoding
    from tree_sitter import Node

    from cerberus.shared.source_classification.source_oracle import SourceOracle

BPE_ENCODING = "o200k_base"

# Keyed by suffix, or by file name for suffixless files like `Dockerfile`.
GRAMMARS = {
    ".cts": (".ts", "typescript"),
    ".mts": (".ts", "typescript"),
    ".ts": (".ts", "typescript"),
    ".tsx": (".tsx", "tsx"),
    ".py": ("Python", "python"),
    ".css": ("CSS", "css"),
    ".html": ("HTML", "html"),
    ".json": ("JSON", "json"),
    ".jsonc": ("JSON", "json"),
    ".yaml": ("YAML", "yaml"),
    ".yml": ("YAML", "yaml"),
    ".toml": ("TOML", "toml"),
    ".nix": ("Nix", "nix"),
    ".sh": ("Shell", "bash"),
    ".bash": ("Shell", "bash"),
    ".sql": ("SQL", "sql"),
    "Dockerfile": ("Dockerfile", "dockerfile"),
    ".Dockerfile": ("Dockerfile", "dockerfile"),
}

# Prose throughout — even fenced code counts as prose, so no grammar is needed: only blank lines
# and whitespace tokens split out, and these rows skip the lexical and CST table.
PROSE_LANGUAGES: dict[str, str] = {".md": "Markdown"}

# Containers none of whose leaves own their content bytes — the walk stops at them, so the whole
# span counts as one leaf instead of falling into no bucket. Scoped per language because a type name
# recurs with different shapes: `string` is such a container in TOML but holds interpolation
# children in Python and TypeScript that must keep counting as code.
ATOMIC_TYPES: dict[str, frozenset[str]] = {
    "TOML": frozenset({"quoted_key", "string"}),
    "Dockerfile": frozenset({"image_tag", "json_string", "mount_param_param", "param"}),
}

# Content written for humans inside code: comments. Markdown never gets here — `measure_prose`
# counts whole files as prose.
PROSE_TYPES = frozenset({"block_comment", "comment", "line_comment"})
STRING_TYPES = frozenset({
    "attribute_value",
    "block_scalar",
    "raw_text",
    "string_value",
    "text",
    "double_quote_scalar",
    "escape_sequence",
    "heredoc_content",
    "path",
    "path_fragment",
    "raw_string",
    "regex_pattern",
    "shell_fragment",
    "string",
    "string_content",
    "string_end",
    "single_quote_scalar",
    "string_fragment",
    "string_scalar",
    "string_start",
    "template_string",
    "json_string",
    "unquoted_string",
})
IDENTIFIER_TYPES = frozenset({
    "attribute_name",
    "bare_key",
    "class_name",
    "feature_name",
    "function_name",
    "id_name",
    "identifier",
    "image_alias",
    "image_name",
    "property_name",
    "quoted_key",
    "tag_name",
    "property_identifier",
    "shorthand_property_identifier",
    "shorthand_property_identifier_pattern",
    "statement_identifier",
    "type_identifier",
    "variable",
    "variable_name",
    "word",
})

# Named leaves that are still punctuation, markers or keywords — without this they would fall
# through to the literal bucket. SQL spells every keyword as its own `keyword_*` type, matched by
# prefix in `classify_leaf`.
SYNTAX_TYPES = frozenset({
    "dollar_escape",
    "ellipses",
    "image_tag",
    "line_continuation",
    "mount_param_param",
    "op_other",
    "param",
    "test_operator",
})

BRANCH_TYPES = frozenset({
    "case_clause",
    "catch_clause",
    "conditional_expression",
    "do_statement",
    "elif_clause",
    "except_clause",
    "for_in_statement",
    "for_statement",
    "if_statement",
    "switch_case",
    "ternary_expression",
    "while_statement",
})
BRANCH_OPERATORS = frozenset({"&&", "??", "and", "or", "||"})
BLANK_BYTES = frozenset(b" \t\r\n\f\v")
BINARY_SNIFF_BYTES = 8192


def load_encoding() -> Encoding:
    return import_module("tiktoken").get_encoding(BPE_ENCODING)


def classify_leaf(node: Node) -> str:
    if node.type in PROSE_TYPES:
        return "lex_prose"
    if node.type in STRING_TYPES:
        return "lex_strings"
    if node.type in IDENTIFIER_TYPES:
        return "lex_identifiers"
    if node.type in SYNTAX_TYPES or node.type.startswith("keyword_"):
        return "lex_syntax"
    return "lex_literals" if node.is_named else "lex_syntax"


def is_branch(node: Node) -> bool:
    if node.type in BRANCH_TYPES:
        return True
    operator = node.child_by_field_name("operator")
    return operator is not None and operator.type in BRANCH_OPERATORS


def count_lines(source: bytes, nodes: list[Node]) -> Counter[str]:
    """Sort every line into blank, prose-only or code, so the three always sum to the line count.

    Classifying by the bytes a line holds rather than by the nodes covering it keeps continuation
    lines of a multi-line scalar or template as code, where a node-coverage test loses them.
    """
    in_prose = bytearray(len(source))
    for node in nodes:
        if node.type in PROSE_TYPES:
            in_prose[node.start_byte : node.end_byte] = b"\1" * (node.end_byte - node.start_byte)

    lines = source.split(b"\n")
    if lines and not lines[-1]:
        lines.pop()

    counts: Counter[str] = Counter({"lines": 0})
    offset = 0
    for line in lines:
        spelled = [step for step, byte in enumerate(line) if byte not in BLANK_BYTES]
        counts["lines"] += 1
        if not spelled:
            counts["blank"] += 1
        elif all(in_prose[offset + step] for step in spelled):
            counts["prose"] += 1
        else:
            counts["code"] += 1
        offset += len(line) + 1
    counts["spelled_lines"] = counts["lines"] - counts["blank"]
    return counts


def count_bpe(source: bytes, leaves: list[Node]) -> Counter[str]:
    """Attribute every BPE token to the leaf holding its first non-blank byte.

    A token that is blank throughout is indentation or a newline, which belongs to no leaf, so the
    buckets partition the file exactly. Skipping the blank prefix matters because BPE merges a leading
    space into the word after it — `␣const` starts one byte before the keyword it spells.
    """
    encoding = load_encoding()
    starts = [leaf.start_byte for leaf in leaves]
    counts: Counter[str] = Counter()
    offset = 0
    for token in encoding.encode(source.decode(errors="replace"), disallowed_special=()):
        piece = encoding.decode_single_token_bytes(token)
        spelled = next((offset + step for step, byte in enumerate(piece) if byte not in BLANK_BYTES), None)
        index = bisect_right(starts, spelled) - 1 if spelled is not None else -1
        covering = leaves[index] if index >= 0 and spelled is not None and spelled < leaves[index].end_byte else None
        counts[classify_leaf(covering).replace("lex_", "bpe_") if covering else "bpe_whitespace"] += 1
        counts["bpe"] += 1
        offset += len(piece)
    counts["bpe_spelled"] = counts["bpe"] - counts["bpe_whitespace"]
    return counts


def measure_parsed(source: bytes, grammar_key: str) -> Counter[str]:
    language, grammar = GRAMMARS[grammar_key]
    atomic = ATOMIC_TYPES.get(language, frozenset())
    tree = get_parser(grammar).parse(source)
    nodes = list(walk_nodes(tree.root_node, named_only=False, atomic=atomic))
    leaves = [node for node in nodes if not node.children or node.type in atomic]
    counts = Counter(dict.fromkeys(PARSED_KEYS, 0))
    counts.update({
        "files": 1,
        "lex_total": len(leaves),
        "cst_nodes": len(nodes),
        "cst_named_nodes": sum(1 for node in nodes if node.is_named),
        "branches": sum(1 for node in nodes if is_branch(node)),
    })
    counts.update(Counter(classify_leaf(leaf) for leaf in leaves))
    counts.update(count_lines(source, nodes))
    counts.update(count_bpe(source, leaves))
    counts.update({name: sum(counts[key] for key in keys) for name, keys in SUMMED_KEYS.items()})
    return counts


def measure_prose(source: bytes) -> Counter[str]:
    counts = measure_unparsed(source)
    counts.update(prose=counts["spelled_lines"], code=0, bpe_prose=counts["bpe_spelled"], bpe_code=0)
    return counts


def measure_unparsed(source: bytes) -> Counter[str]:
    encoding = load_encoding()
    text = source.decode(errors="replace")
    lines = text.splitlines()
    blank = sum(1 for line in lines if not line.strip())
    tokens = encoding.encode(text, disallowed_special=())
    whitespace = sum(
        1 for token in tokens if all(byte in BLANK_BYTES for byte in encoding.decode_single_token_bytes(token))
    )
    return Counter({
        "files": 1,
        "lines": len(lines),
        "blank": blank,
        "spelled_lines": len(lines) - blank,
        "bpe": len(tokens),
        "bpe_spelled": len(tokens) - whitespace,
    })


def is_binary(source: bytes) -> bool:
    """Treat a NUL byte in the leading block as binary, the same heuristic git uses."""
    return b"\0" in source[:BINARY_SNIFF_BYTES]


def measure_files(
    paths: list[Path], root: Path, oracle: SourceOracle
) -> tuple[dict[str, Counter[str]], dict[SourceKind, dict[str, Counter[str]]], list[Path]]:
    languages: dict[str, Counter[str]] = {}
    source_counts: dict[SourceKind, dict[str, Counter[str]]] = {
        kind: {} for kind in (SourceKind.PROD, SourceKind.INFRA, SourceKind.TEST)
    }
    binaries: list[Path] = []
    for relative in paths:
        path = root / relative
        if not path.is_file(follow_symlinks=False):
            continue
        source = path.read_bytes()
        grammar_key = path.suffix or path.name
        if is_binary(source):
            binaries.append(relative)
            continue
        if grammar_key in GRAMMARS:
            language, counts = GRAMMARS[grammar_key][0], measure_parsed(source, grammar_key)
        elif grammar_key in PROSE_LANGUAGES:
            language, counts = PROSE_LANGUAGES[grammar_key], measure_prose(source)
        else:
            language, counts = grammar_key, measure_unparsed(source)
        languages.setdefault(language, Counter()).update(counts)
        classification = oracle.classify(relative.as_posix())
        if classification.kind in source_counts:
            kind = SourceKind.TEST if classification.is_test else classification.kind
            source_counts[kind].setdefault(language, Counter()).update(counts)
    return languages, source_counts, binaries
