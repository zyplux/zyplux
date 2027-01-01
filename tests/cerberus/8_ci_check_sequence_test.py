# @story
from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from expected_findings import error, fail, ok, skip

if TYPE_CHECKING:
    from collections.abc import Callable

    from cerberus import models
    from seam_fixtures import RunCheckWithFiles

type RunCiSequence = Callable[..., models.CheckResult]

CHECK_ID = "ci_check_sequence"
_DRAFT_GUARD = "github.event_name != 'pull_request' || !github.event.pull_request.draft"
_JOB_FAILURE = f"ci.yml must guard ci with `{_DRAFT_GUARD}`, without prerequisites or continue-on-error"
_CI_HEADER = (
    "on:\n  workflow_dispatch:\n  pull_request:\n"
    "    types: [opened, synchronize, reopened, ready_for_review, converted_to_draft]\n"
)

_JOB_CONCURRENCY = "    concurrency:\n      group: ci-${{ github.ref }}\n      cancel-in-progress: true\n"

_FINAL_CHECK = "      - run: uv run --locked cerberus\n"
_PY_CI = (
    "jobs:\n"
    "  gate:\n"
    "    uses: zyplux/.github/.github/workflows/gate.yml@main\n"
    f"  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
    "      - uses: actions/checkout@v7\n"
    "      - uses: ./apps/action-setup-pm\n"
    "      - run: pnpm run lint:workflows\n"
    "      - run: uv run --locked vulture\n"
    "      - run: uv run --locked rumdl check\n"
    "      - run: uv run --locked ruff check\n"
    "      - run: uv run --locked ruff format --check\n"
    "      - run: uv run --locked pyrefly check\n"
    "      - run: uv run --locked pytest\n"
) + _FINAL_CHECK
_TS_CI = (
    f"jobs:\n  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
    "      - uses: actions/checkout@v7\n"
    "      - uses: ./apps/action-setup-pm\n"
    "      - run: pnpm run lint:workflows\n"
    "      - run: pnpm run knip\n"
    "      - run: pnpm run typecheck\n"
    "      - run: pnpm run lint\n"
    "      - run: pnpm exec prettier --check .\n"
    "      - run: pnpm run test\n"
) + _FINAL_CHECK


@pytest.fixture
def run_ci_sequence(run_check_with_files: RunCheckWithFiles) -> RunCiSequence:
    def _run(*, python: bool = False, ts: bool = False, ci: str = "") -> models.CheckResult:
        files: dict[str, str] = {}
        if python:
            files["pyproject.toml"] = "x"
            files["app.py"] = "print(1)"
        if ts:
            files["package.json"] = "{}"
            files["app.ts"] = "console.log(1);"
        if ci:
            files[".github/workflows/ci.yml"] = _CI_HEADER + ci
        return run_check_with_files(CHECK_ID, files)

    return _run


SEQUENCE_PASS = ok("ci.yml runs the canonical sequence")


def test_8_1_1_skips_repos_with_no_package_json_or_pyproject_manifest(run_ci_sequence: RunCiSequence) -> None:
    result = run_ci_sequence(ci=_PY_CI)
    assert result.findings == [skip("no package.json or pyproject.toml")]


def test_8_2_1_fails_when_no_ci_workflow_file_exists(run_ci_sequence: RunCiSequence) -> None:
    result = run_ci_sequence(python=True, ci="")
    assert result.findings == [fail("no ci.yml workflow")]


@pytest.mark.parametrize("ci", ["jobs: [unterminated", "- step\n"], ids=["invalid_yaml", "non_mapping_document"])
def test_8_2_2_errors_when_the_ci_workflow_is_not_a_valid_yaml_mapping(run_ci_sequence: RunCiSequence, ci: str) -> None:
    result = run_ci_sequence(python=True, ci=ci)
    assert result.findings == [error("ci.yml is not valid YAML")]


def test_8_3_1_passes_a_python_ci_workflow_that_runs_every_required_step_in_order(
    run_ci_sequence: RunCiSequence,
) -> None:
    result = run_ci_sequence(python=True, ci=_PY_CI)
    assert result.findings == [SEQUENCE_PASS]


