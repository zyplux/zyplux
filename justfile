# BASELINE
set shell := ["bash", "-euo", "pipefail", "-c"]

alias i := install
alias k := knip
alias tc := typecheck
alias l := lint
alias t := test
alias c := check
alias cs := check-smoke
alias u := upgrade
alias ui := upgrade-interactive
alias p := push
alias pr := push-ready

# List available recipes.
default:
    @just --list

# Install both workspaces: pnpm + uv.
install:
    pnpm install
    uv sync --all-packages --all-groups

# Report unused files, deps, and exports: knip (JS workspace, default + prod pass) + vulture (Python).
knip:
    pnpm run knip
    pnpm run knip --config knip.prod.json
    uv run vulture

# Type-check both workspaces: tsc for .ts, pyrefly for .py.
typecheck:
    pnpm run typecheck

# Lint and format both workspaces with autofix.
lint:
    pnpm run lint

# Format both workspaces.
format:
    pnpm run format

# Run available JavaScript tests, then Python tests; pytest exit code 5 means no tests were collected.
test:
    test -f package.json || test -f pyproject.toml
    if test -f package.json; then pnpm run test; fi
    if test -f pyproject.toml; then uv run pytest || test "$?" -eq 5; fi

# Run Cerberus bites that can run after installation.
cerberus-smoke:
    uv run cerberus --smoke --fix

# Verify org invariants with cerberus, over the coverage report `test` regenerates.
cerberus:
    uv run cerberus --fix

# Full gate across both workspaces: install, cerberus-smoke, knip, typecheck, lint, test, cerberus — autofix throughout.
check: install cerberus-smoke knip typecheck lint test cerberus

# Local gate for iterating without running the test suite.
check-smoke: install cerberus-smoke knip typecheck lint

# Upgrade the pinned toolchain plus JavaScript and Python workspace dependencies through cz.
upgrade *args='':
    pnpm run --silent cz upgrade {{ args }}

# Interactively select toolchain and JavaScript upgrades; Python upgrades remain non-interactive.
upgrade-interactive:
    @pnpm run --silent cz upgrade --interactive

# Push the current branch and open a draft PR (-r/--ready marks it ready and enables auto-merge).
push *flags:
    pnpm run cz push-branch {{ flags }}

# Push the current branch and mark its PR ready, enabling auto-merge. Pass --flip to reset it to draft before pushing.
push-ready *flags: (push "--ready" flags)

# Remove gitignored build artifacts and caches from all workspaces.
clean *flags:
    pnpm run cz clean {{ flags }}

# CUSTOM

alias d := dump-rules

# Prepare release metadata, the workspace graph and code statistics.
fingerprint:
    pnpm run --silent cz workspace-graph
    uv run clipy stats
    pnpm release:prepare

# Write tracked code statistics for a directory.
stats dir='.' *args='':
    uv run clipy stats {{ quote(join(invocation_directory(), dir)) }} {{ args }}

# Write the workspace dependency diagram.
dep-graph:
    pnpm run --silent cz workspace-graph

# Shallow-clone a reference repo into reference_clones/ (optional branch or tag).
clone repo ref="":
    pnpm run cz clone-reference-repo {{ repo }} {{ ref }}

# Dump the fully-resolved ESLint config (all rules) to packages/eslint-config/rules.json.
dump-rules:
    pnpm run --filter @zyplux/eslint-config dump-rules

# Apply totchef's own dogfood recipe to this machine.
totchef:
    uv run totchef up --recipe apps/totchef/examples/totchef_recipe.toml

# Install the skills recorded in skills-lock.json.
install-skills:
    pnpm run skills:install
