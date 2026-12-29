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

**Feature.** Developers can validate changes to package scripts and CI together, even without a local copy of `origin/main`. Only the validation job runs. A failed check blocks the commit, and changes made by CI must stay out of the checkout and its statistics.

**Test.** Stage a package script and a workflow with three checks and a publication job. Edit the working files. Verify the checks see staged content, preserve arguments and order, retain the GitHub origin and release tags, request locked offline installs and skip publication. Have a check rewrite a file, then compare the report with the original staged files. Repeat with a failing check and verify that validation stops immediately, the report stays absent and the temporary checkout is removed.

### 43.3.2 Fast checks only run for staged file types

**Feature.** A documentation edit should run only relevant formatters, even when the developer has other work in progress.

**Test.** Stage a Markdown file with a space in its name, edit it again and leave a Python file unstaged. Verify rumdl checks the staged Markdown and Prettier runs only in the variant with TypeScript source. Check that neither tool discovers the developer’s Git repository.

### 43.3.3 Invalid staged CI blocks the commit before checks start

**Feature.** A developer should be told why the staged workflow cannot run before the hook installs dependencies or executes any checks.

**Test.** Stage malformed YAML or a valid first command followed by an unsupported shell expression. Fix only the working copy. Verify the hook reports the staged problem, exits with failure and runs no install or validation commands.

### 43.3.4 Check and measure one staged snapshot

**Feature.** When enabled, the report should describe the repository as staged, even if the developer has unstaged edits. Fast checks and reporting should share one copy of the files without cloning Git history. A failed check should skip measurement and leave the previous report and staged changes intact.

**Test.** Stage a TypeScript file and enable reporting, then change both in the working tree. Trace Git to verify one export of the index and no clone. Compare the report with standalone staged statistics. Fail the first check and verify the tokenizer never runs and the report and index remain unchanged.

### 43.3.5 Stage the graph and statistics together

**Feature.** The dependency graph and size report must describe the same commit. A failed graph update must leave both reports untouched.

**Test.** Stage the reporting settings and a previous graph, then change the settings and break the package and workspace manifests locally. Have the installed graph tool copy the package manifest from its working directory into the graph. Check that it receives only staged sources, the graph contains the staged manifest and the statistics match the resulting Git index. Repeat with a failure after the tool writes its output and verify the previous graph survives and no statistics are written.
