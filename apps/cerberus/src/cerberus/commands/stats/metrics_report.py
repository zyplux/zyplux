"""Render measured source counts as Markdown tables."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from cerberus.commands.stats.code_metrics import measure_files
from cerberus.commands.stats.report_columns import (
    BPE_GROUPS,
    CENSUS_GROUPS,
    SHARE_BASES,
    TOKEN_GROUPS,
    UNKNOWN_CELL,
    Column,
    ColumnGroup,
)
from cerberus.shared.source_classification.source_oracle import SourceKind

if TYPE_CHECKING:
    from cerberus.shared.source_classification.source_oracle import SourceOracle

REPORT_NAME = "line_and_token_stats.md"

# Generated bulk, matched by file name: lock files, and the reports earlier runs left in the tree.
EXCLUDED_FILES = ("*.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", REPORT_NAME)

# Rows restating several others as one language, listed beside the rows they gather rather than replacing them.
ROLLUPS: dict[str, tuple[str, ...]] = {"TypeScript": (".ts", ".tsx")}


def build_rollups(languages: dict[str, Counter[str]]) -> dict[str, Counter[str]]:
    """Gather each rollup's parts, skipping any that only one part is present for — it would just repeat that row."""
    rollups: dict[str, Counter[str]] = {}
    for name, parts in ROLLUPS.items():
        present = [languages[part] for part in parts if part in languages]
        if len(present) > 1:
            gathered: Counter[str] = Counter()
            for counts in present:
                gathered.update(counts)
            rollups[name] = gathered
    return rollups


def format_cell(counts: Counter[str], key: str, denominator: int | None) -> str:
    """Distinguish a measured zero from a column this language has no grammar to fill.

    A share column reads against the base `SHARE_BASES` names for it, and every row divides by its
    own base rather than by the table's — which is what makes one language's mix comparable to
    another's.
    """
    if key not in counts:
        return UNKNOWN_CELL
    if denominator is None:
        return f"{counts[key]:,}"
    return f"{100 * counts[key] / denominator:.1f}%" if denominator else UNKNOWN_CELL


def arrange_columns(groups: tuple[ColumnGroup, ...], total: Counter[str]) -> list[Column]:
    def get_column_total(column: Column) -> int:
        return total[column[1]]

    return [
        column
        for parts, group_total in groups
        for column in (*sorted(parts, key=get_column_total), *((group_total,) if group_total else ()))
    ]


def format_table(
    rows: dict[str, Counter[str]], groups: tuple[ColumnGroup, ...], label: str, rollups: dict[str, Counter[str]]
) -> list[str]:
    keys = {key for parts, group_total in groups for _, key in (*parts, *((group_total,) if group_total else ()))}
    measured = {name: counts for name, counts in rows.items() if keys & counts.keys()}
    total: Counter[str] = Counter()
    for counts in measured.values():
        total.update(counts)
    shares = {key: SHARE_BASES[key] for parts, _ in groups for _, key in parts if key in SHARE_BASES}
    # A share on the total row divides by the totals of the rows that reported it, so a language with
    # no grammar to fill that column stays out of its denominator as well as out of its numerator.
    share_bases = {
        key: sum(counts[base_key] for counts in measured.values() if key in counts) for key, base_key in shares.items()
    }
    # Rollups restate rows already counted above, so they join the table after the totals are settled.
    measured |= {name: counts for name, counts in rollups.items() if keys & counts.keys()}
    columns = arrange_columns(groups, total)
    headers = [label, *(header for header, _ in columns)]
    # The heaviest row leads, ranked by the total closing the table's first group — the same number
    # that group's last column reports, so the row order and that column agree.
    first_group_width = len(groups[0][0]) + (1 if groups[0][1] else 0)
    rank_key = columns[first_group_width - 1][1]

    def get_rank_count(row: tuple[str, Counter[str]]) -> int:
        return row[1][rank_key]

    heaviest_first = sorted(measured.items(), key=get_rank_count, reverse=True)

    def format_row(name: str, counts: Counter[str], bases: dict[str, int]) -> str:
        cells = (format_cell(counts, key, bases.get(key) if key in shares else None) for _, key in columns)
        return "| " + " | ".join([name, *cells]) + " |"

    body = [
        *(
            format_row(name, counts, {key: counts[base_key] for key, base_key in shares.items()})
            for name, counts in heaviest_first
        ),
        format_row("**Total**", total, share_bases),
    ]
    return ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|", *body]


