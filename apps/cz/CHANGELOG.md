# @zyplux/cz

## 1.3.0

### Minor Changes

- Use `cz workspace-graph --source-snapshot FILE` to generate a dependency graph from Cerberus classifications in a directory without Git metadata.

## 1.2.0

### Minor Changes

- Use loadCoverageFiles from @zyplux/cz/coverage-files to include all TypeScript sources marked needs_tests by the Cerberus source oracle in Vitest coverage.

### Patch Changes

- Validate diagrams with Mermaid 13.

## 1.1.1

### Patch Changes

- Keep ready pull requests ready during pushes. Use `--flip` with `--ready` to cycle through draft before pushing.

- Updated dependencies:
  - @zyplux/util@0.9.6

## 1.1.0

### Minor Changes

- Update project skills during upgrades in workspaces with a Skills CLI dependency and a skills lockfile.

### Patch Changes

- Build and validate release archives through Airlock.

- Updated dependencies:
  - @zyplux/util@0.9.5

## 1.0.2

### Patch Changes

- Update the Optique CLI parser to 1.4.

## 1.0.1

### Patch Changes

- Update the Optique CLI parser to 1.3.7.

## 1.0.0

### Major Changes

- Remove the stats command; invoke uv run clipy stats directly and workspace-graph explicitly.

## 0.16.2

### Patch Changes

- Exclude demo code and development dependencies from workspace graphs while retaining runtime, optional and peer dependencies.

## 0.16.1

### Patch Changes

- Refresh packaged dependency metadata for the updated workspace toolchain.

- Updated dependencies:
  - @zyplux/util@0.9.4

## 0.16.0

### Minor Changes

- Add workspace dependency diagrams, balanced file chunking and repository statistics through Clipy.

## 0.15.0

### Minor Changes

- Use the standalone `@zyplux/airlock` CLI for release commands: replace `cz <release-command>` with `airlock <release-command>`.

## 0.14.1

### Patch Changes

- Wait for newly published GitHub Actions to appear in GitHub's release list before advancing their major tags, avoiding failed publications caused by briefly stale API responses.

## 0.14.0

### Minor Changes

- Publish GitHub Actions through prepared Changesets releases, and keep major tags on the newest compatible published version with retry-safe updates.

## 0.13.0

### Minor Changes

- Publish npm artifacts with pnpm’s native publisher so trusted publishing uses the pinned toolchain.

- Prepare reviewed changelogs with Changesets and publish each target's notes on its GitHub release. Share release preparation, validation and JSON metadata through CZ, including Python version synchronization.

### Patch Changes

- Check npm package metadata for unpublished versions when selecting and publishing releases.
- Updated dependencies
  - @zyplux/util@0.9.3

## 0.12.0

### Minor Changes

- Publish pending package versions automatically on pushes to main, with per-target retries for missing artifacts and GitHub releases.
