"""Check that TypeScript story criteria and Vitest test IDs agree."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus.bites.story_tests import typescript_story_docs
from cerberus.models import CheckResult, Repo, Scope

if TYPE_CHECKING:
    from cerberus.shared.repository.context import Context

ID = "story_tests_lockstep_ts"
SUMMARY = "TypeScript stories pair with numeric or prefixed criteria in their own directories"
SCOPE = Scope.CONTENT


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    typescript_story_docs.run_story_check(repo, ctx, res)
    return res
