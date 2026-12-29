# Stats - zyplux

TLDR: prod 21,524/208,771 · infra 563/4,362 · tests 21,372/244,617

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 275 | 11.3% | 0.8% | 99.2% | 30,049 |
| .ts | 191 | 9.3% | 0.6% | 99.4% | 11,278 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,245 |
| Markdown | 161 | — | 100.0% | 0.0% | 5,021 |
| TOML | 14 | 0.0% | 5.0% | 95.0% | 899 |
| YAML | 9 | 0.0% | 0.8% | 99.2% | 756 |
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
| **Total** | 705 | 8.8% | 9.7% | 90.3% | 55,565 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.4% | 28.1% | 49.3% | 99.8% | 257,501 | 267,210 | 394,417 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 97,304 | 75,427 | 144,340 |
| JSON | 0.0% | 2.9% | 21.4% | 0.0% | 75.8% | 100.0% | 46,292 | 28,850 | 63,919 |
| TOML | 2.3% | 1.8% | 21.9% | 23.7% | 50.3% | 97.7% | 2,622 | 2,063 | 3,382 |
| YAML | 0.3% | 1.2% | 51.7% | 0.0% | 46.8% | 99.7% | 1,903 | 4,556 | 5,446 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.1% | 2.0% | 17.4% | 23.2% | 57.3% | 99.9% | 405,792 | 378,294 | 611,762 |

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
| Python | 1.6% | 1.5% | 33.8% | 31.0% | 32.1% | 98.5% | 325,547 |
| .ts | 1.0% | 0.3% | 24.6% | 42.1% | 32.0% | 99.7% | 116,052 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 88,448 |
| JSON | 2.0% | 0.0% | 0.0% | 35.7% | 62.3% | 100.0% | 65,551 |
| TOML | 0.5% | 12.5% | 12.1% | 10.3% | 64.6% | 87.5% | 9,165 |
| YAML | 0.5% | 2.3% | 0.0% | 17.6% | 79.6% | 97.7% | 4,787 |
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
| **Total** | 1.5% | 15.6% | 26.8% | 33.6% | 36.9% | 84.4% | 612,803 |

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
| Python | 0.7% | 182 | 20.3% | 99.3% | 13,779 |
| .ts | 0.1% | 96 | 17.3% | 99.9% | 5,416 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,914 |
| TOML | 1.1% | 7 | 0.0% | 98.9% | 362 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.6% | 312 | 17.3% | 99.4% | 21,721 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.3% | 32.5% | 52.1% | 99.9% | 118,908 | 121,351 | 183,516 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,243 | 39,041 | 72,229 |
| JSON | 0.0% | 8.8% | 15.9% | 0.0% | 75.3% | 100.0% | 14,685 | 9,184 | 20,247 |
| TOML | 0.3% | 1.3% | 22.9% | 23.0% | 52.5% | 99.7% | 1,178 | 894 | 1,512 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.4% | 28.1% | 58.1% | 99.9% | 183,436 | 171,497 | 278,704 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.4% | 1.6% | 24.6% | 34.0% | 38.4% | 98.6% | 135,815 |
| .ts | 0.3% | 1.5% | 15.7% | 32.4% | 50.1% | 99.7% | 51,562 |
| JSON | 0.0% | 6.7% | 54.8% | 0.0% | 38.6% | 100.0% | 19,357 |
| TOML | 2.8% | 0.6% | 65.4% | 16.7% | 14.4% | 97.2% | 2,944 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 546 |
| **Total** | 1.4% | 2.0% | 26.1% | 30.1% | 40.8% | 98.6% | 212,291 |

### Left out files

- `docs/assets/og.png` — binary
