"""Require CI to run Cerberus."""

from __future__ import annotations

from typing import TYPE_CHECKING

import yaml

from cerberus.models import CheckResult, Repo, Scope
from cerberus.shared import workflow_steps
from cerberus.shared.syntax.shell_commands import is_full_cerberus_command, list_shell_commands

if TYPE_CHECKING:
    from cerberus.shared.context import Context

ID = "ci_cerberus_step"
SUMMARY = "a CI workflow runs cerberus to self-verify org invariants"
SCOPE = Scope.CONTENT


def _runs_cerberus(doc: object) -> bool:
    return any(
        is_full_cerberus_command(command)
        for script in workflow_steps.run_commands(doc)
        for command in list_shell_commands(script)
    )


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    for name, content in ctx.workflows(repo).items():
        try:
            doc = yaml.safe_load(content)
        except yaml.YAMLError as err:
            res.error(f"{name} is not valid YAML: {err}")
            continue
        if _runs_cerberus(doc):
            res.ok("CI runs cerberus")
            return res
    if not res.problems:
        res.fail("no CI workflow runs cerberus (add `uvx zyplux-cerberus` to ci)")
    return res
