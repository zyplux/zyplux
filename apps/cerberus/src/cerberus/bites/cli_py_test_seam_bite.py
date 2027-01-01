"""Tests and helpers use public interfaces of cli apps."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus.bites.story_tests import python_test_imports
from cerberus.models import CheckResult, Scope

if TYPE_CHECKING:
    from cerberus.models import Repo
    from cerberus.shared.repository.context import Context

ID = "cli_py_test_seam"
SUMMARY = "tests and helpers use public interfaces of CLI apps"
SCOPE = Scope.CONTENT


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    python_test_imports.run_seam_check(repo, ctx, res, python_test_imports.CLI_APPS)
    return res
