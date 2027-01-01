"""Read the CI job and identify the validation commands after shared setup."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cerberus.shared.github_actions.workflow_files import find_ci_workflow
from cerberus.shared.github_actions.workflow_steps import job_steps
from cerberus.shared.syntax_parsers.shell_commands import parse_single_command, read_pnpm_scripts
from cerberus.shared.syntax_parsers.yaml_mapping import parse_yaml_mapping

if TYPE_CHECKING:
    from cerberus.shared.repository.source_files import Repository


CI_CHECK_COMMAND = ("pnpm", "run", "check:ci")


class CiWorkflowError(ValueError):
    """The CI workflow is missing or its steps do not meet the requested constraints."""


class InvalidWorkflowYamlError(CiWorkflowError):
    """The workflow cannot be read as a YAML mapping."""


def load_ci_workflow(source: Repository) -> dict[str | bool, Any]:
    content = find_ci_workflow(source)
    if content is None:
        message = "no ci.yml workflow"
        raise CiWorkflowError(message)
    doc = parse_yaml_mapping(content)
    if doc is None:
        message = "ci.yml is not valid YAML"
        raise InvalidWorkflowYamlError(message)
    return doc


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


def list_validation_steps(job: dict[str, Any], *, require_setup_first: bool = False) -> list[dict[str, Any]]:
    steps = job_steps({"jobs": {"ci": job}})
    setup_index = next((index for index, step in enumerate(steps) if _is_shared_setup(step)), None)
    if setup_index is None:
        message = (
            "ci.yml must use zyplux/zyplux/apps/action-setup-pm@<ref> "
            "or ./apps/action-setup-pm unconditionally before checks"
        )
        raise CiWorkflowError(message)
    if not any(_is_root_checkout(step) for step in steps[:setup_index]):
        message = "ci job must check out the repository root with actions/checkout@<ref> before shared setup"
        raise CiWorkflowError(message)
    if require_setup_first and setup_index != 1:
        message = "ci.yml must place shared setup immediately after checkout to match pre-commit"
        raise CiWorkflowError(message)
    return steps[setup_index + 1 :]


def parse_step_command(step: dict[str, Any]) -> tuple[str, ...]:
    script = step.get("run")
    return parse_single_command(script) if _is_required(step) and isinstance(script, str) else ()


def validate_shared_ci_script(source: Repository) -> None:
    workflow = load_ci_workflow(source)
    job = find_ci_job(workflow)
    if job is None:
        message = "ci.yml must define a ci job to match pre-commit"
        raise CiWorkflowError(message)
    if any("defaults" in scope or "env" in scope for scope in (workflow, job)):
        message = "Full pre-commit validation requires CI without workflow or job defaults or environment overrides"
        raise CiWorkflowError(message)
    steps = list_validation_steps(job, require_setup_first=True)
    command = " ".join(CI_CHECK_COMMAND)
    if (
        len(steps) != 1
        or steps[0].get("run") != command
        or steps[0].keys() - {"name", "run", "env"}
        or steps[0].get("env", {}) not in ({}, {"GH_TOKEN": "${{ github.token }}"})
    ):
        message = f"ci.yml must run only `{command}` unconditionally after setup"
        raise CiWorkflowError(message)
    if not read_pnpm_scripts(source.file("package.json") or "{}").get("check:ci", "").strip():
        message = "package.json must define a check:ci script"
        raise CiWorkflowError(message)
