# zyplux-airlock

## 2.2.11

### Patch Changes

- Report release errors consistently from the Typer app and allow callers to control polling delays per invocation.

## 2.2.10

### Patch Changes

- Update Python runtime dependencies and their minimum versions.

## 2.2.9

### Patch Changes

- Ignore ordinary JavaScript comments in npm fingerprints while preserving directives and TypeScript declarations.

- Ignore ordinary Python comments when fingerprinting wheels and source distributions.

## 2.2.8

### Patch Changes

- Retry GHCR manifest lookups for the exact pushed digest before publishing a container release.

## 2.2.7

### Patch Changes

- Read package publication status in one registry lookup, parse dependency lockfiles with LibYAML when available, and reuse TypeScript path aliases during Worker checks.

- Build npm packages through Airlock, expose local packing, and validate the assembled archive.

## 2.2.6

### Patch Changes

- Raise the minimum versions of HTTP, metadata, configuration and CLI dependencies.

## 2.2.5

### Patch Changes

- Require Typer 0.29.2 or later for the CLI.

## 2.2.4

### Patch Changes

- Update the minimum versions of runtime dependencies.

## 2.2.3

### Patch Changes

- Refresh supported dependency versions.

## 2.2.2

### Patch Changes

- Ignore npm development dependencies and JSON whitespace in release fingerprints while preserving runtime metadata and built-output checks.

- Ignore Python development dependency groups and TOML formatting in release fingerprints while preserving runtime dependencies, extras and build requirements.

## 2.2.1

### Patch Changes

- Keep preparation records scoped to pending release edits, preserving unrelated metadata and published history during replay.

- Refresh runtime dependency requirements to the updated workspace versions.

## 2.2.0

### Minor Changes

- Use airlock_targets.toml with parsed package manifests, inferred npm and PyPI kinds, optional package_name and release_tag overrides, dependency target references and configurable fingerprints that omit Markdown by default.

- Consolidate repeated release preparation into one pending release and restore release metadata after preparation failures.

### Patch Changes

- Fingerprint Action code and the major/minor version of a configured sync_minor_from target independently of runtime patches and shared lockfiles. Use the shared cached package-manager setup for release planning and publication, and publish Action releases in the checked-out repository.

- Allow release preparation to replay after formatting the intent ledger.

## 2.1.1

### Patch Changes

- Reuse GitHub login for private package registry lookups during release preparation while preserving configured pnpm credentials.

## 2.1.0

### Minor Changes

- Use Dockerfile-adjacent ignore files consistently for container builds and build-input fingerprints. Include all admitted context files, including Git-ignored inputs, and identify selected paths on fingerprint mismatches. Regenerate container fingerprints after upgrading.

- Require container ignore files to exclude `.git` so fingerprints remain stable across commits and checkouts.

## 2.0.0

### Major Changes

- Publish Airlock as the `zyplux-airlock` Python distribution. Cerberus reuses its manifest and registry helpers, and the Airlock action runs its own locked implementation. Remove the `@zyplux/airlock` npm dependency from consumers and use `uv run airlock` for local release commands; select `action-airlock-v2` for the Python action.

- Use `prepare`, `plan` and `publish` for releases. Cerberus reports release readiness through its `release_readiness` bite. Preparation records release-content fingerprints for every target. Publication runs one target per batch, and planning installs only the Python publisher runtime. Cerberus owns version-bump enforcement.

- Record release fingerprints in `airlock-targets.toml`: normalized npm/Python archives, Action source directories and container build inputs filtered by build ignore rules. Verify fingerprints during checks and publication.

- Share npm, PyPI and GHCR metadata lookups with Cerberus, including credential discovery and minimum-age npm version selection.

## 1.1.1

### Patch Changes

- Reuse the existing GitHub CLI login for private npm and container registry reads when explicit credentials are absent; preserve CI token precedence and report access failures.

## 1.1.0

### Minor Changes

- Publish GHCR targets from declared Dockerfiles and build contexts, add OCI version and revision labels, and attach release.json manifests containing the version and digest-pinned image.

### Patch Changes

- Pack each npm target once in its publication job, inspect packing hooks' final manifest, wait for retained workspace dependency versions and tarballs, and upload the inspected archive. Packing failures leave unrelated releases running.

- Publish each npm package in its own job so a failed package does not block other releases or their GitHub changelog entries.

## 1.0.0

### Major Changes

- Enforce release-surface version bumps through a shared CLI check with structured findings for Cerberus and direct use.

- Prepare reviewed versions and changelogs with native pnpm and publish npm packages in dependency order with workspace validation and registry availability checks.

- Plan isolated publication batches with separate environments through the Airlock CLI and GitHub Action, including cached workspace setup, custom container artifacts and image-only builders. Finalized container releases require their versioned image and declared assets.

- Configure named targets in `airlock-targets.toml` with a shared package scope, optional label overrides and derived versioned and major tags.

- Resume partial PyPI releases through uv and require both a wheel and source archive before marking publication complete.
