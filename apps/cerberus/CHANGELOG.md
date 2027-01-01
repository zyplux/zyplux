# zyplux-cerberus

## 0.31.0

### Minor Changes

- Set `pre_commit.stage_stats = true` to generate code statistics before full validation. The hook stages the report only after checks pass.

- Use `uv sync --all-packages --all-groups` for local installation and finish `just check` with `uv run cerberus --fix`. Run CI Python checks with `uv run --locked` and finish with `uv run --locked cerberus` after tests. Remove any `ci_cerberus_step` settings. The `ci_check_sequence` bite now checks the final command.

- Run `uv run --no-sync cerberus pre-commit` from Lefthook to check staged files. Ruff and Rumdl share an isolated environment installed offline from the staged lockfile. Run `just i` after dependency changes to populate the cache.

- Set `pre_commit.stage_workspace_graph = true` to generate and stage `WORKSPACE_GRAPH.md` on successful validation. Requires @zyplux/cz 1.3.0 or later.

- Run individual bites through the Python API and check test helpers and type-only imports against public package interfaces.

- Run `cerberus stats` to measure the Git index using the same snapshot rules as pre-commit. The command leaves the index unchanged.

### Patch Changes

- Set `pre_commit.matches_ci = true` to run full validation on the staged checkout. Put all checks in the root `check:ci` package script and run only `pnpm run check:ci` after checkout and setup in CI.

- Update Fallow to 4.2.0 and jscpd to 5.5.0.

## 0.30.0

### Minor Changes

- Install Lefthook through the pnpm catalog and root prepare script, and define piped pre-commit jobs in lefthook.yml. The pre_commit bite checks for competing Git hooks. Set `pre_commit.matches_ci = true` to require the same commands as CI. Update Fallow to 4.0.1 and jscpd to 5.4.4.

- Default Fallow CRAP checks to measured coverage. Set fallow.health.crapCoverage to "estimate" to include estimates for unmatched functions.

## 0.29.7

### Patch Changes

- Run Fallow 3.57.0 and require Airlock 2.2.8 or later.

- Require a version bump for package changes after the target branch adopts a new fingerprint format.

- Forward flags from the baseline `just pr` recipe to CZ, including `--flip` for an explicit draft cycle.

## 0.29.6

### Patch Changes

- Run Fallow 3.56.0.

## 0.29.5

### Patch Changes

- Run Fallow 3.55.0.

- Run every independent bite in smoke mode, including release readiness and dependency freshness checks. Reserve generated Worker import and coverage checks for the full gate.

## 0.29.4

### Patch Changes

- Read package publication status in one registry lookup, parse dependency lockfiles with LibYAML when available, and reuse TypeScript path aliases during Worker checks.

- Report elapsed time in milliseconds for every Cerberus bite.

- Run Fallow 3.54.0 and require Airlock 2.2.6 or later.

- Run fast, independent bites before building and testing with `cerberus --smoke`.

- Build npm packages through Airlock, expose local packing, and validate the assembled archive.

## 0.29.3

### Patch Changes

- Run Fallow 3.52.0 and update Python runtime dependencies.

## 0.29.2

### Patch Changes

- Run Fallow 3.43.2 and require Typer 0.29.2 or later.

## 0.29.1

### Patch Changes

- Verify required lint and typecheck commands inside pnpm scripts.

## 0.29.0

### Minor Changes

- Pair story criteria with tests in suite or domain folders.

- Require GitHub Actions workflow linting in CI and local lint gates, including configuration-only repositories.

- Require unique test IDs across Python and TypeScript, with optional suite letters. Name Python files with _test.py and mark documented test files with @story.

### Patch Changes

- Update Fallow to 3.43.0 and jscpd to 5.4.3.

## 0.28.0

### Minor Changes

- Restrict direct category nesting, classify documentation consistently, and remove the coverage-script path exception.

- Classify root .changeset release records as artifacts rather than infrastructure.

- Classify lockfiles and CHANGELOG.md records as artifacts across source categories.

### Patch Changes

- Update the managed Fallow analyzer to 3.40.0.

## 0.27.5

### Patch Changes

