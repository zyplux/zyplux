"""Define the metrics and their percentage denominators for each report table."""

# A table is a run of column groups; a group is its parts plus the total that closes it, if it has one.
# Parts are laid out lightest-first from the totals actually measured, so a table's column order tracks
# what the reported directory holds rather than a guess made here.
Column = tuple[str, str]
ColumnGroup = tuple[tuple[Column, ...], Column | None]

# Columns standing for several others gathered together, counted once per file alongside their parts.
SUMMED_KEYS: dict[str, tuple[str, ...]] = {
    "lex_code": ("lex_identifiers", "lex_literals", "lex_strings", "lex_syntax"),
    "bpe_code": ("bpe_identifiers", "bpe_literals", "bpe_strings", "bpe_syntax"),
}

# Columns shown as a percentage, each against the base named here: content categories read against
# the spelled total, so blanks and whitespace don't dilute them.
SHARE_BASES: dict[str, str] = {
    "branches": "spelled_lines",
    "code": "spelled_lines",
    "prose": "spelled_lines",
    "lex_code": "lex_total",
    "lex_identifiers": "lex_total",
    "lex_literals": "lex_total",
    "lex_prose": "lex_total",
    "lex_strings": "lex_total",
    "lex_syntax": "lex_total",
    "bpe_code": "bpe_spelled",
    "bpe_identifiers": "bpe_spelled",
    "bpe_literals": "bpe_spelled",
    "bpe_prose": "bpe_spelled",
    "bpe_strings": "bpe_spelled",
    "bpe_syntax": "bpe_spelled",
}

CENSUS_GROUPS: tuple[ColumnGroup, ...] = (
    (
        (
            ("Files", "files"),
            ("Prose", "prose"),
            ("Branch", "branches"),
            ("Code", "code"),
        ),
        ("Total", "spelled_lines"),
    ),
)
TOKEN_GROUPS: tuple[ColumnGroup, ...] = (
    (
        (
            ("Prose", "lex_prose"),
            ("Literal", "lex_literals"),
            ("String", "lex_strings"),
            ("Identifier", "lex_identifiers"),
            ("Syntax", "lex_syntax"),
            ("Code", "lex_code"),
        ),
        ("Total", "lex_total"),
    ),
    ((("CST", "cst_nodes"), ("CST named", "cst_named_nodes")), None),
)
BPE_GROUPS: tuple[ColumnGroup, ...] = (
    (
        (
            ("Literal", "bpe_literals"),
            ("Prose", "bpe_prose"),
            ("String", "bpe_strings"),
            ("Identifier", "bpe_identifiers"),
            ("Syntax", "bpe_syntax"),
            ("Code", "bpe_code"),
        ),
        ("Total", "bpe_spelled"),
    ),
)
PARSED_KEYS = tuple(
    key
    for parts, total in (*CENSUS_GROUPS, *TOKEN_GROUPS, *BPE_GROUPS)
    for _, key in (*parts, *((total,) if total else ()))
)
UNKNOWN_CELL = "—"
