# 43. [Matching pre-commit validation to CI](43_pre_commit_matches_ci_test.py)

## 43.1 Comparing validation commands

### 43.1.1 opted in repositories run the same checks before commit and in CI

**Feature.** Teams that require full validation before committing should discover any differences between local checks and CI before merging a workflow change. Other teams can keep faster local checks.

**Test.** Accept matching commands with or without staged checkout preparation. Reject invalid workflows, missing setup, a missing or skippable hook, ignored failures, checks before setup, and commands that are added, omitted, reordered or run with different arguments.
