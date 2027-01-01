# 7. [Requiring a ci workflow to run cerberus](7_ci_cerberus_step_test.py)

## 7.1 recognizing a working cerberus step in ci

### 7.1.1 passes when a step runs cerberus via uv run or the published uvx package

### 7.1.2 CI can run Cerberus through the shared validation script

**Feature.** A repository can share its validation script with the pre-commit hook while still requiring a full Cerberus check in CI.

**Test.** Point the CI step at `pnpm run check:ci`. Accept a script that runs the full check after linting and reject a script that runs only smoke checks.

## 7.2 flagging repos that never run cerberus

### 7.2.1 fails when workflow steps exist but none run cerberus

### 7.2.2 fails when the repo has no ci workflows at all

## 7.3 handling unreadable ci workflows

### 7.3.1 errors when a workflow file is not valid yaml
