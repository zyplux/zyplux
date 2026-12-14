# Stats - zyplux

TLDR: prod 21,137/204,470 · infra 576/4,483 · tests 21,804/247,968

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 244 | 11.0% | 0.9% | 99.1% | 30,134 |
| .ts | 189 | 9.2% | 0.6% | 99.4% | 11,263 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,233 |
| Markdown | 157 | — | 100.0% | 0.0% | 4,925 |
| TOML | 14 | 0.0% | 5.0% | 95.0% | 893 |
| YAML | 9 | 0.0% | 0.8% | 99.2% | 721 |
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
| **Total** | 668 | 8.7% | 9.6% | 90.4% | 55,486 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.1% | 28.3% | 49.3% | 99.8% | 255,431 | 265,507 | 391,736 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 97,045 | 75,222 | 143,948 |
| JSON | 0.0% | 2.9% | 21.5% | 0.0% | 75.7% | 100.0% | 46,322 | 28,887 | 63,934 |
| TOML | 2.3% | 1.7% | 21.9% | 23.7% | 50.3% | 97.7% | 2,603 | 2,048 | 3,358 |
| YAML | 0.3% | 1.2% | 51.5% | 0.0% | 46.9% | 99.7% | 1,840 | 4,385 | 5,248 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.2% | 2.0% | 17.3% | 23.3% | 57.3% | 99.8% | 403,411 | 376,237 | 608,482 |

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
| Python | 1.5% | 1.7% | 34.0% | 30.9% | 31.9% | 98.3% | 325,472 |
| .ts | 1.0% | 0.3% | 24.6% | 42.0% | 32.0% | 99.7% | 115,771 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 86,020 |
| JSON | 2.0% | 0.0% | 0.0% | 35.6% | 62.4% | 100.0% | 65,770 |
| TOML | 0.5% | 12.5% | 12.1% | 10.2% | 64.7% | 87.5% | 9,139 |
| YAML | 0.5% | 2.3% | 0.0% | 17.7% | 79.4% | 97.7% | 4,606 |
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
| **Total** | 1.5% | 15.3% | 27.0% | 33.5% | 36.7% | 84.7% | 610,031 |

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
| Python | 0.8% | 152 | 20.4% | 99.2% | 13,415 |
| .ts | 0.1% | 95 | 17.3% | 99.9% | 5,409 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,908 |
| TOML | 1.1% | 7 | 0.0% | 98.9% | 356 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.7% | 281 | 17.3% | 99.3% | 21,338 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.3% | 32.5% | 52.1% | 99.9% | 114,957 | 117,556 | 177,745 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,167 | 38,975 | 72,110 |
| JSON | 0.0% | 8.8% | 15.9% | 0.0% | 75.3% | 100.0% | 14,647 | 9,160 | 20,194 |
| TOML | 0.3% | 1.2% | 23.0% | 23.0% | 52.5% | 99.7% | 1,159 | 879 | 1,488 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.3% | 28.0% | 58.3% | 99.9% | 179,352 | 167,597 | 272,737 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.5% | 1.6% | 24.6% | 33.9% | 38.3% | 98.5% | 131,754 |
| .ts | 0.3% | 1.5% | 15.6% | 32.5% | 50.1% | 99.7% | 51,479 |
| JSON | 0.0% | 6.7% | 54.8% | 0.0% | 38.6% | 100.0% | 19,304 |
| TOML | 2.9% | 0.6% | 65.3% | 16.8% | 14.4% | 97.1% | 2,900 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 546 |
| **Total** | 1.5% | 2.0% | 26.2% | 29.9% | 40.8% | 98.5% | 208,050 |

### Left out files

- `docs/assets/og.png` — binary
