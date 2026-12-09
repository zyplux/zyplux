# Stats - zyplux

TLDR: prod 20,864/201,864 · infra 571/4,419 · tests 21,576/245,164

## Line Counts

| Language | Files | Branch | Prose | Code | Total |
|---|---|---|---|---|---|
| Python | 243 | 11.0% | 0.9% | 99.1% | 29,727 |
| .ts | 189 | 9.2% | 0.6% | 99.4% | 11,228 |
| JSON | 41 | 0.0% | 0.0% | 100.0% | 7,150 |
| Markdown | 157 | — | 100.0% | 0.0% | 4,848 |
| TOML | 14 | 0.0% | 5.1% | 94.9% | 890 |
| YAML | 9 | 0.0% | 0.9% | 99.1% | 661 |
| justfile | 1 | — | — | — | 82 |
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
| **Total** | 667 | 8.7% | 9.6% | 90.4% | 54,815 |

> `Prose` — comment-only lines (no code); or non-blank lines in .md.
>
> `Branch` — `if`, loops, `catch`, `case`, ternaries, short-circuit operators, etc.
>
> `Total` — non-blank lines.

## Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.2% | 2.1% | 20.1% | 28.3% | 49.3% | 99.8% | 251,505 | 261,450 | 385,759 |
| .ts | 0.1% | 1.2% | 6.8% | 21.7% | 70.2% | 99.9% | 96,780 | 75,040 | 143,575 |
| JSON | 0.0% | 2.7% | 21.5% | 0.0% | 75.7% | 100.0% | 45,625 | 28,440 | 62,985 |
| TOML | 2.3% | 1.7% | 21.8% | 23.7% | 50.3% | 97.7% | 2,596 | 2,043 | 3,350 |
| YAML | 0.4% | 1.4% | 51.8% | 0.0% | 46.5% | 99.6% | 1,699 | 4,056 | 4,846 |
| Shell | 0.6% | 8.2% | 8.8% | 40.0% | 42.4% | 99.4% | 170 | 188 | 258 |
| **Total** | 0.2% | 1.9% | 17.2% | 23.3% | 57.4% | 99.8% | 398,375 | 371,217 | 600,773 |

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
| Python | 1.5% | 1.7% | 34.1% | 30.8% | 31.9% | 98.3% | 321,031 |
| .ts | 1.0% | 0.3% | 24.6% | 42.1% | 32.0% | 99.7% | 115,455 |
| Markdown | — | 100.0% | — | — | — | 0.0% | 84,995 |
| JSON | 1.9% | 0.0% | 0.0% | 35.6% | 62.5% | 100.0% | 64,780 |
| TOML | 0.5% | 12.6% | 12.1% | 10.3% | 64.5% | 87.4% | 9,085 |
| YAML | 0.6% | 2.5% | 0.0% | 17.6% | 79.3% | 97.5% | 4,247 |
| justfile | — | — | — | — | — | — | 734 |
| Containerfile | — | — | — | — | — | — | 724 |
| .just | — | — | — | — | — | — | 532 |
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
| **Total** | 1.5% | 15.3% | 27.0% | 33.5% | 36.7% | 84.7% | 602,746 |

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
| Python | 0.8% | 151 | 20.3% | 99.2% | 13,209 |
| .ts | 0.1% | 95 | 17.3% | 99.9% | 5,401 |
| JSON | 0.0% | 22 | 0.0% | 100.0% | 1,851 |
| TOML | 1.1% | 7 | 0.0% | 98.9% | 353 |
| YAML | 0.0% | 2 | 0.0% | 100.0% | 168 |
| .just | — | 1 | — | — | 60 |
| Markdown | 100.0% | 2 | — | 0.0% | 22 |
| **Total** | 0.7% | 280 | 17.2% | 99.3% | 21,064 |

## Production Lexical Token and CST Node Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total | CST named | CST |
|---|---|---|---|---|---|---|---|---|---|
| Python | 0.1% | 2.0% | 13.3% | 32.5% | 52.1% | 99.9% | 113,166 | 115,732 | 174,976 |
| .ts | 0.0% | 1.5% | 4.5% | 26.0% | 68.0% | 100.0% | 48,125 | 38,953 | 72,056 |
| JSON | 0.0% | 8.6% | 16.1% | 0.0% | 75.3% | 100.0% | 14,144 | 8,853 | 19,497 |
| TOML | 0.3% | 1.2% | 22.8% | 23.0% | 52.6% | 99.7% | 1,152 | 874 | 1,480 |
| YAML | 0.0% | 0.5% | 58.5% | 0.0% | 41.0% | 100.0% | 422 | 1,027 | 1,200 |
| **Total** | 0.1% | 2.4% | 11.3% | 28.0% | 58.3% | 99.9% | 177,009 | 165,439 | 269,209 |

## Production BPE Token Counts

| Language | Prose | Literal | String | Identifier | Syntax | Code | Total |
|---|---|---|---|---|---|---|---|
| Python | 1.5% | 1.6% | 24.7% | 33.9% | 38.3% | 98.5% | 129,835 |
| .ts | 0.3% | 1.5% | 15.6% | 32.4% | 50.1% | 99.7% | 51,446 |
| JSON | 0.0% | 6.5% | 54.9% | 0.0% | 38.5% | 100.0% | 18,641 |
| TOML | 2.9% | 0.6% | 65.1% | 16.9% | 14.6% | 97.1% | 2,868 |
| YAML | 0.0% | 0.2% | 86.3% | 0.0% | 13.6% | 100.0% | 1,259 |
| Markdown | 100.0% | — | — | — | — | 0.0% | 808 |
| .just | — | — | — | — | — | — | 532 |
| **Total** | 1.5% | 2.0% | 26.1% | 30.0% | 40.8% | 98.5% | 205,389 |

### Left out files

- `docs/assets/og.png` — binary
