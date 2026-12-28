# @story
from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path

    from seam_fixtures import RunCheckOnDisk, RunCheckWithFiles

CHECK_ID = "pre_commit"
_INSTALLATION = {
    "package.json": (
        '{"devDependencies":{"lefthook":"catalog:"},"scripts":{"prepare":"test ! -e .git || lefthook install"}}'
    ),
    "pnpm-workspace.yaml": "catalog: {lefthook: 2.3.3}\nallowBuilds: {lefthook: true}",
}
_FAST_HOOK = """pre-commit:
  piped: true
  jobs:
    - name: prettier
      run: pnpm exec prettier --check -- {staged_files}
    - name: rumdl
      glob: '*.md'
      run: uv run rumdl check -- {staged_files}
"""
_CI_SETUP = """jobs:
  ci:
    steps:
      - uses: actions/checkout@v7
      - uses: ./apps/action-setup-pm
"""
_CONFIG_CI = _CI_SETUP + "      - run: pnpm run lint:workflows\n      - run: pnpm run validate\n"
_PRE_COMMIT = """pre-commit:
  piped: true
  jobs:
    - name: check-staged-config
      run: |
        set -e
        . scripts/prepare-staged-config.sh
        pnpm run lint:workflows
        pnpm run validate
"""


@pytest.mark.parametrize(
    ("hook", "ci", "expected_error"),
    [
        (_PRE_COMMIT, _CONFIG_CI, ""),
        (_FAST_HOOK, _CONFIG_CI, "must run the CI checks"),
        (_PRE_COMMIT.replace("        . scripts/prepare-staged-config.sh\n", ""), _CONFIG_CI, ""),
        (_PRE_COMMIT, "jobs: {}", "ci job"),
        (_PRE_COMMIT, "invalid: [", "not valid YAML"),
        (_PRE_COMMIT, _CONFIG_CI.replace("action-setup-pm", "other"), "before checks"),
        ("", _CONFIG_CI, "lefthook.yml"),
        (_PRE_COMMIT.replace("set -e", "set +e"), _CONFIG_CI, "set -e"),
        (_PRE_COMMIT.replace("run: |", "skip: true\n      run: |"), _CONFIG_CI, "unconditional"),
        (_PRE_COMMIT.replace("validate", "validate --fix"), _CONFIG_CI, "must match"),
        (_PRE_COMMIT.replace("pnpm run validate", ""), _CONFIG_CI, "must match"),
        (_PRE_COMMIT + "        pnpm run extra\n", _CONFIG_CI, "must match"),
        (
            _PRE_COMMIT,
            _CI_SETUP + "      - run: pnpm run validate\n      - run: pnpm run lint:workflows\n",
            "must match",
        ),
        (_PRE_COMMIT, _CONFIG_CI.replace("validate", "validate\n        if: false"), "unconditional"),
        (_PRE_COMMIT, _CONFIG_CI.replace("validate", "validate || true"), "unconditional"),
        (_PRE_COMMIT, _CONFIG_CI.replace("v7\n", "v7\n      - run: pnpm run extra\n"), "immediately after checkout"),
    ],
    ids=[
        "identical",
        "fast_hook",
        "no_helper",
        "missing_ci_job",
        "invalid_workflow",
        "missing_setup",
        "no_hook",
        "no_fail_fast",
        "skipped_hook",
        "flags",
        "missing",
        "extra",
        "reordered",
        "conditional",
        "masked_failure",
        "before_setup",
    ],
)
def test_43_1_1_opted_in_repositories_run_the_same_checks_before_commit_and_in_ci(
    run_check_with_files: RunCheckWithFiles, hook: str, ci: str, expected_error: str
) -> None:
    files = {**_INSTALLATION, ".github/workflows/ci.yml": ci, "lefthook.yml": hook}
    result = run_check_with_files(CHECK_ID, files, "pre_commit.matches_ci = true")
    if expected_error:
        assert len(result.problems) == 1
        assert expected_error in result.problems[0].message
    else:
        assert not result.problems


@pytest.mark.parametrize(
    ("overrides", "expected_error"),
    [
        ({}, ""),
        ({"package.json": "{}"}, "package.json"),
        (
            {
                "package.json": _INSTALLATION["package.json"].replace(
                    "lefthook install", "git config core.hooksPath .githooks"
                )
            },
            "prepare",
        ),
        ({"pnpm-workspace.yaml": "catalog: {}"}, "catalog"),
        ({"lefthook.yml": _FAST_HOOK.replace("piped: true", "parallel: true")}, "piped"),
        ({"lefthook.yml": "pre-commit: {piped: true, jobs: []}"}, "check"),
        ({".githooks/pre-commit": "echo bypass"}, ".githooks/pre-commit"),
        ({".husky/pre-commit": "echo bypass"}, ".husky/pre-commit"),
    ],
)
def test_43_2_1_repositories_install_lefthook_and_can_keep_fast_checks(
    run_check_with_files: RunCheckWithFiles, overrides: dict[str, str], expected_error: str
) -> None:
    result = run_check_with_files(CHECK_ID, {**_INSTALLATION, "lefthook.yml": _FAST_HOOK, **overrides})
    assert [expected_error in problem.message for problem in result.problems] == ([True] if expected_error else [])


@pytest.mark.parametrize("mode", ["lefthook", "custom", "redirected", "disabled"])
def test_43_2_2_git_uses_the_lefthook_pre_commit_hook(
    run_check_on_disk: RunCheckOnDisk, tmp_path: Path, mode: str
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    hook = tmp_path / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\n" + ("echo bypass" if mode == "custom" else "lefthook run pre-commit"))
    hook.chmod(0o755)
    if mode in {"redirected", "disabled"}:
        path = ".githooks" if mode == "redirected" else "/dev/null"
        subprocess.run(["git", "config", "core.hooksPath", path], cwd=tmp_path, check=True)
    result = run_check_on_disk(CHECK_ID, {**_INSTALLATION, "lefthook.yml": _FAST_HOOK})
    assert bool(result.problems) == (mode != "lefthook")
