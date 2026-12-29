"""Register bites in execution order."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from cerberus.bites import (
    catalog_pinned_deps_bite,
    cerberus_schema_bite,
    ci_cerberus_step_bite,
    ci_check_sequence_bite,
    ci_workflow_gate_bite,
    cli_py_test_seam_bite,
    codeowners_coverage_bite,
    consistent_package_export_entries_bite,
    consistent_workspace_project_references_bite,
    explicit_module_side_effects_bite,
    fallow_bite,
    jscpd_bite,
    justfile_bite,
    knip_bite,
    lib_py_test_seam_bite,
    line_length_bite,
    no_worker_filesystem_imports_bite,
    pnpm_release_age_bite,
    pre_commit_bite,
    pyrefly_bite,
    pytest_bite,
    release_readiness_bite,
    release_surface_version_bump_bite,
    ruff_bite,
    rumdl_bite,
    source_oracle_bite,
    story_tests_lockstep_py_bite,
    story_tests_lockstep_ts_bite,
    tool_pins_latest_bite,
    tsc_bite,
    unique_test_ids_bite,
    vitest_bite,
    vitest_coverage_bite,
    workflow_toolchain_only_bite,
    zyplux_deps_latest_bite,
)
from cerberus.shared.cerberus_config import config
from cerberus.shared.repository import context
from cerberus.shared.repository.source_files import Repository

if TYPE_CHECKING:
    from collections.abc import Callable

    from cerberus.models import CheckResult, Repo, Scope
    from cerberus.shared.repository.context import Context
    from cerberus.shared.source_classification.source_languages import Language


@dataclass(frozen=True)
class Check:
    id: str
    summary: str
    scope: Scope
    run: Callable[[Repo, Context], CheckResult]
    languages: tuple[Language, ...] = ()
    is_smoke: bool = True


PYTHON_CHECKS = {
    "cli_py_test_seam",
    "lib_py_test_seam",
}
TYPESCRIPT_CHECKS = {
    "tsc",
    "no_worker_filesystem_imports",
    "vitest_coverage",
    "story_tests_lockstep_ts",
    "fallow",
}


def _list_languages(check_id: str) -> tuple[Language, ...]:
    if check_id in PYTHON_CHECKS:
        return ("python",)
    if check_id in TYPESCRIPT_CHECKS:
        return ("typescript",)
    if check_id == "jscpd":
        return ("python", "typescript")
    return ()


_REQUIRES_GATE_OUTPUTS = {
    no_worker_filesystem_imports_bite,  # Typechecking builds the generated Worker imports.
    fallow_bite,  # The test suite generates coverage used by the CRAP metric.
}


ALL: tuple[Check, ...] = tuple(
    Check(
        module.ID,
        module.SUMMARY,
        module.SCOPE,
        module.run,
        _list_languages(module.ID),
        is_smoke=module not in _REQUIRES_GATE_OUTPUTS,
    )
    for module in (
        cerberus_schema_bite,
        source_oracle_bite,
        justfile_bite,
        ci_workflow_gate_bite,
        ci_check_sequence_bite,
        pre_commit_bite,
        ci_cerberus_step_bite,
        workflow_toolchain_only_bite,
        pyrefly_bite,
        ruff_bite,
        line_length_bite,
        rumdl_bite,
        knip_bite,
        vitest_bite,
        tsc_bite,
        catalog_pinned_deps_bite,
        consistent_package_export_entries_bite,
        explicit_module_side_effects_bite,
        consistent_workspace_project_references_bite,
        no_worker_filesystem_imports_bite,
        vitest_coverage_bite,
        pnpm_release_age_bite,
        unique_test_ids_bite,
        story_tests_lockstep_py_bite,
        story_tests_lockstep_ts_bite,
        cli_py_test_seam_bite,
        lib_py_test_seam_bite,
        release_readiness_bite,
        release_surface_version_bump_bite,
        codeowners_coverage_bite,
        pytest_bite,
        jscpd_bite,
        fallow_bite,
        zyplux_deps_latest_bite,
        tool_pins_latest_bite,
    )
)

BY_ID: dict[str, Check] = {check.id: check for check in ALL}


def list_bites() -> tuple[str, ...]:
    """List available bite IDs in execution order."""
    return tuple(BY_ID)


def run_bite(
    bite_id: str,
    path: Path | Repository = Path(),
    *,
    config_path: Path | None = None,
    fix: bool = False,
    verbose: bool = False,
) -> CheckResult:
    """Run one named rule directly. Unknown IDs raise KeyError."""
    check = BY_ID[bite_id]
    source = path if isinstance(path, Repository) else Repository(path)
    settings = config.load() if bite_id == cerberus_schema_bite.ID else config.load(config_path, repo_root=source.root)
    ctx = context.Context(settings, source, fix=fix, verbose=verbose, config_path=config_path)
    return check.run(source.get_repo(), ctx)