@pytest.mark.parametrize(
    ("ci", "missing_step"),
    [
        (_PY_CI.replace("      - run: uv run --locked pytest\n", ""), "pytest"),
        (_PY_CI.replace("uv run --locked vulture", "uv run vulture"), "vulture"),
    ],
    ids=["step_missing", "runner_command_wrong"],
)
def test_8_3_2_fails_when_a_required_python_step_is_missing_or_does_not_match_its_required_command(
    run_ci_sequence: RunCiSequence, ci: str, missing_step: str
) -> None:
    result = run_ci_sequence(python=True, ci=ci)
    assert result.findings == [fail(f"python ci is missing `{missing_step}`")]


def test_8_3_3_fails_when_the_required_python_steps_run_out_of_canonical_order(run_ci_sequence: RunCiSequence) -> None:
    ci = (
        f"jobs:\n  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
        "      - uses: actions/checkout@v7\n"
        "      - uses: ./apps/action-setup-pm\n"
        "      - run: pnpm run lint:workflows\n"
        "      - run: uv run --locked pyrefly check\n"
        "      - run: uv run --locked vulture\n"
        "      - run: uv run --locked rumdl check\n"
        "      - run: uv run --locked ruff check\n"
        "      - run: uv run --locked ruff format --check\n"
        "      - run: uv run --locked pytest\n"
    ) + _FINAL_CHECK
    result = run_ci_sequence(python=True, ci=ci)
    assert result.findings == [
        fail(
            "python ci steps run out of canonical order; expected ['uv sync --locked', 'vulture', 'rumdl check', "
            "'ruff check', 'ruff format --check', 'pyrefly check', 'pytest']",
        )
    ]


def test_8_4_1_passes_a_ts_ci_workflow_that_runs_every_required_step_in_order(run_ci_sequence: RunCiSequence) -> None:
    result = run_ci_sequence(ts=True, ci=_TS_CI)
    assert result.findings == [SEQUENCE_PASS]


@pytest.mark.parametrize(
    ("ci", "missing_step"),
    [
        (_TS_CI.replace("      - run: pnpm run knip\n", ""), "pnpm run knip"),
        (_TS_CI.replace("      - run: pnpm run lint:workflows\n", ""), "pnpm run lint:workflows"),
        (_TS_CI.replace("pnpm exec prettier", "pnpx prettier"), "prettier --check"),
    ],
)
def test_8_4_2_fails_when_a_required_ts_step_is_missing_or_does_not_match_its_required_command(
    run_ci_sequence: RunCiSequence, ci: str, missing_step: str
) -> None:
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [fail(f"ts ci is missing `{missing_step}`")]


def test_8_4_3_fails_when_the_required_ts_steps_run_out_of_canonical_order(run_ci_sequence: RunCiSequence) -> None:
    ci = (
        f"jobs:\n  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
        "      - uses: actions/checkout@v7\n"
        "      - uses: ./apps/action-setup-pm\n"
        "      - run: pnpm run lint:workflows\n"
        "      - run: pnpm run typecheck\n"
        "      - run: pnpm run knip\n"
        "      - run: pnpm run lint\n"
        "      - run: pnpm exec prettier --check .\n"
        "      - run: pnpm run test\n"
    ) + _FINAL_CHECK
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [
        fail(
            "ts ci steps run out of canonical order; expected ['pnpm install --frozen-lockfile', "
            "'pnpm run lint:workflows', 'pnpm run knip', "
            "'pnpm run typecheck', 'pnpm run lint', 'prettier --check', 'pnpm run test']",
        )
    ]


def test_8_5_1_fails_when_a_required_step_appears_only_in_a_comment(run_ci_sequence: RunCiSequence) -> None:
    ci = _PY_CI.replace(
        "      - run: uv run --locked pytest\n",
        "      - run: |\n          # uv run --locked pytest\n          echo skipped\n",
    )
    result = run_ci_sequence(python=True, ci=ci)
    assert result.findings == [fail("python ci is missing `pytest`")]


