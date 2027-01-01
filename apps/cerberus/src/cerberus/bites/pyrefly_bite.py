"""Require strict standalone Pyrefly settings for source and tests."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any

from cerberus.models import CheckResult, Repo, Scope
from cerberus.shared.external_tools import python_tool_config
from cerberus.shared.source_classification.source_languages import SOURCE_SUFFIXES, has_source
from cerberus.shared.syntax_parsers.toml_tables import parse_toml

if TYPE_CHECKING:
    from cerberus.shared.repository.context import Context
    from cerberus.shared.source_classification.source_oracle import SourceOracle

ID = "pyrefly"
SUMMARY = "all code, tests included, type-checks under strict pyrefly with no relaxations"
SCOPE = Scope.CONTENT

PATH = "pyrefly.toml"
REQUIRED_PRESET = "strict"
_REQUIRED_EXCLUDE_OVERRIDES = {"disable-project-excludes-heuristics": True, "use-ignore-files": False}

_TESTS_TOP = "tests"
_NAMESPACE_DEPTH = 2


def _python_roots(paths: list[str], source: SourceOracle) -> tuple[set[str], set[str]]:
    production: set[str] = set()
    tests: set[str] = set()
    for path in paths:
        if PurePosixPath(path).suffix not in SOURCE_SUFFIXES["python"]:
            continue
        seg = path.split("/")
        if source.is_test_file(path):
            tests.add(
                "/".join(seg[:_NAMESPACE_DEPTH])
                if seg[0] == _TESTS_TOP and len(seg) > _NAMESPACE_DEPTH
                else str(PurePosixPath(path).parent)
            )
        else:
            root = source.classify(path).root
            src = PurePosixPath(root) / "src"
            production.add(str(src) if PurePosixPath(path).is_relative_to(src) else root)
    return production, tests


def _covered(root: str, includes: list[str]) -> bool:
    target = PurePosixPath(root)
    return any(target == PurePosixPath(e) or PurePosixPath(e) in target.parents for e in includes)


def _weakens(errors: dict[str, Any]) -> bool:
    return any(value is False for value in errors.values())


def _as_list(value: object) -> list[Any]:
    return value if isinstance(value, list) else []


def _check_top_level_errors(config: dict[str, Any], error_kinds: frozenset[str], res: CheckResult) -> None:
    stray = sorted(key for key in config if key in error_kinds)
    if stray:
        res.fail(f"{PATH} sets error kinds at the top level, not under errors: {', '.join(stray)}")
    top_errors = config.get("errors")
    if isinstance(top_errors, dict) and _weakens(top_errors):
        weakened = sorted(key for key, value in top_errors.items() if value is False)
        res.fail(f"top-level errors table weakens strict on all code: {', '.join(weakened)}")


def _check_coverage(config: dict[str, Any], production_roots: set[str], test_roots: set[str], res: CheckResult) -> None:
    includes = _as_list(config.get("project-includes"))
    uncovered = sorted(r for r in production_roots | test_roots if not _covered(r, includes))
    if uncovered:
        res.fail(f"{PATH} project-includes does not cover: {', '.join(uncovered)}")


def _check_exclude_overrides(config: dict[str, Any], res: CheckResult) -> None:
    wrong = sorted(
        f"{key}={config.get(key)!r}"
        for key, required in _REQUIRED_EXCLUDE_OVERRIDES.items()
        if config.get(key) is not required
    )
    if wrong:
        res.fail(
            f"{PATH} must set disable-project-excludes-heuristics = true and use-ignore-files = false"
            f" (otherwise a gitignored agent worktree excludes every project-includes path): {', '.join(wrong)}"
        )


def _check_sub_configs(config: dict[str, Any], res: CheckResult) -> None:
    for sub in _as_list(config.get("sub-config")):
        if not isinstance(sub, dict):
            res.fail(f"{PATH} sub-config entries must be tables; found {sub!r}")
            continue
        errors = sub.get("errors")
        if isinstance(errors, dict) and _weakens(errors):
            glob = sub.get("matches")
            weakened = sorted(key for key, value in errors.items() if value is False)
            res.fail(f"sub-config `{glob}` weakens strict; no relaxations allowed: {', '.join(weakened)}")


def _load_strict_config(repo: Repo, ctx: Context, res: CheckResult) -> dict[str, Any] | None:
    """The parsed pyrefly.toml once it is present, valid, and sets the strict preset.

    Records the failure and returns None when any of those preconditions fails.
    """
    content = ctx.file(repo, PATH)
    if content is None:
        res.fail(f'no {PATH} at repo root (org requires `preset = "{REQUIRED_PRESET}"`)')
        return None
    config = parse_toml(content)
    if config is None:
        res.error(f"could not parse {PATH}")
        return None
    preset = config.get("preset")
    if preset != REQUIRED_PRESET:
        res.fail(f'{PATH} must set `preset = "{REQUIRED_PRESET}"`; found {preset!r}')
        return None
    return config


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    if python_tool_config.load_pyproject(repo, ctx, res, standalone_tool="pyrefly") is None:
        return res

    production_roots, test_roots = _python_roots(ctx.paths(repo), ctx.config.source_oracle)
    if not has_source(repo, ctx, "python") and ctx.file(repo, PATH) is None:
        res.skip("no Python source or pyrefly.toml")
        return res

    config = _load_strict_config(repo, ctx, res)
    if config is None:
        return res

    if "extends" in config:
        res.fail(f"{PATH} must declare its settings directly; `extends` is not supported")

    severity = config.get("min-severity")
    if severity != "warn":
        res.fail(f'{PATH} must set `min-severity = "warn"`; found {severity!r}')

    _check_top_level_errors(config, ctx.config.pyrefly_error_kinds, res)
    _check_coverage(config, production_roots, test_roots, res)
    _check_sub_configs(config, res)
    _check_exclude_overrides(config, res)

    if not res.problems:
        res.ok(f"all code strict, no relaxations ({PATH})")
    return res
