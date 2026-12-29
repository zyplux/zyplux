# 43. [Pre-commit validation](43_pre_commit_test.py)

## 43.1 Deriving validation commands

### 43.1.1 opted in repositories run the same checks before commit and in CI

**Feature.** A configuration change must pass the same checks before commit and in CI. The CI job defines their order and arguments.

**Test.** Accept a single shared hook with a valid CI job. Reject missing setup, skipped checks, extra jobs and steps that cannot run locally as written.

## 43.2 Standard installation

### 43.2.1 repositories install Lefthook and can keep fast checks

**Feature.** A normal pnpm install sets up the same hook manager in every workspace. Repositories with slow CI suites can check only the staged files.

**Test.** Accept piped checks without a CI workflow. Reject missing installation settings, competing hook files and empty or parallel hooks.

### 43.2.2 Git uses the Lefthook pre-commit hook

**Feature.** A valid Lefthook configuration is ineffective if Git looks elsewhere or another executable takes over the hook.

**Test.** Initialise a repository and verify that Cerberus accepts the Lefthook entry point, then rejects a replacement executable, a custom hooks directory and disabled hooks.

## 43.3 Checking staged changes

### 43.3.1 Full checks follow staged CI and stop on failure

**Feature.** Checks must use staged workspace code and leave the developer’s Git checkout intact. Only the CI validation job should run before committing, and a failed check must block the commit immediately.

**Test.** Stage a workflow with three checks and a separate publication job. Change the working copy of the workflow and a document. Verify the checks see the staged document, preserve arguments and order, retain the GitHub origin and release tags, install locked dependencies offline in the snapshot, initialise a nested Git repository, stop on failure, skip publication and clean up the temporary snapshot.

### 43.3.2 Fast checks only run for staged file types

**Feature.** A documentation edit should run only relevant formatters, even when the developer has other work in progress.

**Test.** Stage a Markdown file with a space in its name, edit it again and leave a Python file unstaged. Verify rumdl checks the staged Markdown and Prettier runs only in the variant with TypeScript source.

### 43.3.3 Invalid staged CI blocks the commit before checks start

**Feature.** A developer should be told why the staged workflow cannot run before the hook installs dependencies or executes any checks.

**Test.** Stage malformed YAML or a valid first command followed by an unsupported shell expression. Fix only the working copy. Verify the hook reports the staged problem, exits with failure and runs no install or validation commands.