LINES_LEGEND = (
    ("> `Prose` — comment-only lines (no code); or non-blank lines in .md."),
    ">",
    ("> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc."),
    ">",
    ("> `Total` — non-blank lines."),
)

TOKEN_LEGEND = (
    ("> `Lexical tokens` — the smallest pieces the language sees."),
    ">",
    ("> `Prose` — comments; a comment counts as one token however many lines it spans."),
    ">",
    ("> `Literal` — a value: `42`, `true`, `null`."),
    ">",
    ("> `String` — anything inside quotes, plus template strings, regexes, YAML scalars and HTML text."),
    ">",
    ("> `Identifier` — names for variables, functions, properties, types, CSS selectors, HTML tags."),
    ">",
    ("> `Syntax` — language punctuation and keywords: `{`, `,`, `=>` and `const`, `let` etc."),
    ">",
    ("> `Code` — everything but prose."),
    ">",
    ("> `CST` — Concrete Syntax Tree - the language syntax"),
    ">",
    ("> `CST named` — named nodes, excludes punctuation."),
)

BPE_LEGEND = (
    ("> `BPE` — Byte Pair Encoding, tiktoken `o200k_base`."),
    ">",
    ("> `Prose` — comments; or everything non-whitespace in .md."),
    ">",
    ("> `Code` — everything but prose and whitespace."),
    ">",
    ("> `Total` — tokens that aren't whitespace."),
)


def list_report_paths(tracked: list[str]) -> list[Path]:
    return [path for path in map(Path, tracked) if not any(path.match(pattern) for pattern in EXCLUDED_FILES)]


def build_report(root: Path, paths: list[Path], title: str, oracle: SourceOracle) -> str:
    languages, source_counts, binaries = measure_files(paths, root, oracle)
    summary = []
    for kind, counts in source_counts.items():
        code_lines = sum(language["code"] for language in counts.values())
        code_bpe = sum(language["bpe_code"] for language in counts.values())
        label = "tests" if kind is SourceKind.TEST else kind
        summary.append(f"{label} {code_lines:,}/{code_bpe:,}")
    sections = [f"# Stats - {title}", "", f"TLDR: {' · '.join(summary)}"]
    scopes = {"": languages, "Production ": source_counts[SourceKind.PROD]}
    for prefix, counts in scopes.items():
        if prefix:
            sections += [
                "",
                (
                    "Production scope: Cerberus source defaults, overlaid by `[source_oracle]` in the repository's "
                    "`cerberus.toml`. Includes assets and configuration under production roots; excludes test files. "
                    "Metrics use the legends above."
                ),
            ]
            if not counts:
                sections += ["", "No production source files in this scope."]
        rollups = build_rollups(counts)
        for heading, groups, legend in (
            ("Line Counts", CENSUS_GROUPS, LINES_LEGEND),
            ("Lexical Token and CST Node Counts", TOKEN_GROUPS, TOKEN_LEGEND),
            ("BPE Token Counts", BPE_GROUPS, BPE_LEGEND),
        ):
            sections += ["", f"## {prefix}{heading}", "", *format_table(counts, groups, "Language", rollups)]
            if not prefix:
                sections += ["", *legend]
    if binaries:
        sections += [
            "",
            "### Left out files",
            "",
            *(f"- `{path}` — binary" for path in sorted(binaries)),
        ]
    return "\n".join([*sections, ""])


def save_report(destination: Path, report: str) -> None:
    if destination.is_symlink():
        message = f"Refusing to overwrite a symbolic link at {destination}"
        raise ValueError(message)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(report, encoding="utf-8")
