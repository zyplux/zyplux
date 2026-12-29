"""Require a pull-request CI workflow with the expected check name."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import yaml

from cerberus.models import CheckResult, Repo, Scope
from cerberus.shared.github_actions.ci_workflow import find_ci_job
from cerberus.shared.github_actions.workflow_files import CI_WORKFLOW_PATH, find_ci_workflow

if TYPE_CHECKING:
    from cerberus.shared.repository.context import Context

ID = "ci_workflow_gate"
SUMMARY = "ci.yml exists, exposes a `ci` check, runs on PRs"
SCOPE = Scope.CONTENT

YamlMapping = dict[str | bool, Any]
ON_KEY_AS_PYYAML_BOOL = True


def _triggers(workflow: YamlMapping) -> set[str]:
    raw = workflow.get("on", workflow.get(ON_KEY_AS_PYYAML_BOOL))
    if isinstance(raw, dict):
        return set(raw.keys())
    if isinstance(raw, list):
        return set(raw)
    if isinstance(raw, str):
        return {raw}
    return set()


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    content = find_ci_workflow(ctx.source)
    if content is None:
        res.fail(f"no {CI_WORKFLOW_PATH.as_posix()}")
        return res

    try:
        workflow = yaml.safe_load(content)
    except yaml.YAMLError as err:
        res.error(f"ci.yml is not valid YAML: {err}")
        return res
    if not isinstance(workflow, dict):
        res.error("ci.yml did not parse to a mapping")
        return res

    if find_ci_job(workflow) is None:
        res.fail("no job named `ci` (the required status-check context)")

    triggers = _triggers(workflow)
    if "pull_request" not in triggers and "pull_request_target" not in triggers:
        res.fail("ci.yml does not trigger on pull_request")

    if not res.problems:
        res.ok("ci workflow present and wired")
    return res
