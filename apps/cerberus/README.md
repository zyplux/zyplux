# cerberus

The repository guard and shared source classifier. Verifies invariants for zyplux repository checkouts — CI workflow structure, justfile and dependency conventions, CODEOWNERS, and release-version bumps.

## Requirements

- [`uv`](https://docs.astral.sh/uv/) and Python 3.14

The `justfile` bite shells out to `just`, which ships with the package (via [`rust-just`](https://pypi.org/project/rust-just/)) — no separate install. The `jscpd` and `fallow` bites run their tools via `pnpx` at exact versions pinned in [`pnpm_policy.py`](src/cerberus/shared/external_tools/pnpm_policy.py), so every cerberus release measures with the same tools everywhere; `pnpm` must be on PATH.

Source checks use tracked and unignored files: TypeScript checks require `.ts`, `.tsx`, `.mts` or `.cts` files, and Python checks require `.py` or `.pyi` files. Executable TypeScript tool configuration counts as source. Manifests used only to install tooling do not require application lint, typecheck or test steps. Ruff, Knip, Pyrefly and pytest configuration stays optional without source; supplied configuration must satisfy the same invariants. Package metadata, dependency, CI and Markdown checks still apply.

Every repository with a package manifest runs `pnpm run lint:workflows` in CI and its local lint recipe, including configuration-only repositories. The script runs actionlint with locked ShellCheck and Pyflakes integrations.

Local installation runs `uv sync --all-packages --all-groups` so developers can update the lockfile. Local checks finish with `uv run cerberus --fix`. Use `uv run cerberus --smoke --fix` for early validation.

CI uses one unquoted command with literal arguments per `run` step. Shared setup runs `uv sync --locked --all-packages --all-groups`. Run Python tools with `uv run --locked` and Prettier with `pnpm exec prettier --check`. Finish validation with `uv run --locked cerberus` after tests generate coverage.

The `pre_commit` bite requires pnpm workspaces to install Lefthook through the catalog and the root `prepare` script (`test ! -e .git || lefthook install`). Define piped pre-commit jobs in `lefthook.yml`. Keep Git’s default hook directory and let Lefthook own the pre-commit hook. Cerberus checks the Git settings of the checkout where it runs.

Start the piped jobs with `uv run --no-sync cerberus pre-commit` to launch the installed hook without changing the developer’s environment. By default Cerberus selects checks by file type on a temporary copy of the staged files. Prettier reuses the local pnpm installation.

When fast checks need Ruff or Rumdl, Cerberus runs `uv sync --offline --locked --all-packages --all-groups` once in the temporary checkout and invokes the tools directly from its virtual environment. Full validation always uses this sync. Run `just i` after dependency changes to populate the cache.

Set `pre_commit.matches_ci = true` in `cerberus.toml` to run `pnpm run check:ci` in both pre-commit and CI. Define the checks in the root `package.json` script, joined with `&&` so a failure stops validation. Use a single Lefthook job. In the CI job, follow checkout and shared setup with only `pnpm run check:ci`. Keep workflow and job defaults and environment overrides unset. The validation step can supply `GH_TOKEN` from `github.token`.

Full validation gives the staged files an independent Git index, local release tags and the original remote. It installs dependencies offline from the staged lockfiles with pnpm lifecycle scripts disabled. Keep dependencies cached and any required GitHub credentials available locally.

Run hooks only in trusted checkouts. Workspace builds and staged package scripts execute locally.

Tooling-only repositories carry a Python tooling manifest and run Rumdl for Markdown. Prettier is required only when TypeScript source is present.

Release targets record their content fingerprints in `airlock_targets.toml`. The `release_surface_version_bump` bite implements the version-bump policy, including repairs to unpublished versions and `GITHUB_BASE_REF` comparisons. Package fingerprints exclude npm `devDependencies` and Python `[dependency-groups]`; changed built output, runtime or peer dependencies and Python extras still require a bump. The `release_readiness` bite validates consumed change intents, synchronized Python versions, current release notes and content fingerprints. Both checks reuse release helpers from the `zyplux-airlock` Python dependency.

The bump bite reads local Git tags by default. Keep the checkout's tags and target branch current. Set `[release_surface_version_bump].published_version_source` to `"github_releases"` if stable version tags can exist before release finalization. This mode reads finalized releases using `gh auth login` locally or `GH_TOKEN` in CI, and uses the matching Git tags to read fingerprints.

Dependency freshness and tool-pin freshness share Airlock's registry client for npm, PyPI and GHCR. Tool-pin lookups select stable npm versions within the `latest` release line that satisfy the configured minimum release age. Lookup failures produce error findings.

Named target tables derive their tag prefix as `<name>-v`; optional `release_tag` overrides the base name. Package names come from the referenced manifest, with optional `package_name` overrides. JSON and TOML manifests default to npm and PyPI publication respectively. Action targets use `kind = "action"` in the checked-out repository. Action fingerprints cover their manifest directory by default; `includes` selects other source paths. The version baseline uses full stable versions matching the target's tag prefix.

## Repository reports

Enable either report in `cerberus.toml`. Both are off by default.

- `pre_commit.stage_workspace_graph = true` generates `WORKSPACE_GRAPH.md` with the locally installed `@zyplux/cz` 1.3.0 or later.
- `pre_commit.stage_stats = true` generates `line_and_token_stats.md`, including the updated graph when enabled.

Both reports use the staged checkout. Fast mode generates them after validation. Full CI mode generates them first because CI commands can rewrite files. Cerberus stages the reports together only after all checks pass.

`uv run cerberus stats [PATH] [--out FILE] [--title TITLE]` writes line, syntax tree and token counts to `line_and_token_stats.md` in the selected directory. The source oracle groups code into production, infrastructure and tests.

The report measures the full Git index, including unchanged files, using the staged `cerberus.toml`. Unstaged edits and untracked files do not affect the counts. Symbolic links, lockfiles, binary files and the report itself are excluded from totals. The command leaves the index unchanged. The first run may download the `o200k_base` tokenizer data.

## Lint a repo

```sh
uv run cerberus            # lint the current directory
uv run cerberus PATH       # lint a checkout at PATH
```

Runs every enabled bite, reports its elapsed time in milliseconds, and exits non-zero on any failure or error. Run `cerberus list` to see every bite, its scope, and whether it runs in smoke mode.

Run `uv run cerberus --smoke` after dependency installation. Bites run in smoke mode by default. Worker import validation needs generated build output, and Fallow uses coverage from tests, so those bites run in the full gate after tests.

| Option           | Description                                                       |
| ---------------- | ----------------------------------------------------------------- |
| `--check NAME`   | Limit to named bite(s); repeatable                                |
| `--config PATH`  | Overlay file applied in place of the repo root `cerberus.toml`    |
| `--fix`          | Auto-fix fixable problems (e.g. trailing whitespace)              |
| `--smoke`        | Run bites that can run after installation; cannot be combined with `--check` |
| `--verbose`/`-v` | Itemize what each bite measured (clones, dead-code issues)        |

A repo switches a bite off with `off = true` in that bite's `cerberus.toml` table (see Config below); naming an off bite with `--check` still runs it.

## Run one bite from Python

Use `from cerberus import list_bites, run_bite`. `list_bites()` returns IDs in execution order. `run_bite("justfile", Path("checkout"))` runs that rule directly with the repository configuration and returns a `models.CheckResult`. An unknown ID raises `KeyError`. Pass a `Repository` to share cached reads across calls on the same checkout.

## Source layout

`from cerberus import models` exposes the [public models](src/cerberus/models/__init__.py) shared by checks, commands and tests. They are `Repo`, `Scope`, `Status`, `Finding` and `CheckResult`.

[cli.py](src/cerberus/cli.py) registers one [command](src/cerberus/commands/) per `*_command.py` file. Each [bite](src/cerberus/bites/) defines one rule in a `*_bite.py` file. The [registry](src/cerberus/bites/registry/) lists the rules in execution order.

Keep helpers with the command or category of bites that uses them. [shared/](src/cerberus/shared/) is for code reused across multiple contexts. It imports neither commands nor bites. [Repository](src/cerberus/shared/repository/) handles files and Git history. [GitHub Actions](src/cerberus/shared/github_actions/) discovers workflow files and reads their jobs and steps.

## Bites

| ID                             | Scope       | Verifies                                                                            |
| ------------------------------ | ----------- | ----------------------------------------------------------------------------------- |
| `cerberus_schema` | content | Repository configuration matches the schema; always runs before loading overrides |
| `source_oracle`             | content     | Category globs and shared policies enforce unambiguous classification and allowed nesting |
| `justfile`                     | content     | Recipe names, aliases, ordered `check` dependencies and body calls, local cerberus run, wrapped tool calls, no trailing whitespace |
| `ci_workflow_gate`             | content     | `ci.yml` exists, exposes a `ci` check, runs on PRs (push to `main` recommended)      |
| `ci_check_sequence`            | content     | `ci.yml` skips drafts, cancels superseded runs and uses shared setup before canonical checks             |
| `workflow_toolchain_only`      | content     | Workflows use shared package-manager setup and install no extra tools              |
| `pyrefly`                      | content     | All code, tests included, type-checks under strict pyrefly with no relaxations       |
| `ruff`                         | content     | ruff runs standalone in preview with `select = ["ALL"]`; relaxations stay sanctioned |
| `line_length`                  | content     | ruff `line-length` and prettier `printWidth` both match the configured width (120)   |
| `rumdl`                        | content     | `.rumdl.toml` carries the org-canonical rule config (per-repo `exclude` allowed)    |
| `knip`                         | content     | knip config is standalone, never inline in `package.json`; `knip.prod.json` runs the entry-exports pass and exempts exactly the repo's published npm targets |
| `vitest`                       | content     | TypeScript tests use Vitest |
| `tsc`                          | content     | TypeScript typecheck runs via project references (`tsc -b`) |
| `catalog_pinned_deps`          | content     | Every workspace `package.json` dependency pins via `catalog:` or `workspace:`        |
| `vitest_coverage` | content | Root Vitest coverage thresholds meet the configured floor |
| `consistent_package_export_entries` | content | Workspace packages use index roots or named modules, with matching source/publication keys; application router roots match their TanStack Vite entry |
| `explicit_module_side_effects` | content | Library packages declare `false` or module patterns that preserve detected initialization in source and published modules |
| `consistent_workspace_project_references` | content | Workspace TypeScript projects reference their compiled dependencies once |
| `no_worker_filesystem_imports` | content | First-party Worker runtime imports avoid filesystem builtins |
| `pnpm_release_age` | content | pnpm waits one day before installing new third-party releases; only `@zyplux/*` packages may be exempt |
| `unique_test_ids`             | content     | Test file IDs are unique across languages and case IDs match their files               |
| `story_tests_lockstep_py`      | content     | Python story criteria have a matching, title-matched pytest test          |
| `story_tests_lockstep_ts`      | content     | Each TypeScript story directory pairs numeric or prefixed criterion IDs with tests          |
| `cli_py_test_seam`             | content     | Tests and helpers use public interfaces of CLI apps              |
| `lib_py_test_seam`             | content     | Tests and helpers use public interfaces of libraries                                |
| `release_readiness` | content | Change intents are consumed, Python versions match, release notes exist and fingerprints match current contents |
| `release_surface_version_bump` | git-history | A published target's version is bumped by exactly one step whenever its release contents change |
| `codeowners_coverage`          | content     | `CODEOWNERS` present and covers `/.github/`                                          |
| `pytest` | content | pytest configuration enforces a coverage floor of at least 90% |
| `jscpd`                        | content     | Copy-paste duplication per language stays under the configured jscpd threshold      |
| `fallow`                       | content     | fallow finds no unused code, circular imports, or functions above its complexity thresholds |
| `zyplux_deps_latest`           | content     | Every `@zyplux/*` npm package, `zyplux-*` PyPI distribution, and `ghcr.io/zyplux` image is used at its latest release |
| `tool_pins_latest`             | content     | Npm tool pins are the newest stable releases eligible under pnpm's one-day quarantine |

## Justfile recipes

[`baseline.just`](src/cerberus/baseline.just) is the starting template. Cerberus checks names, aliases, ordered gate steps and their actual tool calls, managed-tool runners, cleanup, and whitespace. Required calls run as standalone foreground commands that preserve failures; local shell helpers start with `set -euo pipefail` and contain no other `set` commands. Local Cerberus commands start with `uv run cerberus`. The test recipe may guard runners by their workspace manifests and accept pytest's empty-suite exit code. Application recipes may add parameters, modules, and commands; `--fix` removes trailing whitespace.

## CI draft policy

The `ci` job uses `if: github.event_name != 'pull_request' || !github.event.pull_request.draft`, optionally wrapped in `${{ }}`. Pull-request activity types include `opened`, `synchronize`, `reopened` and `ready_for_review`. The guarded job’s concurrency uses `group: ci-${{ github.ref }}` and `cancel-in-progress: true`. Ready PRs and non-PR events run the complete canonical sequence; jobs have no prerequisites or failure tolerance, and individual checks are unconditional.

## Fallow inputs

`fallow.entry` registers exact repository files loaded by framework or runtime conventions that Fallow cannot infer. Every declared file must exist. CRAP is enabled by default. Run tests before Cerberus to refresh the required coverage report at `fallow.health.coverage` (default `coverage/coverage-final.json`). Combine separate test suites into one report per repository.

`fallow.health.crapCoverage` controls how [Fallow](https://fallow.tools/docs/cli/health/) treats functions missing from the report. Cerberus defaults to `"measured"`, so only functions matched to coverage data can trigger CRAP findings. Set `"estimate"` to allow estimated CRAP findings for unmatched functions. Both modes check cyclomatic and cognitive complexity.

`[fallow.rules]` accepts [Fallow rule names](https://fallow.tools/docs/configuration/rules/). Set `high-crap-score = "off"` to disable CRAP and its coverage-file requirement while retaining dead-code and source complexity checks. Other rules can be disabled individually. Cerberus uses `--fail-on-findings` to enforce Fallow's warning and error gates.

## Config

Every default lives in [`cerberus.toml`](src/cerberus/cerberus.toml), under its bite's table (`[source_oracle]`, `[justfile]`, `[pytest]`, …). The bundled file is the single home of the defaults; missing required keys are errors. A repo adjusts them with a root `cerberus.toml`, overlaid key by key. An explicit `--config PATH` stands in for that repository file. Lists replace the corresponding default list.

The mandatory `cerberus_schema` bite validates repository overrides against the [configuration schema](src/cerberus/shared/cerberus_config/config_schema.py) before other bites run. Unknown settings, invalid types and malformed TOML produce failure findings. It has no configuration table and cannot be disabled.

Configurable bite tables also take a common `off` key, handled by the runner: `off = true` removes the bite from the run entirely — no output line — and an overlay's `off = false` re-enables a bite the bundled defaults ship off. `tool_pins_latest` ships off for exactly that reason: only the repo carrying the pin source can act on it, and that repo's overlay switches it on.

### Shared source classification

`source_oracle` is the single classifier used by repository checks and reports. Each category defines `roots`, `needs_tests` and `allowed_child_types` in the bundled defaults:

| Category | Purpose | Needs tests | Allowed child categories |
| --- | --- | --- | --- |
| `prod` | Shipped applications and libraries | Yes | demo, test, docs, artifacts |
| `infra` | Repository, CI and deployment code | Yes | docs, artifacts |
| `demo` | Examples and demonstrations | No | docs, artifacts |
| `test` | Tests, fixtures and coverage reporting | No | docs, artifacts |
| `docs` | Documentation, including embedded executable code | No | artifacts |
| `artifacts` | Generated records: root `.changeset/`, lockfiles and `CHANGELOG.md` | No | None |

Consumer overlays replace category globs; policies remain shared. For example:

```toml
[source_oracle.types.prod]
roots = ["apps/*", "packages/*", "src", "tools/*"]

[source_oracle.types.demo]
roots = ["demo", "examples", "infra/demo"]
```

Root globs are repository-relative paths. Deeper matches win; equally deep matches use the most literal pattern. Equally specific conflicting categories fail. `allowed_child_types` names the categories permitted **inside** a category. Same-category nesting is implicit; the table lists permitted direct category changes. Artifacts roots are terminal. README files and docs directories are documentation, except within root `.changeset/`, whose contents remain artifacts. Unmatched paths are infra. Colocated tests retain their enclosing category and have an independent `is_test` flag, derived from `[source_oracle].test_files`.

Existing test-presence checks use `needs_tests`. Repositories configure test discovery, runners and coverage. `[source_oracle].test_exempt_files` records explicit repository policy exceptions. Linting and strict typechecking cover every category.

Knip uses prod classification and registered TypeScript workspaces; `uv run cerberus --check knip --fix` regenerates `ignoreWorkspaces`. Pyrefly requires `min-severity = "warn"`; `extends` and command-line severity overrides are rejected.

Python callers use `load_source_oracle(repo_root).classify(relative_path)` from `cerberus`; the result contains `kind`, `root`, `is_test` and `needs_tests`. Classification is pure; callers discover files.

`zyplux_deps_latest` queries npm, PyPI, and GHCR at lint time; a failed lookup is reported as an error, never a silent pass. It has no `--fix` — run `just upgrade` to catch up.

`tool_pins_latest` requires the newest stable jscpd/fallow versions eligible under pnpm's one-day release quarantine. It runs only in the repo carrying `pnpm_policy.py`; consumers receive updated pins through Cerberus releases.

## Package and source checks

Python test checks cover every test and helper classified by the source oracle, including imports under `TYPE_CHECKING`. Tests can use the package root, CLI entry modules and submodules declared in a parent module’s literal `__all__`. Without `__all__`, only names defined in the module itself are public. Imported names require an explicit export.

TypeScript seam checks use ESLint's resolved imports. Focused export, ownership and reference checks enforce package policies.

Worker traversal covers first-party static imports and literal dynamic imports. Normal output summarizes static coverage limits; `--verbose` lists computed imports, third-party modules, and framework-provided entries that require production bundle validation.

Side-effect detection checks registration and initialization in workspace source modules against package-relative `sideEffects` paths. Packages publishing compiled files use patterns that also cover their compiled modules. The check cannot prove an arbitrary dependency graph pure.

Vitest coverage resolves exported literal objects and local constants, including `defineConfig` and its direct-return callbacks, without executing configuration code. Every metric meets the configured floor, and collection is enabled through `test.coverage.enabled: true` or the root test script's coverage flag.

## Story tests

Test files start with a repo-wide ID made of a number and up to two optional lowercase letters. For example, use `2_subject_test.py` for Python and `a2-subject.test.ts` for TypeScript. Both bare and prefixed IDs share the same namespace. Start a pytest function with `test_2_1_` or a Vitest title with `a2.1` to identify its case.

Use a literal case ID in each Vitest title. Table-driven cases can format one part of the ID from a literal row or the row index.

A story test starts with `# @story` in Python or `// @story` in TypeScript. Keep the story document beside its test, link the Markdown title to the test file, and use the same case IDs in the criterion headings.
