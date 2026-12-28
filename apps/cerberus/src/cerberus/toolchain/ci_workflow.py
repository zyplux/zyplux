"""Read the CI job and identify the validation commands after shared setup."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import yaml

from cerberus.syntax.shell_commands import parse_single_command
from cerberus.toolchain.workflow_steps import job_steps

if TYPE_CHECKING:
    from cerberus.context import Context
    from cerberus.model import CheckResult, Repo


def parse_yaml_mapping(content: str) -> dict[str | bool, Any] | None:
    try:
        doc = yaml.safe_load(content)
    except yaml.YAMLError:
        return None
    return doc if isinstance(doc, dict) else None


def load_ci_workflow(repo: Repo, ctx: Context, res: CheckResult) -> dict[str | bool, Any] | None:
    for path in (".github/workflows/ci.yml", ".github/workflows/ci.yaml"):
        content = ctx.file(repo, path)
        if content is not None:
            doc = parse_yaml_mapping(content)
            if doc is None:
                res.error("ci.yml is not valid YAML")
            return doc
    res.fail("no ci.yml workflow")
    return None


def _is_required(step: dict[str, Any]) -> bool:
    return step.get("if", True) is True and step.get("continue-on-error", False) is False


def _is_shared_setup(step: dict[str, Any]) -> bool:
    uses = step.get("uses", "")
    inputs = step.get("with", {})
    identity, _, ref = uses.partition("@") if isinstance(uses, str) else ("", "", "")
    return (
        (uses == "./apps/action-setup-pm" or (identity == "zyplux/zyplux/apps/action-setup-pm" and bool(ref)))
        and _is_required(step)
        and isinstance(inputs, dict)
        and str(inputs.get("install-dependencies", "true")).lower() == "true"
    )


def find_ci_job(doc: dict[str | bool, Any]) -> dict[str, Any] | None:
    jobs = doc.get("jobs")
    if not isinstance(jobs, dict):
        return None
    return next(
        (job for name, job in jobs.items() if isinstance(job, dict) and (name == "ci" or job.get("name") == "ci")),
        None,
    )


def _is_root_checkout(step: dict[str, Any]) -> bool:
    uses = step.get("uses", "")
    inputs = step.get("with", {})
    return (
        isinstance(uses, str)
        and uses.startswith("actions/checkout@")
        and bool(uses.partition("@")[2])
        and _is_required(step)
        and isinstance(inputs, dict)
        and isinstance(path := inputs.get("path", ""), str)
        and path in {"", ".", "./"}
    )


def list_validation_steps(
    job: dict[str, Any], res: CheckResult, *, require_setup_first: bool = False
) -> list[dict[str, Any]]:
    steps = job_steps({"jobs": {"ci": job}})
    setup_index = next((index for index, step in enumerate(steps) if _is_shared_setup(step)), None)
    if setup_index is None:
        res.fail(
            "ci.yml must use zyplux/zyplux/apps/action-setup-pm@<ref> "
            "or ./apps/action-setup-pm unconditionally before checks"
        )
        return []
    if not any(_is_root_checkout(step) for step in steps[:setup_index]):
        res.fail("ci job must check out the repository root with actions/checkout@<ref> before shared setup")
        return []
    if require_setup_first and setup_index != 1:
        res.fail("ci.yml must place shared setup immediately after checkout to match pre-commit")
        return []
    return steps[setup_index + 1 :]


def parse_step_command(step: dict[str, Any]) -> tuple[str, ...]:
    script = step.get("run")
    return parse_single_command(script) if _is_required(step) and isinstance(script, str) else ()


def list_ci_checks(repo: Repo, ctx: Context, res: CheckResult) -> list[tuple[str, ...]]:
    doc = load_ci_workflow(repo, ctx, res)
    if doc is None:
        return []
    job = find_ci_job(doc)
    if job is None:
        res.fail("ci.yml must define a ci job to match pre-commit")
        return []
    steps = list_validation_steps(job, res, require_setup_first=True)
    if res.problems:
        return []
    commands = []
    for step in steps:
        command = parse_step_command(step)
        if (
            not command
            or step.keys() - {"name", "run", "env"}
            or step.get("env", {})
            not in (
                {},
                {"GH_TOKEN": "${{ github.token }}"},
            )
        ):
            res.fail("ci.yml must use one unconditional command per step after setup with only optional GH_TOKEN")
            return []
        commands.append(command)
    if not commands:
        res.fail("ci.yml must define validation commands after setup")
    return commands
