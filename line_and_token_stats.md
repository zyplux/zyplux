# Stats - zyplux

TLDR: prod 21,210/205,819 · infra 555/4,276 · tests 21,446/245,626

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 272 | 11.3% | 0.8% | 99.2% | 29,810 |
| .ts | 191 | 9.3% | 0.6% | 99.4% | 11,303 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,281 |
| Markdown | 159 | — | 100.0% | 0.0% | 5,034 |
| TOML | 13 | 0.0% | 5.4% | 94.6% | 865 |
| YAML | 9 | 0.0% | 0.8% | 99.2% | 764 |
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
| **Total** | 699 | 8.8% | 9.8% | 90.2% | 55,356 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.5% | 28.0% | 49.2% | 99.8% | 255,744 | 265,426 | 391,572 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 97,546 | 75,618 | 144,697 |
| JSON | 0.0% | 2.8% | 21.6% | 0.0% | 75.6% | 100.0% | 46,579 | 29,067 | 64,275 |
| TOML | 2.5% | 1.9% | 21.5% | 23.9% | 50.2% | 97.5% | 2,514 | 1,984 | 3,246 |
| YAML | 0.3% | 1.2% | 51.6% | 0.0% | 46.9% | 99.7% | 1,918 | 4,585 | 5,484 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.1% | 2.0% | 17.5% | 23.1% | 57.3% | 99.9% | 404,471 | 376,868 | 609,532 |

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
| Python | 1.6% | 1.5% | 33.8% | 30.9% | 32.2% | 98.5% | 323,595 |
| .ts | 1.0% | 0.3% | 24.6% | 42.1% | 32.0% | 99.7% | 116,306 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 89,059 |
| JSON | 2.0% | 0.0% | 0.0% | 35.4% | 62.6% | 100.0% | 66,428 |
| TOML | 0.6% | 13.2% | 12.2% | 10.3% | 63.8% | 86.8% | 8,838 |
| YAML | 0.5% | 2.2% | 0.0% | 17.7% | 79.5% | 97.8% | 4,814 |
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
| **Total** | 1.5% | 15.7% | 26.8% | 33.5% | 37.0% | 84.3% | 612,107 |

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
| Python | 0.7% | 181 | 20.5% | 99.3% | 13,482 |
| .ts | 0.1% | 96 | 17.3% | 99.9% | 5,426 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,914 |
| TOML | 1.2% | 6 | 0.0% | 98.8% | 332 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.6% | 310 | 17.4% | 99.4% | 21,404 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.3% | 32.6% | 52.0% | 99.9% | 116,250 | 118,599 | 179,306 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,331 | 39,108 | 72,355 |
| JSON | 0.0% | 8.8% | 15.9% | 0.0% | 75.3% | 100.0% | 14,685 | 9,184 | 20,247 |
| TOML | 0.4% | 1.4% | 22.8% | 22.8% | 52.6% | 99.6% | 1,082 | 818 | 1,387 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.3% | 28.1% | 58.2% | 99.9% | 180,770 | 168,736 | 274,495 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.4% | 1.6% | 24.6% | 34.0% | 38.4% | 98.6% | 133,003 |
| .ts | 0.3% | 1.5% | 15.7% | 32.4% | 50.1% | 99.7% | 51,670 |
| JSON | 0.0% | 6.7% | 54.8% | 0.0% | 38.6% | 100.0% | 19,357 |
| TOML | 3.1% | 0.6% | 64.6% | 17.0% | 14.7% | 96.9% | 2,655 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 546 |
| **Total** | 1.4% | 2.0% | 26.0% | 30.0% | 40.9% | 98.6% | 209,298 |

### Left out files

- `docs/assets/og.png` — binary