@pytest.mark.parametrize(
    "command",
    [
        "pnpm run lint:mermaid",
        "echo pnpm run lint",
        "printf '%s' 'pnpm run lint'",
        "pnpm run lint --help",
        "pnpm run lint --version",
        'pnpm run "lint"',
        "pnpm run lint $FLAGS",
    ],
)
def test_8_5_2_requires_canonical_commands_at_command_boundaries(run_ci_sequence: RunCiSequence, command: str) -> None:
    ci = _TS_CI.replace("pnpm run lint\n", command + "\n")
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [fail("ts ci is missing `pnpm run lint`")]


def test_8_5_3_checks_order_using_the_canonical_invocation(run_ci_sequence: RunCiSequence) -> None:
    ci = _TS_CI.replace("pnpm run lint\n", "pnpm run lint:mermaid\n").replace(
        "      - run: pnpm run test", "      - run: pnpm run lint\n      - run: pnpm run test"
    )
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [
        fail(
            "ts ci steps run out of canonical order; expected ['pnpm install --frozen-lockfile', "
            "'pnpm run lint:workflows', 'pnpm run knip', "
            "'pnpm run typecheck', 'pnpm run lint', 'prettier --check', 'pnpm run test']"
        )
    ]


def test_8_5_4_requires_one_canonical_command_per_ci_step(run_ci_sequence: RunCiSequence) -> None:
    ci = _TS_CI.replace(
        "      - run: pnpm run lint\n      - run: pnpm exec prettier --check .",
        "      - run: |\n          pnpm run lint\n          pnpm exec prettier --check .",
    )
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [
        fail("ts ci is missing `pnpm run lint`"),
        fail("ts ci is missing `prettier --check`"),
    ]


@pytest.mark.parametrize(
    "command",
    [
        "pnpm run lint || true",
        "pnpm run lint &",
        "false && pnpm run lint",
        "pnpm run lint && true",
        "if true; then set +e; fi; pnpm run lint",
    ],
)
def test_8_5_5_rejects_skipped_background_or_chained_commands(run_ci_sequence: RunCiSequence, command: str) -> None:
    result = run_ci_sequence(ts=True, ci=_TS_CI.replace("pnpm run lint\n", command + "\n"))
    assert result.findings == [fail("ts ci is missing `pnpm run lint`")]


@pytest.mark.parametrize("missing", ["", "rumdl check", "pnpm run lint:workflows"])
def test_8_6_1_requires_install_and_markdown_checks_for_tooling_only_manifests(
    run_check_with_files: RunCheckWithFiles, missing: str
) -> None:
    ci = (
        f"jobs:\n  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
        "      - uses: actions/checkout@v7\n      - uses: ./apps/action-setup-pm\n"
        "      - run: pnpm run lint:workflows\n"
    )
    if missing == "pnpm run lint:workflows":
        ci = ci.replace("      - run: pnpm run lint:workflows\n", "")
    if missing != "rumdl check":
        ci += "      - run: uv run --locked rumdl check\n"
    result = run_check_with_files(
        CHECK_ID,
        {
            "package.json": "{}",
            "pyproject.toml": "[tool.uv]\npackage = false\n",
            ".github/workflows/ci.yml": _CI_HEADER + ci + _FINAL_CHECK,
        },
    )
    language = "ts" if missing.startswith("pnpm") else "python"
    assert result.findings == ([fail(f"{language} ci is missing `{missing}`")] if missing else [SEQUENCE_PASS])


def test_8_6_2_requires_python_quality_steps_for_stub_only_packages(run_check_with_files: RunCheckWithFiles) -> None:
    result = run_check_with_files(
        CHECK_ID,
        {
            "app.pyi": "",
            "pyproject.toml": "[project]\nname = 'sample-stubs'\nversion = '0.0.0'\n",
            ".github/workflows/ci.yml": _CI_HEADER + _PY_CI.replace("      - run: uv run --locked pyrefly check\n", ""),
        },
    )
    assert result.findings == [fail("python ci is missing `pyrefly check`")]


