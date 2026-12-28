# 43. [Pre-commit validation](43_pre_commit_test.py)

## 43.1 Comparing validation commands

### 43.1.1 opted in repositories run the same checks before commit and in CI

**Feature.** Teams that require full validation before committing should discover any differences between local checks and CI before merging a workflow change. Other teams can keep faster local checks.

**Test.** Accept matching commands with or without staged checkout preparation. Reject invalid workflows, missing setup, a missing or skippable hook, ignored failures, checks before setup, and commands that are added, omitted, reordered or run with different arguments.

## 43.2 Standard installation

### 43.2.1 repositories install Lefthook and can keep fast checks

**Feature.** A normal pnpm install sets up the same hook manager in every workspace. Repositories with slow CI suites can check only the staged files.

**Test.** Accept piped checks without a CI workflow. Reject missing installation settings, competing hook files and empty or parallel hooks.

### 43.2.2 Git uses the Lefthook pre-commit hook

**Feature.** A valid Lefthook configuration is ineffective if Git looks elsewhere or another executable takes over the hook.

**Test.** Initialise a repository and verify that Cerberus accepts the Lefthook entry point, then rejects a replacement executable, a custom hooks directory and disabled hooks.
