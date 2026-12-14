# Stats - zyplux

TLDR: prod 21,081/203,954 · infra 576/4,477 · tests 21,735/247,091

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 244 | 11.0% | 0.9% | 99.1% | 30,010 |
| .ts | 189 | 9.2% | 0.6% | 99.4% | 11,263 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,231 |
| Markdown | 157 | — | 100.0% | 0.0% | 4,916 |
| TOML | 14 | 0.0% | 5.1% | 94.9% | 891 |
| YAML | 9 | 0.0% | 0.8% | 99.2% | 719 |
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
| **Total** | 668 | 8.7% | 9.6% | 90.4% | 55,347 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.1% | 28.3% | 49.3% | 99.8% | 254,188 | 264,207 | 389,852 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 97,045 | 75,222 | 143,948 |
| JSON | 0.0% | 2.9% | 21.4% | 0.0% | 75.7% | 100.0% | 46,270 | 28,845 | 63,874 |
| TOML | 2.3% | 1.7% | 21.9% | 23.7% | 50.3% | 97.7% | 2,599 | 2,046 | 3,354 |
| YAML | 0.3% | 1.3% | 51.5% | 0.0% | 46.9% | 99.7% | 1,836 | 4,377 | 5,238 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.2% | 2.0% | 17.2% | 23.3% | 57.4% | 99.8% | 402,108 | 374,885 | 606,524 |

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
| Python | 1.5% | 1.7% | 34.1% | 30.9% | 31.8% | 98.3% | 324,088 |
| .ts | 1.0% | 0.3% | 24.6% | 42.0% | 32.0% | 99.7% | 115,771 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 85,884 |
| JSON | 2.0% | 0.0% | 0.0% | 35.6% | 62.4% | 100.0% | 65,620 |
| TOML | 0.5% | 12.5% | 12.1% | 10.3% | 64.5% | 87.5% | 9,109 |
| YAML | 0.5% | 2.4% | 0.0% | 17.7% | 79.4% | 97.6% | 4,592 |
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
| **Total** | 1.5% | 15.4% | 27.0% | 33.5% | 36.7% | 84.6% | 608,317 |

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
| Python | 0.8% | 152 | 20.3% | 99.2% | 13,360 |
| .ts | 0.1% | 95 | 17.3% | 99.9% | 5,409 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,908 |
| TOML | 1.1% | 7 | 0.0% | 98.9% | 354 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.7% | 281 | 17.2% | 99.3% | 21,281 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.3% | 32.5% | 52.1% | 99.9% | 114,467 | 117,044 | 176,970 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,167 | 38,975 | 72,110 |
| JSON | 0.0% | 8.8% | 15.9% | 0.0% | 75.3% | 100.0% | 14,647 | 9,160 | 20,194 |
| TOML | 0.3% | 1.2% | 22.9% | 23.0% | 52.6% | 99.7% | 1,155 | 877 | 1,484 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.3% | 28.0% | 58.3% | 99.9% | 178,858 | 167,083 | 271,958 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.5% | 1.6% | 24.6% | 33.9% | 38.3% | 98.5% | 131,247 |
| .ts | 0.3% | 1.5% | 15.6% | 32.5% | 50.1% | 99.7% | 51,479 |
| JSON | 0.0% | 6.7% | 54.8% | 0.0% | 38.6% | 100.0% | 19,304 |
| TOML | 2.9% | 0.6% | 65.1% | 16.9% | 14.6% | 97.1% | 2,876 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 546 |
| **Total** | 1.5% | 2.0% | 26.2% | 29.9% | 40.8% | 98.5% | 207,519 |

### Left out files

- `docs/assets/og.png` — binary
