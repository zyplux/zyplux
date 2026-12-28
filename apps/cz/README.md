# @zyplux/cz

Repository helpers, exposed as the `cz` CLI: PRs, workspace maintenance, reports and file chunking. Requires [Node](https://nodejs.org) 26 and [pnpm](https://pnpm.io).

## Install

Run on demand:

```bash
pnpx @zyplux/cz <command>
```

Or install globally for the `cz` command:

```bash
pnpm add -g @zyplux/cz
cz <command>
```

## Usage

```bash
cz push-branch [--ready [--flip]]       Push the current branch and open or advance its PR.
cz clone-reference-repo <repo> [ref]    Shallow-clone a reference repo into reference_clones/.
cz deps-catalog [--dir DIR] [--out FILE] Resolve every dependency across the repos to its source repo; write catalog.json.
cz clean [--dry-run] [--exclude DIR...] Remove gitignored build artifacts/caches from this repo, or every repo under the cwd.
cz lint-mermaid                       Check Mermaid diagrams in tracked and unignored Markdown under the current Git directory.
cz upgrade [--interactive] [PACKAGE...] Upgrade the pinned toolchain, workspace dependencies, and project skills.
cz workspace-graph [PATH]              Write WORKSPACE_GRAPH.md for pnpm and uv workspaces.
cz chunk-files [FILE_LIST|-] [--json]   Balance files into word-count chunks; isolate large files.
```

`just pr` uses `cz push-branch --ready` to push the branch and mark a draft PR ready. Use `just pr --flip` to convert an existing ready PR to draft before pushing and mark it ready again afterward.

## Vitest coverage

Import `loadCoverageFiles` from `@zyplux/cz/coverage-files` and set `test.coverage.include` to `await loadCoverageFiles(import.meta.dirname)` in the root Vitest config. Cerberus selects TypeScript sources with `needs_tests`, including untested files. Declaration files have no executable code.

## Repository reports

The workspace graph and stats use Cerberus's `source_oracle` classifications. Graph nodes combine pnpm and uv membership, group by category and exclude test workspaces. TypeScript imports distinguish type-only edges; frequently imported foundations are listed separately.

Run `uv run clipy stats` for code metrics.

Stats read tracked working-tree files, leaving the index untouched. Stage new files to include them. Lockfiles, the report itself and binary files stay outside the tables. Production tables follow the oracle; the first o200k tokenizer use may download its encoding.

`chunk-files` reads newline-delimited paths from a file or stdin (`-`). Use `--chunks N` or `--target-words N`; `--isolate-min-words N` gives large files their own chunk. Defaults are 3,500 target words and a 2,500-word isolation threshold.

## License

MIT