@pytest.mark.parametrize("path", ["eslint.config.ts", "vitest.config.ts"])
def test_8_6_3_requires_typescript_quality_steps_for_executable_tool_configuration(
    run_check_with_files: RunCheckWithFiles, path: str
) -> None:
    result = run_check_with_files(
        CHECK_ID,
        {
            path: "export default {};\n",
            "package.json": "{}",
            ".github/workflows/ci.yml": _CI_HEADER
            + (
                f"jobs:\n  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
                "      - uses: actions/checkout@v7\n"
                "      - uses: ./apps/action-setup-pm\n      - run: pnpm run lint:workflows\n"
                "      - run: pnpm exec prettier --check .\n"
            )
            + _FINAL_CHECK,
        },
    )
    assert result.findings == [
        fail(f"ts ci is missing `pnpm run {script}`") for script in ("knip", "typecheck", "lint", "test")
    ]


def test_8_6_4_does_not_require_prettier_for_javascript_tool_configuration(
    run_check_with_files: RunCheckWithFiles,
) -> None:
    result = run_check_with_files(
        CHECK_ID,
        {
            "eslint.config.js": "export default {};\n",
            "package.json": "{}",
            ".github/workflows/ci.yml": _CI_HEADER
            + (
                f"jobs:\n  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n"
                "      - uses: actions/checkout@v7\n      - uses: ./apps/action-setup-pm\n"
                "      - run: pnpm run lint:workflows\n"
            )
            + _FINAL_CHECK,
        },
    )
    assert result.findings == [SEQUENCE_PASS]


@pytest.mark.parametrize("option", ["--min-severity error", "--min-severity=error", "--min-severity=warn"])
def test_8_5_6_rejects_pyrefly_warning_threshold_overrides(run_ci_sequence: RunCiSequence, option: str) -> None:
    result = run_ci_sequence(python=True, ci=_PY_CI.replace("pyrefly check", f"pyrefly check {option}"))

    assert result.findings == [fail("python ci is missing `pyrefly check`")]


@pytest.mark.parametrize(
    "action",
    [
        "./apps/action-setup-pm",
        "./apps/action-setup-pm\n        with: {install-dependencies: true}",
        "zyplux/zyplux/apps/action-setup-pm@main\n        with: {install-dependencies: 'true'}",
        "zyplux/zyplux/apps/action-setup-pm@abc123",
    ],
)
def test_8_7_1_accepts_both_locked_installs_from_the_shared_action(run_ci_sequence: RunCiSequence, action: str) -> None:
    ci = _TS_CI.removesuffix(_FINAL_CHECK).replace("./apps/action-setup-pm", action)
    ci += _PY_CI.split(
        "      - uses: actions/checkout@v7\n      - uses: ./apps/action-setup-pm\n"
        "      - run: pnpm run lint:workflows\n",
        1,
    )[1]
    result = run_ci_sequence(ts=True, python=True, ci=ci)
    assert result.findings == [SEQUENCE_PASS]


@pytest.mark.parametrize(
    "setup",
    [
        "run: pnpm install --frozen-lockfile",
        "uses: pnpm/setup@v3\n        with: {require-lockfile: true}",
        "uses: zyplux/zyplux/apps/action-setup-pm@",
        "uses: other/zyplux/apps/action-setup-pm@main",
        "uses: zyplux/zyplux/setup-pm@v1",
        "uses: ./setup-pm",
        "uses: false",
    ],
)
def test_8_7_2_requires_the_shared_action_even_with_a_manual_frozen_install(
    run_ci_sequence: RunCiSequence, setup: str
) -> None:
    ci = _TS_CI.replace("uses: ./apps/action-setup-pm", setup)
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [
        fail(
            "ci.yml must use zyplux/zyplux/apps/action-setup-pm@<ref> "
            "or ./apps/action-setup-pm unconditionally before checks"
        )
    ]


@pytest.mark.parametrize("install", ["", "      - run: pnpm install --frozen-lockfile\n"])
def test_8_7_3_requires_shared_setup_before_quality_checks(run_ci_sequence: RunCiSequence, install: str) -> None:
    ci = _TS_CI.replace("      - uses: ./apps/action-setup-pm\n      - run: pnpm run lint:workflows\n", install)
    ci += "      - uses: ./apps/action-setup-pm\n" + _FINAL_CHECK
    assert run_ci_sequence(ts=True, ci=ci).findings == [
        fail(f"ts ci is missing `{step}`")
        for step in (
            "pnpm run lint:workflows",
            "pnpm run knip",
            "pnpm run typecheck",
            "pnpm run lint",
            "prettier --check",
            "pnpm run test",
        )
    ]


