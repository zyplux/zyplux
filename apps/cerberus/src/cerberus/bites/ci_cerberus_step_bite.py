"""Require CI to run Cerberus."""

from __future__ import annotations

from typing import TYPE_CHECKING

import yaml

from cerberus.models import CheckResult, Repo, Scope
from cerberus.shared.github_actions import workflow_steps
from cerberus.shared.github_actions.workflow_files import load_workflow_files
from cerberus.shared.syntax_parsers.shell_commands import (
    expand_pnpm_command,
    is_full_cerberus_command,
    list_shell_commands,
    read_pnpm_scripts,
)

if TYPE_CHECKING:
    from cerberus.shared.repository.context import Context

ID = "ci_cerberus_step"
SUMMARY = "a CI workflow runs cerberus to self-verify org invariants"
SCOPE = Scope.CONTENT


def _runs_cerberus(doc: object, scripts: dict[str, str]) -> bool:
    return any(
        is_full_cerberus_command(command)
        for script in workflow_steps.run_commands(doc)
        for invocation in list_shell_commands(script)
        for command in expand_pnpm_command(invocation, scripts)
    )


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    scripts = read_pnpm_scripts(ctx.file(repo, "package.json") or "{}")
    for path, content in load_workflow_files(ctx.source).items():
        try:
            doc = yaml.safe_load(content)
        except yaml.YAMLError as err:
            res.error(f"{path.name} is not valid YAML: {err}")
            continue
        if _runs_cerberus(doc, scripts):
            res.ok("CI runs cerberus")
            return res
    if not res.problems:
        res.fail("no CI workflow runs cerberus (add `uvx zyplux-cerberus` to ci)")
    return res
