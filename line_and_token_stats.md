# Stats - zyplux

TLDR: prod 21,414/207,730 · infra 563/4,369 · tests 21,714/248,330

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 256 | 11.2% | 0.8% | 99.2% | 30,289 |
| .ts | 191 | 9.3% | 0.6% | 99.4% | 11,278 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,101 |
| Markdown | 159 | — | 100.0% | 0.0% | 4,993 |
| TOML | 14 | 0.0% | 5.0% | 95.0% | 896 |
| YAML | 9 | 0.0% | 0.8% | 99.2% | 739 |
| justfile | 1 | — | — | — | 88 |
| .just | 1 | — | — | — | 60 |
| Containerfile | 1 | — | — | — | 43 |
| .gitignore | 1 | — | — | — | 34 |
| .service | 2 | — | — | — | 27 |
| Shell | 1 | 12.5% | 4.2% | 95.8% | 24 |
| LICENSE | 1 | — | — | — | 17 |
| .containerignore | 1 | — | — | — | 9 |
| CODEOWNERS | 1 | — | — | — | 7 |
| .prettierignore | 1 | — | — | — | 3 |
| .svg | 1 | — | — | — | 3 |
| .nvmrc | 1 | — | — | — | 1 |
| .python-version | 1 | — | — | — | 1 |
| **Total** | 684 | 8.8% | 9.7% | 90.3% | 55,613 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.3% | 28.1% | 49.3% | 99.8% | 258,984 | 268,976 | 396,868 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 97,304 | 75,427 | 144,340 |
| JSON | 0.0% | 2.9% | 21.3% | 0.0% | 75.9% | 100.0% | 45,542 | 28,339 | 62,892 |
| TOML | 2.3% | 1.8% | 21.8% | 23.8% | 50.3% | 97.7% | 2,616 | 2,060 | 3,376 |
| YAML | 0.3% | 1.2% | 51.6% | 0.0% | 46.8% | 99.7% | 1,865 | 4,460 | 5,333 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.2% | 2.0% | 17.4% | 23.3% | 57.2% | 99.8% | 406,481 | 379,450 | 613,067 |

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
| Python | 1.5% | 1.6% | 33.8% | 30.9% | 32.1% | 98.4% | 328,654 |
| .ts | 1.0% | 0.3% | 24.6% | 42.1% | 32.0% | 99.7% | 116,052 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 87,718 |
| JSON | 2.0% | 0.0% | 0.0% | 35.8% | 62.2% | 100.0% | 64,415 |
| TOML | 0.5% | 12.5% | 12.1% | 10.3% | 64.5% | 87.5% | 9,145 |
| YAML | 0.5% | 2.3% | 0.0% | 17.7% | 79.5% | 97.7% | 4,672 |
| justfile | — | — | — | — | — | — | 820 |
| Containerfile | — | — | — | — | — | — | 724 |
| .just | — | — | — | — | — | — | 546 |
| Shell | 5.4% | 1.7% | 49.0% | 19.4% | 24.5% | 98.3% | 294 |
| LICENSE | — | — | — | — | — | — | 210 |
| .service | — | — | — | — | — | — | 179 |
| .svg | — | — | — | — | — | — | 160 |
| .gitignore | — | — | — | — | — | — | 149 |
| CODEOWNERS | — | — | — | — | — | — | 92 |
| .containerignore | — | — | — | — | — | — | 66 |
| .prettierignore | — | — | — | — | — | — | 9 |
| .python-version | — | — | — | — | — | — | 3 |
| .nvmrc | — | — | — | — | — | — | 1 |
| **Total** | 1.5% | 15.5% | 26.9% | 33.5% | 36.8% | 84.5% | 613,909 |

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
| Python | 0.7% | 162 | 20.4% | 99.3% | 13,671 |
| .ts | 0.1% | 96 | 17.3% | 99.9% | 5,416 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,914 |
| TOML | 1.1% | 7 | 0.0% | 98.9% | 359 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.6% | 292 | 17.3% | 99.4% | 21,610 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.4% | 32.5% | 52.1% | 99.9% | 117,827 | 120,375 | 181,994 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,243 | 39,041 | 72,229 |
| JSON | 0.0% | 8.8% | 15.9% | 0.0% | 75.3% | 100.0% | 14,685 | 9,184 | 20,247 |
| TOML | 0.3% | 1.3% | 22.8% | 23.1% | 52.5% | 99.7% | 1,172 | 891 | 1,506 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.4% | 28.0% | 58.1% | 99.9% | 182,349 | 170,518 | 277,176 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.4% | 1.6% | 24.8% | 33.9% | 38.4% | 98.6% | 134,783 |
| .ts | 0.3% | 1.5% | 15.7% | 32.4% | 50.1% | 99.7% | 51,562 |
| JSON | 0.0% | 6.7% | 54.8% | 0.0% | 38.6% | 100.0% | 19,357 |
| TOML | 2.8% | 0.6% | 65.1% | 16.9% | 14.6% | 97.2% | 2,917 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 546 |
| **Total** | 1.4% | 2.0% | 26.2% | 29.9% | 40.8% | 98.6% | 211,232 |

### Left out files

- `docs/assets/og.png` — binary
