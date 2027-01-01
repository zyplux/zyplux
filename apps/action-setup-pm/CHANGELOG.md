# zyplux-setup-pm

## 1.2.1

### Patch Changes

- Expose the setup planner as a public Python module.

## 1.2.0

### Minor Changes

- Allow callers to select pnpm, uv, or both toolchains while preserving locked dependency installation.

## 1.1.0

### Minor Changes

- Add optional workspace dependency installation to the shared cached package-manager setup. Require dependency installation in the CI quality gate.

## 1.0.2

### Patch Changes

- Clarify that publication jobs populate shared main-branch dependency caches, while release planning uses only the publisher runtime.

## 1.0.1

### Patch Changes

- Document native pnpm preparation for the action's reviewed versions and release notes.

- Publish the action from `zyplux/zyplux/apps/action-setup-pm@setup-pm-v1` with its metadata and implementation in one directory.

## 1.0.0

### Major Changes

- Set up and cache pinned pnpm and uv toolchains for dual workspaces. Publish reviewed changelogs with versioned action releases and a compatible `v1` tag.
