"""Require Lefthook validation on commit and optionally match the CI commands."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING

from cerberus.models import CheckResult, Repo, Scope
from cerberus.shared.external_tools import subprocess_runner
from cerberus.shared.github_actions.ci_workflow import (
    CiWorkflowError,
    InvalidWorkflowYamlError,
    validate_shared_ci_script,
)
from cerberus.shared.syntax_parsers.yaml_mapping import parse_yaml_mapping

if TYPE_CHECKING:
    from cerberus.shared.repository.context import Context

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
        case {"pre-commit": {"piped": True, "jobs": [first, *extra], **options}} if (
            not options
            and isinstance(first, dict)
            and first.keys() <= {"run", "name"}
            and first.get("run") == "uv run --no-sync cerberus pre-commit"
        ):
            if ctx.config.pre_commit_matches_ci:
                if extra:
                    res.fail("full CI mode requires exactly one pre-commit job")
                try:
                    validate_shared_ci_script(ctx.source)
                except InvalidWorkflowYamlError as exc:
                    res.error(str(exc))
                except CiWorkflowError as exc:
                    res.fail(str(exc))
        case _:
            res.fail("lefthook.yml must start piped jobs with unconditional `uv run --no-sync cerberus pre-commit`")
    if not res.problems:
        res.ok("Lefthook pre-commit checks configured")
    return res
