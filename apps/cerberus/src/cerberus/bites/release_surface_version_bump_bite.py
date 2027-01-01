"""Require a version bump when published release inputs change."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus.bites.releases.release_version_policy import check_release_surface
from cerberus.models import CheckResult, Scope

if TYPE_CHECKING:
    from cerberus.models import Repo
    from cerberus.shared.repository.context import Context

ID = "release_surface_version_bump"
SUMMARY = "a published target's version is bumped by exactly one step whenever its release contents change"
SCOPE = Scope.GIT_HISTORY


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    if ctx.file(repo, "airlock_targets.toml") is None:
        res.skip("no airlock_targets.toml — repo publishes nothing")
        return res
    res.findings.extend(check_release_surface(repo, ctx))
    return res
