"""Apply workspace prerequisites and package checks to a repository."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus.models import CheckResult
from cerberus.shared.workspace_packages.npm_packages import list_packages

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from cerberus.models import Repo
    from cerberus.shared.repository.context import Context
    from cerberus.shared.workspace_packages.npm_packages import PackageInfo


def load_workspace_manifest(repo: Repo, ctx: Context, check: CheckResult) -> str | None:
    manifest = ctx.file(repo, "package.json")
    if manifest is None:
        check.skip("no package.json")
        return None
    if ctx.file(repo, "pnpm-workspace.yaml") is None:
        check.skip("not a workspace")
        return None
    return manifest


def run_package_policy(
    repo: Repo, ctx: Context, check_id: str, inspect: Callable[[str, PackageInfo], Iterable[str]]
) -> CheckResult:
    packages = list_packages(repo, ctx)
    res = CheckResult(check_id, repo.name)
    if not packages:
        res.skip("no named TypeScript workspace packages")
        return res
    for name, package in packages.items():
        for finding in inspect(name, package):
            res.fail(f"{package.directory or '.'}/package.json: {finding}")
    if not res.problems:
        res.ok("workspace package policy holds")
    return res