@pytest.mark.parametrize(
    "setting",
    [
        "if: false",
        "if: '${{ inputs.setup }}'",
        "continue-on-error: true",
        "with: {install-dependencies: false}",
        "with: {install-dependencies: 'false'}",
        "with: {install-dependencies: '${{ inputs.install }}'}",
    ],
)
def test_8_7_4_requires_unconditional_successful_setup(run_ci_sequence: RunCiSequence, setting: str) -> None:
    ci = _TS_CI.replace("uses: ./apps/action-setup-pm", f"uses: ./apps/action-setup-pm\n        {setting}")
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [
        fail(
            "ci.yml must use zyplux/zyplux/apps/action-setup-pm@<ref> "
            "or ./apps/action-setup-pm unconditionally before checks"
        )
    ]


@pytest.mark.parametrize(
    ("ci", "message"),
    [
        (
            _TS_CI.replace("  ci:\n", "  prepare:\n")
            + f"  ci:\n    if: {_DRAFT_GUARD}\n{_JOB_CONCURRENCY}    steps:\n      - run: pnpm run test\n",
            (
                "ci.yml must use zyplux/zyplux/apps/action-setup-pm@<ref> "
                "or ./apps/action-setup-pm unconditionally before checks"
            ),
        ),
        (
            _TS_CI.replace(f"if: {_DRAFT_GUARD}", "if: false"),
            _JOB_FAILURE,
        ),
        ("jobs: []", _JOB_FAILURE),
    ],
)
def test_8_7_5_requires_setup_and_checks_in_the_guarded_ci_job(
    run_ci_sequence: RunCiSequence, ci: str, message: str
) -> None:
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [fail(message)]


@pytest.mark.parametrize(
    "ci",
    [
        _TS_CI.replace("      - uses: actions/checkout@v7\n", ""),
        _TS_CI.replace("uses: actions/checkout@v7", "uses: actions/checkout@v7\n        if: false"),
        _TS_CI.replace("actions/checkout@v7", "actions/checkout@"),
        _TS_CI.replace("uses: actions/checkout@v7", "uses: actions/checkout@v7\n        with: {path: source}"),
        _TS_CI.replace("      - uses: actions/checkout@v7\n", "") + "      - uses: actions/checkout@v7\n",
    ],
)
def test_8_7_6_requires_root_checkout_before_shared_setup(run_ci_sequence: RunCiSequence, ci: str) -> None:
    result = run_ci_sequence(ts=True, ci=ci)
    assert result.findings == [
        fail("ci job must check out the repository root with actions/checkout@<ref> before shared setup")
    ]


def test_8_7_7_accepts_a_ci_display_name_on_another_job_id(run_ci_sequence: RunCiSequence) -> None:
    ci = _TS_CI.replace("  ci:\n", "  checks:\n    name: ci\n")
    assert run_ci_sequence(ts=True, ci=ci).findings == [SEQUENCE_PASS]


@pytest.mark.parametrize("path", ["", ".", "./"])
def test_8_7_8_accepts_explicit_root_checkout_paths(run_ci_sequence: RunCiSequence, path: str) -> None:
    ci = _TS_CI.replace("uses: actions/checkout@v7", f"uses: actions/checkout@v7\n        with: {{path: '{path}'}}")
    assert run_ci_sequence(ts=True, ci=ci).findings == [SEQUENCE_PASS]


@pytest.mark.parametrize("needs", ["prepare", "[prepare]"])
def test_8_7_9_rejects_ci_job_prerequisites(run_ci_sequence: RunCiSequence, needs: str) -> None:
    ci = _TS_CI.replace("  ci:\n", f"  ci:\n    needs: {needs}\n")
    assert run_ci_sequence(ts=True, ci=ci).findings == [fail(_JOB_FAILURE)]