- Avoid version-bump reminders for npm development dependency changes when packaged code and runtime metadata are unchanged.

- Require partially uploaded packages to finish publication before changing their release fingerprint at the same version.

## 0.27.4

### Patch Changes

- Refresh runtime dependency requirements to the updated workspace versions.

## 0.27.3

### Patch Changes

- Run Fallow 3.38.1 for dependency and maintainability analysis.

- Trace generated JavaScript in Worker filesystem checks and report compiled WebAssembly as a bundle-validation boundary.

## 0.27.2

### Patch Changes

- Require CI to skip draft pull requests and run when they become ready, with cancellation of superseded jobs scoped to the guarded ci job. Keep the complete gate mandatory for ready PRs and manual runs, including unconditional checks without failure tolerance. Update consumer ci.yml job guards, pull-request activity types and concurrency before upgrading.

- Run Fallow 3.38.0 for source and coverage analysis.

## 0.27.1

### Patch Changes

- Run Fallow 3.37.0 for source and coverage analysis.

## 0.27.0

### Minor Changes

- Add shared source classification for production, infrastructure, demo, test and docs. Existing test-presence checks respect category testability, and repository helpers use the same classifications.

- Validate repository configuration with a mandatory schema bite before applying overrides. Invalid settings produce normal bite failures with their configuration paths.

### Patch Changes

- Add optional workspace dependency installation to the shared cached package-manager setup. Require dependency installation in the CI quality gate.

- Use airlock_targets.toml with parsed package manifests, inferred npm and PyPI kinds, optional package_name and release_tag overrides, dependency target references and configurable fingerprints that omit Markdown by default.

## 0.26.1

### Patch Changes

- Require Airlock 2.1 for consistent container build-input fingerprints.

- Run Fallow 3.36.0 for source and coverage analysis.

## 0.26.0

### Minor Changes

- Validate prepared release metadata and content fingerprints through `release_readiness`, reusing Airlock's publishing validators. Local gates and CI run this through Cerberus.

- Detect changes to package archives and Action/container inputs against fingerprints in finalized release tags, without downloading published artifacts. Release targets declare fingerprints rather than manual file lists.

- Implement release-surface validation in Cerberus using its own findings and reusing Airlock's manifest and registry helpers. Publishing repositories no longer need an Airlock npm dependency or Node subprocess for this check.

### Patch Changes

- Fetch finalized GitHub release history once for all release targets.

- Reuse Cerberus's cached repository access for release manifests, version files and Git history so targets sharing a baseline file read it once per run.

- Run Fallow 3.35.0 for source and coverage analysis.

- Use Airlock's registry client for dependency and tool-pin freshness, sharing authentication and response validation with release checks while preserving npm's minimum release age.

## 0.25.2

### Patch Changes

- Reuse the existing GitHub CLI login for private npm and container registry reads when explicit credentials are absent; preserve CI token precedence and report access failures.

## 0.25.1

### Patch Changes

- Delegate release-surface validation to the repository-installed Airlock CLI; publishing repositories must install `@zyplux/airlock` as a root development dependency.

- Require the newest stable tool versions eligible under pnpm's 24-hour release quarantine, keeping freshness checks consistent with installation policy.

- Require the shared package-manager action at `zyplux/zyplux/apps/action-setup-pm`.

- Read version-bump and publication targets from `airlock-targets.toml`; migrate to named target tables with a top-level `scope` before upgrading.

## 0.25.0

### Minor Changes

- Require version bumps when a GitHub Action's release surface changes, using its published GitHub releases as the baseline.

## 0.24.0

### Minor Changes

- Require checkout and the shared setup-pm action before checks in the unconditional CI job, and reject standalone toolchain setup actions in workflows.

## 0.23.2

### Patch Changes

- Allow repairs to unpublished release versions while preventing version regressions and changes to published versions without a bump.
- Require pnpm/setup@v3 for pnpm setup and recognize its frozen installs in the CI check sequence.
- Run duplication checks with jscpd 5.4.2.

## 0.23.1

### Patch Changes

- Verify pnpm lockfiles and avoid requiring approval for Copilot workflow runs.
