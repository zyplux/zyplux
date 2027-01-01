# Stats - zyplux

TLDR: prod 21,168/205,401 · infra 555/4,269 · tests 21,499/246,181

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 270 | 11.3% | 0.8% | 99.2% | 29,821 |
| .ts | 191 | 9.3% | 0.6% | 99.4% | 11,303 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,283 |
| Markdown | 158 | — | 100.0% | 0.0% | 5,047 |
| TOML | 13 | 0.0% | 5.4% | 94.6% | 864 |
| YAML | 9 | 0.0% | 0.8% | 99.2% | 765 |
| justfile | 1 | — | — | — | 74 |
| .just | 1 | — | — | — | 60 |
| Containerfile | 1 | — | — | — | 41 |
| .gitignore | 1 | — | — | — | 33 |
| .service | 2 | — | — | — | 27 |
| Shell | 1 | 12.5% | 4.2% | 95.8% | 24 |
| LICENSE | 1 | — | — | — | 17 |
| .containerignore | 1 | — | — | — | 8 |
| CODEOWNERS | 1 | — | — | — | 7 |
| .prettierignore | 1 | — | — | — | 3 |
| .svg | 1 | — | — | — | 3 |
| .nvmrc | 1 | — | — | — | 1 |
| .python-version | 1 | — | — | — | 1 |
| **Total** | 696 | 8.8% | 9.8% | 90.2% | 55,382 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.6% | 28.0% | 49.2% | 99.8% | 255,960 | 265,646 | 391,859 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 97,546 | 75,618 | 144,697 |
| JSON | 0.0% | 2.8% | 21.6% | 0.0% | 75.6% | 100.0% | 46,605 | 29,088 | 64,305 |
| TOML | 2.5% | 1.9% | 21.5% | 23.9% | 50.2% | 97.5% | 2,511 | 1,982 | 3,242 |
| YAML | 0.3% | 1.2% | 51.6% | 0.0% | 46.9% | 99.7% | 1,920 | 4,589 | 5,489 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.1% | 2.0% | 17.5% | 23.1% | 57.3% | 99.9% | 404,712 | 377,111 | 609,850 |

> `Lexical tokens` — the smallest pieces the language sees.
>
> `Prose` — comments; a comment counts as one token however many lines it spans.
>
> `Literal` — a value: `42`, `true`, `null`.
>
> `String` — anything inside quotes, plus template strings, regexes, YAML scalars and HTML text.
>
> `Identifier` — names for variables, functions, properties, types, CSS selectors, HTML tags.
>
> `Syntax` — language punctuation and keywords: `{`, `,`, `=>` and `const`, `let` etc.
>
> `Code` — everything but prose.
>
> `CST` — Concrete Syntax Tree - the language syntax
>
> `CST named` — named nodes, excludes punctuation.

## BPE Token Counts

| Language | Literal | Prose | Identifier | Syntax | String | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.6% | 1.5% | 33.8% | 30.9% | 32.2% | 98.5% | 323,737 |
| .ts | 1.0% | 0.3% | 24.6% | 42.1% | 32.0% | 99.7% | 116,306 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 89,641 |
| JSON | 2.0% | 0.0% | 0.0% | 35.2% | 62.8% | 100.0% | 66,727 |
| TOML | 0.6% | 13.2% | 12.1% | 10.2% | 63.9% | 86.8% | 8,834 |
| YAML | 0.5% | 2.2% | 0.0% | 17.7% | 79.5% | 97.8% | 4,812 |
| justfile | — | — | — | — | — | — | 693 |
| Containerfile | — | — | — | — | — | — | 678 |
| .just | — | — | — | — | — | — | 546 |
| Shell | 5.4% | 1.7% | 49.0% | 19.4% | 24.5% | 98.3% | 294 |
| LICENSE | — | — | — | — | — | — | 210 |
| .service | — | — | — | — | — | — | 179 |
| .svg | — | — | — | — | — | — | 160 |
| .gitignore | — | — | — | — | — | — | 145 |
| CODEOWNERS | — | — | — | — | — | — | 92 |
| .containerignore | — | — | — | — | — | — | 57 |
| .prettierignore | — | — | — | — | — | — | 9 |
| .python-version | — | — | — | — | — | — | 3 |
| .nvmrc | — | — | — | — | — | — | 1 |
| **Total** | 1.5% | 15.8% | 26.7% | 33.5% | 37.1% | 84.2% | 613,124 |

> `BPE` — Byte Pair Encoding, tiktoken `o200k_base`.
>
> `Prose` — comments; or everything non-whitespace in .md.
>
> `Code` — everything but prose and whitespace.
>
> `Total` — tokens that aren't whitespace.

Production scope: Cerberus source defaults, overlaid by `[source_oracle]` in the repository's `cerberus.toml`. Includes assets and configuration under production roots; excludes test files. Metrics use the legends above.

## Production Line Counts

| Language | Prose | Files | Branch | Code | Total |
|---|---|---|---|---|---|
| Python | 0.7% | 180 | 20.6% | 99.3% | 13,441 |
| .ts | 0.1% | 96 | 17.3% | 99.9% | 5,426 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,914 |
| TOML | 1.2% | 6 | 0.0% | 98.8% | 331 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.6% | 309 | 17.4% | 99.4% | 21,362 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.3% | 32.6% | 52.0% | 99.9% | 116,003 | 118,357 | 178,932 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,331 | 39,108 | 72,355 |
| JSON | 0.0% | 8.8% | 15.9% | 0.0% | 75.3% | 100.0% | 14,685 | 9,184 | 20,247 |
| TOML | 0.4% | 1.4% | 22.9% | 22.8% | 52.5% | 99.6% | 1,079 | 816 | 1,383 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.3% | 28.0% | 58.2% | 99.9% | 180,520 | 168,492 | 274,117 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.4% | 1.6% | 24.5% | 34.0% | 38.4% | 98.6% | 132,593 |
| .ts | 0.3% | 1.5% | 15.7% | 32.4% | 50.1% | 99.7% | 51,670 |
| JSON | 0.0% | 6.7% | 54.8% | 0.0% | 38.6% | 100.0% | 19,357 |
| TOML | 3.1% | 0.6% | 64.8% | 16.8% | 14.6% | 96.9% | 2,647 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 546 |
| **Total** | 1.4% | 2.0% | 26.0% | 30.0% | 40.9% | 98.6% | 208,880 |

### Left out files

- `docs/assets/og.png` — binary