@pytest.mark.parametrize("condition", [_DRAFT_GUARD, "${{ " + _DRAFT_GUARD + " }}"])
def test_8_8_1_accepts_the_exact_draft_guard_with_optional_expression_delimiters(
    run_ci_sequence: RunCiSequence, condition: str
) -> None:
    ci = _TS_CI.replace(_DRAFT_GUARD, condition)
    assert run_ci_sequence(ts=True, ci=ci).findings == [SEQUENCE_PASS]


@pytest.mark.parametrize(
    "condition",
    [
        None,
        "true",
        "false",
        "${{ !github.event.pull_request.draft }}",
        "github.event_name == 'workflow_dispatch'",
        _DRAFT_GUARD + " || true",
        _DRAFT_GUARD + " && github.actor == 'maintainer'",
        "${{ " + _DRAFT_GUARD,
    ],
)
def test_8_8_2_rejects_missing_or_unrelated_ci_job_conditions(
    run_ci_sequence: RunCiSequence, condition: str | None
) -> None:
    guard = f"    if: {_DRAFT_GUARD}\n"
    ci = _TS_CI.replace(guard, f"    if: {condition}\n" if condition is not None else "")
    assert run_ci_sequence(ts=True, ci=ci).findings == [fail(_JOB_FAILURE)]


@pytest.mark.parametrize("setting", ["continue-on-error: true", "continue-on-error: '${{ inputs.ignore }}'"])
def test_8_8_3_rejects_failure_tolerance_in_the_guarded_ci_job(run_ci_sequence: RunCiSequence, setting: str) -> None:
    ci = _TS_CI.replace("  ci:\n", f"  ci:\n    {setting}\n")
    assert run_ci_sequence(ts=True, ci=ci).findings == [fail(_JOB_FAILURE)]


@pytest.mark.parametrize("event", ["opened", "synchronize", "reopened", "ready_for_review"])
def test_8_8_4_requires_pull_request_events_for_draft_transitions(
    run_check_with_files: RunCheckWithFiles, event: str
) -> None:
    ci = _CI_HEADER.replace(event, "edited") + _TS_CI
    result = run_check_with_files(CHECK_ID, {"package.json": "{}", ".github/workflows/ci.yml": ci})
    assert result.findings == [
        fail("ci.yml pull_request.types must include opened, ready_for_review, reopened, synchronize")
    ]


@pytest.mark.parametrize(
    "concurrency",
    [
        "",
        "concurrency: ci-${{ github.ref }}\n",
        "concurrency: {group: wrong, cancel-in-progress: true}\n",
        "concurrency: {group: 'ci-${{ github.ref }}', cancel-in-progress: false}\n",
    ],
)
def test_8_8_5_requires_workflow_cancellation_for_the_same_pull_request(
    run_check_with_files: RunCheckWithFiles, concurrency: str
) -> None:
    job_concurrency = "".join(f"    {line}\n" for line in concurrency.splitlines())
    ci = _CI_HEADER + _TS_CI.replace(_JOB_CONCURRENCY, job_concurrency)
    result = run_check_with_files(CHECK_ID, {"package.json": "{}", ".github/workflows/ci.yml": ci})
    assert result.findings == [
        fail("ci job must use concurrency group ci-${{ github.ref }} with cancel-in-progress: true")
    ]


@pytest.mark.parametrize("setting", ["if: false", "if: '${{ inputs.lint }}'", "continue-on-error: true"])
def test_8_8_6_requires_successful_unconditional_checks_inside_the_guarded_job(
    run_ci_sequence: RunCiSequence, setting: str
) -> None:
    ci = _TS_CI.replace("run: pnpm run lint\n", f"run: pnpm run lint\n        {setting}\n")
    assert run_ci_sequence(ts=True, ci=ci).findings == [fail("ts ci is missing `pnpm run lint`")]


def test_8_8_7_rejects_pull_request_target_alongside_pull_request(run_check_with_files: RunCheckWithFiles) -> None:
    ci = _CI_HEADER.replace("  workflow_dispatch:", "  pull_request_target:\n  workflow_dispatch:") + _TS_CI
    result = run_check_with_files(CHECK_ID, {"package.json": "{}", ".github/workflows/ci.yml": ci})
    assert result.findings == [fail("ci.yml must use pull_request instead of pull_request_target for draft-aware CI")]


