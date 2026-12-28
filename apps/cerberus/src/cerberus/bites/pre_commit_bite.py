"""Require Lefthook validation on commit and optionally match the CI commands."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cerberus.model import CheckResult, Repo, Scope
from cerberus.syntax.shell_commands import parse_single_command
from cerberus.toolchain import subprocess_runner
from cerberus.toolchain.ci_workflow import (
    find_ci_job,
    list_validation_steps,
    load_ci_workflow,
    parse_step_command,
    parse_yaml_mapping,
)

if TYPE_CHECKING:
    from cerberus.context import Context

ID = "pre_commit"
SUMMARY = "pnpm installs Lefthook and piped pre-commit checks optionally match CI"
SCOPE = Scope.CONTENT

_PREPARE = "test ! -e .git || lefthook install"


def _validate_installation(manifest: str, workspace: str, res: CheckResult) -> None:
    try:
        package = json.loads(manifest)
    except ValueError:
        res.fail("invalid package.json")
        return
    match package:
        case {"devDependencies": {"lefthook": "catalog:"}, "scripts": {"prepare": prepare}} if prepare == _PREPARE:
            pass
        case _:
            res.fail(
                f"package.json must declare lefthook via catalog: in devDependencies and prepare with `{_PREPARE}`"
            )
    match parse_yaml_mapping(workspace):
        case {"catalog": {"lefthook": str(version)}, "allowBuilds": {"lefthook": True}} if version.strip():
            pass
        case _:
            res.fail("pnpm-workspace.yaml must pin lefthook in catalog and allow its build")


def _validate_git_hooks(root: Path, res: CheckResult) -> None:
    if not (root / ".git").exists():
        return
    try:
        paths = subprocess_runner.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir", "--git-path", "hooks/pre-commit"],
            cwd=root,
        )
    except subprocess_runner.ToolNotFoundError as err:
        res.error(str(err))
        return
    if paths.returncode:
        res.error(f"cannot resolve Git hook path: {paths.stderr.strip()}")
        return
    common_dir, hook_path = map(Path, paths.stdout.splitlines())
    if hook_path != common_dir / "hooks/pre-commit":
        res.fail("core.hooksPath redirects Git away from the default Lefthook directory")
    elif hook_path.is_file() and os.access(hook_path, os.X_OK) and b"lefthook" not in hook_path.read_bytes().lower():
        res.fail("an executable Git pre-commit hook overrides Lefthook")


def _parse_pre_commit_checks(jobs: list[dict[str, Any]]) -> list[str] | None:
    match jobs:
        case [{"run": str(script), **job}] if job.keys() <= {"name"}:
            lines = [line.strip() for line in script.splitlines() if line.strip()]
        case _:
            return None
    if lines[:1] != ["set -e"]:
        return None
    checks = lines[1:]
    if checks:
        match parse_single_command(checks[0]):
            case (".", _):
                return checks[1:]
    return checks


def _validate_ci_match(repo: Repo, ctx: Context, res: CheckResult, jobs: list[dict[str, Any]]) -> None:
    doc = load_ci_workflow(repo, ctx, res)
    if doc is None:
        return
    job = find_ci_job(doc)
    if job is None:
        res.fail("ci.yml must define a ci job to match pre-commit")
        return
    steps = list_validation_steps(job, res, require_setup_first=True)
    if res.problems:
        return

    checks = _parse_pre_commit_checks(jobs)
    if not checks:
        res.fail("lefthook.yml must run the CI checks in one unconditional, piped pre-commit job starting with set -e")
        return
    expected = []
    for step in steps:
        if not parse_step_command(step):
            res.fail("ci.yml must use one unconditional command per step after setup to match pre-commit")
            return
        expected.append(step["run"].strip())
    if checks != expected:
        res.fail(f"lefthook.yml pre-commit checks must match ci.yml in order: expected {expected}, got {checks}")


def _has_active_check(job: object) -> bool:
    if not isinstance(job, dict) or job.get("skip"):
        return False
    script = job.get("run")
    return isinstance(script, str) and bool(script.strip())


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    manifest = ctx.file(repo, "package.json")
    workspace = ctx.file(repo, "pnpm-workspace.yaml")
    if manifest is None and workspace is None and not ctx.config.pre_commit_matches_ci:
        res.skip("no pnpm workspace")
        return res
    _validate_installation(manifest or "{}", workspace or "", res)
    _validate_git_hooks(ctx.source.root, res)
    for path in (".githooks/pre-commit", ".husky/pre-commit"):
        if ctx.file(repo, path) is not None:
            res.fail(f"define pre-commit checks in lefthook.yml instead of {path}")
    doc = parse_yaml_mapping(ctx.file(repo, "lefthook.yml") or "")
    match doc:
        case {"pre-commit": {"piped": True, "jobs": [*jobs], **options}} if not options and any(
            map(_has_active_check, jobs)
        ):
            if ctx.config.pre_commit_matches_ci:
                _validate_ci_match(repo, ctx, res, jobs)
        case _:
            res.fail(
                "lefthook.yml must define piped pre-commit jobs with at least one unconditional or file-specific check"
            )
    if not res.problems:
        res.ok("Lefthook pre-commit checks configured")
    return res
