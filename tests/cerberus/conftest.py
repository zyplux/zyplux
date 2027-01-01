"""Register shared fixtures for Cerberus tests."""

from code_metrics_fixtures import metrics_encoding, report_repo
from release_fixture import release
from seam_fixtures import (
    fake_proc,
    fake_registry,
    no_git,
    npm_tool_pins,
    npm_tool_spec,
    rumdl_canonical,
    run_check_on_disk,
    run_check_with_files,
    run_check_with_workflows,
)

__all__ = [
    "fake_proc",
    "fake_registry",
    "metrics_encoding",
    "no_git",
    "npm_tool_pins",
    "npm_tool_spec",
    "release",
    "report_repo",
    "rumdl_canonical",
    "run_check_on_disk",
    "run_check_with_files",
    "run_check_with_workflows",
]