def test_8_8_8_rejects_workflow_concurrency_even_with_guarded_job_concurrency(
    run_check_with_files: RunCheckWithFiles,
) -> None:
    ci = _CI_HEADER + "concurrency: ci-${{ github.ref }}\n" + _TS_CI
    result = run_check_with_files(CHECK_ID, {"package.json": "{}", ".github/workflows/ci.yml": ci})
    assert result.findings == [fail("ci.yml must put concurrency on the guarded ci job, not the workflow")]


@pytest.mark.parametrize(
    ("lint_script", "eslint_command", "is_valid"),
    [
        ("lint:eslint", "eslint . --cache", True),
        ("lint:eslint", "eslint . --fix", False),
        ("lint:eslint", "eslint . --fix=true", False),
        ("lint:eslint", "eslint . --fix-dry-run=true", False),
        ("lint:eslint", "eslint . --fix=false --fix-dry-run=false", True),
        ("lint", "eslint . --cache", True),
        ("lint", "eslint . --cache || true", False),
        ("lint", "echo eslint .", False),
    ],
)
def test_8_5_7_verifies_typecheck_and_lint_in_pnpm_scripts(
    run_check_with_files: RunCheckWithFiles,
    lint_script: str,
    eslint_command: str,
    *,
    is_valid: bool,
) -> None:
    ci = _TS_CI.replace("pnpm run typecheck\n", "pnpm run typecheck:ts --force\n").replace(
        "pnpm run lint\n", f"pnpm run {lint_script}\n"
    )
    scripts = {"typecheck:ts": "pnpm --filter email run build && tsc --build", lint_script: eslint_command}
    result = run_check_with_files(
        CHECK_ID,
        {
            "app.ts": "console.log(1);",
            "package.json": json.dumps({"scripts": scripts}),
            ".github/workflows/ci.yml": _CI_HEADER + ci,
        },
    )

    assert result.problems == ([] if is_valid else [fail("ts ci is missing `pnpm run lint`")])


@pytest.mark.parametrize(
    "ending",
    [
        "",
        "uv run cerberus",
        "uv run --no-sync cerberus",
        "uv run --locked cerberus --smoke",
        "uv run --locked cerberus --fix",
        "uv run --locked cerberus --check tsc",
        "uv run --locked cerberus stats",
        "uv run --locked cerberus pre-commit",
        "uv run --locked cerberus || true",
        "uv run --locked cerberus\n        if: false",
        "uv run --locked cerberus\n      - run: pnpm run test",
    ],
)
def test_8_9_1_ci_finishes_with_full_locked_validation(run_ci_sequence: RunCiSequence, ending: str) -> None:
    ci = _PY_CI.removesuffix(_FINAL_CHECK) + f"      - run: {ending}\n"
    ci += "  publish:\n    steps:\n" + _FINAL_CHECK
    assert run_ci_sequence(python=True, ci=ci).findings == [fail("ci must finish with `uv run --locked cerberus`")]


@pytest.mark.parametrize("suffix", ["", " --smoke", " && pnpm run test", " || true"])
def test_8_9_2_shared_ci_scripts_finish_with_full_locked_validation(
    run_check_with_files: RunCheckWithFiles, suffix: str
) -> None:
    ci = _TS_CI.split("      - run:", 1)[0] + "      - run: pnpm run check:ci\n"
    script = f"pnpm run lint:workflows && uv run --locked cerberus{suffix}"
    files = {
        ".github/workflows/ci.yml": _CI_HEADER + ci,
        "package.json": json.dumps({"scripts": {"check:ci": script}}),
    }
    result = run_check_with_files(CHECK_ID, files)
    assert bool(result.problems) == bool(suffix)


@pytest.mark.parametrize("invocation", ["uv run cerberus --smoke", "uv run --no-sync deployment-inputs validate"])
def test_8_9_3_extra_python_checks_use_the_lockfile(run_ci_sequence: RunCiSequence, invocation: str) -> None:
    ci = _PY_CI.removesuffix(_FINAL_CHECK) + f"      - run: {invocation}\n" + _FINAL_CHECK
    assert run_ci_sequence(python=True, ci=ci).findings == [fail("CI Python commands must use `uv run --locked`")]
