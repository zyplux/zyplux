"""Require the same validation commands on commit and in CI."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus.model import CheckResult, Repo, Scope
from cerberus.syntax.shell_commands import parse_single_command
from cerberus.toolchain.ci_workflow import (
    find_ci_job,
    list_validation_steps,
    load_ci_workflow,
    parse_step_command,
    parse_yaml_mapping,
)

if TYPE_CHECKING:
    from cerberus.context import Context

ID = "pre_commit_matches_ci"
SUMMARY = "Lefthook pre-commit checks match CI commands and order"
SCOPE = Scope.CONTENT


def _parse_pre_commit_checks(content: str) -> list[str] | None:
    doc = parse_yaml_mapping(content)
    if not doc:
        return None
    match doc.get("pre-commit"):
        case {"piped": True, "jobs": [{"run": str(script), **job}], **hook} if not hook and job.keys() <= {"name"}:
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


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    doc = load_ci_workflow(repo, ctx, res)
    if doc is None:
        return res
    job = find_ci_job(doc)
    if job is None:
        res.fail("ci.yml must define a ci job to match pre-commit")
        return res
    steps = list_validation_steps(job, res, require_setup_first=True)
    if res.problems:
        return res

    checks = _parse_pre_commit_checks(ctx.file(repo, "lefthook.yml") or "")
    if not checks:
        res.fail("lefthook.yml must run the CI checks in one unconditional, piped pre-commit job starting with set -e")
        return res
    expected = []
    for step in steps:
        if not parse_step_command(step):
            res.fail("ci.yml must use one unconditional command per step after setup to match pre-commit")
            return res
        expected.append(step["run"].strip())
    if checks != expected:
        res.fail(f"lefthook.yml pre-commit checks must match ci.yml in order: expected {expected}, got {checks}")
    else:
        res.ok("pre-commit checks match CI")
    return res
