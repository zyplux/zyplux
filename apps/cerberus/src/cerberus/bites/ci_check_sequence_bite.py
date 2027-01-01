"""Check that CI skips drafts, sets up the toolchain and runs checks in order."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from cerberus.models import CheckResult, Repo, Scope
from cerberus.shared.github_actions.ci_workflow import (
    CiWorkflowError,
    InvalidWorkflowYamlError,
    find_ci_job,
    list_validation_steps,
    load_ci_workflow,
    parse_step_command,
)
from cerberus.shared.source_classification.source_languages import can_run_command
from cerberus.shared.syntax_parsers.shell_commands import expand_pnpm_command, matches_tool_command, read_pnpm_scripts

if TYPE_CHECKING:
    from cerberus.shared.repository.context import Context

ID = "ci_check_sequence"
SUMMARY = "ci.yml skips draft PRs and uses shared setup before the canonical check sequence"
SCOPE = Scope.CONTENT

_DRAFT_GUARD = "github.event_name != 'pull_request' || !github.event.pull_request.draft"
_PR_EVENTS = {"opened", "synchronize", "reopened", "ready_for_review"}


def _matches_step(command: tuple[str, ...], step: str) -> bool:
    required = tuple(step.split())
    if required[0] not in {"uv", "pnpm"}:
        prefix = ("pnpm", "exec") if required[0] == "prettier" else ("uv", "run", "--locked")
        if command[: len(prefix)] != prefix:
            return False
        command = command[len(prefix) :]
    return matches_tool_command(command, required)


def _has_draft_guard(job: dict[str, Any]) -> bool:
    condition = job.get("if")
    if not isinstance(condition, str):
        return False
    condition = condition.strip()
    if condition.startswith("${{") and condition.endswith("}}"):
        condition = condition[3:-2].strip()
    return condition == _DRAFT_GUARD


def _validate_draft_events(doc: dict[str | bool, Any], job: dict[str, Any], res: CheckResult) -> None:
    triggers = doc.get("on", doc.get(True))
    if isinstance(triggers, dict) and "pull_request_target" in triggers:
        res.fail("ci.yml must use pull_request instead of pull_request_target for draft-aware CI")
    pull_request = triggers.get("pull_request") if isinstance(triggers, dict) else None
    events = pull_request.get("types") if isinstance(pull_request, dict) else None
    if (
        not isinstance(events, list)
        or not all(isinstance(event, str) for event in events)
        or not _PR_EVENTS.issubset(events)
    ):
        res.fail(f"ci.yml pull_request.types must include {', '.join(sorted(_PR_EVENTS))}")
    if "concurrency" in doc:
        res.fail("ci.yml must put concurrency on the guarded ci job, not the workflow")
    concurrency = job.get("concurrency")
    if (
        not isinstance(concurrency, dict)
        or concurrency.get("group") != "ci-${{ github.ref }}"
        or concurrency.get("cancel-in-progress") is not True
    ):
        res.fail("ci job must use concurrency group ci-${{ github.ref }} with cancel-in-progress: true")


def _verify_sequence(res: CheckResult, label: str, required: tuple[str, ...], commands: list[tuple[str, ...]]) -> None:
    missing = [step for step in required if not any(_matches_step(command, step) for command in commands)]
    for step in missing:
        res.fail(f"{label} ci is missing `{step}`")
    if missing:
        return
    index = 0
    for command in commands:
        if index < len(required) and _matches_step(command, required[index]):
            index += 1
    if index != len(required):
        res.fail(f"{label} ci steps run out of canonical order; expected {list(required)}")


def _find_guarded_job(doc: dict[str | bool, Any], res: CheckResult) -> dict[str, Any] | None:
    job = find_ci_job(doc)
    if job is None or not _has_draft_guard(job) or job.get("continue-on-error", False) is not False or job.get("needs"):
        res.fail(f"ci.yml must guard ci with `{_DRAFT_GUARD}`, without prerequisites or continue-on-error")
        return None
    _validate_draft_events(doc, job, res)
    return None if res.problems else job


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    has_ts = ctx.file(repo, "package.json") is not None
    has_python = ctx.file(repo, "pyproject.toml") is not None
    if not (has_ts or has_python):
        res.skip("no package.json or pyproject.toml")
        return res

    try:
        doc = load_ci_workflow(ctx.source)
        job = _find_guarded_job(doc, res)
        if job is None:
            return res
        steps = list_validation_steps(job)
    except InvalidWorkflowYamlError as exc:
        res.error(str(exc))
        return res
    except CiWorkflowError as exc:
        res.fail(str(exc))
        return res

    cfg = ctx.config
    scripts = read_pnpm_scripts(ctx.file(repo, "package.json") or "{}")
    commands = _list_ci_commands(steps, scripts)

    if commands[-1] != ("uv", "run", "--locked", "cerberus"):
        res.fail("ci must finish with `uv run --locked cerberus`")
    if has_ts:
        _verify_sequence(
            res,
            "ts",
            tuple(step for step in cfg.ci_required_ts if can_run_command(repo, ctx, tuple(step.split()))),
            commands,
        )
    if has_python:
        _verify_sequence(
            res,
            "python",
            tuple(step for step in cfg.ci_required_python if can_run_command(repo, ctx, tuple(step.split()))),
            commands,
        )

    if not res.problems and any(cmd[:2] == ("uv", "run") and cmd[2:3] != ("--locked",) for cmd in commands):
        res.fail("CI Python commands must use `uv run --locked`")
    if not res.problems:
        res.ok("ci.yml runs the canonical sequence")
    return res


def _list_ci_commands(steps: list[dict[str, Any]], scripts: dict[str, str]) -> list[tuple[str, ...]]:
    commands: list[tuple[str, ...]] = [("pnpm", "install", "--frozen-lockfile"), ("uv", "sync", "--locked")]
    for step in steps:
        if invocation := parse_step_command(step):
            commands.extend(expand_pnpm_command(invocation, scripts))
    return commands
