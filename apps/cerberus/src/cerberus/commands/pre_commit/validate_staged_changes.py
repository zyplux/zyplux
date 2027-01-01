"""Run checks on the files in the Git index."""

from __future__ import annotations

import os
import shlex
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from cerberus.commands.stats.metrics_report import REPORT_NAME, build_report, list_report_paths, save_report
from cerberus.shared.cerberus_config import config
from cerberus.shared.external_tools import subprocess_runner
from cerberus.shared.github_actions.ci_workflow import CI_CHECK_COMMAND, validate_shared_ci_script
from cerberus.shared.repository.git_commands import checkout_staged_files, list_tracked_paths, run_git
from cerberus.shared.repository.source_files import Repository
from cerberus.shared.source_classification.source_languages import SOURCE_SUFFIXES

if TYPE_CHECKING:
    from cerberus.shared.source_classification.source_oracle import SourceOracle

_WORKSPACE_GRAPH = "WORKSPACE_GRAPH.md"

_PYTHON_CHECKS = (
    ((".py", ".pyi", ".ipynb"), "ruff check --no-fix --force-exclude", "ruff format --check --force-exclude"),
    ((".md", ".markdown", ".mdx"), "rumdl check --no-cache", "rumdl fmt --check"),
)


def _run_check(command: tuple[str, ...], cwd: Path, env: dict[str, str]) -> None:
    sys.stdout.write(f"$ {shlex.join(command)}\n")
    result = subprocess_runner.run(list(command), cwd=cwd, env=env)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode:
        message = f"{command[0]} failed with exit code {result.returncode}"
        raise RuntimeError(message)


def _install_python_workspace(snapshot: Path, env: dict[str, str]) -> Path:
    env.pop("VIRTUAL_ENV", None)
    venv = snapshot / ".venv"
    env["UV_PROJECT_ENVIRONMENT"] = str(venv)
    _run_check(("uv", "sync", "--offline", "--locked", "--all-packages", "--all-groups"), snapshot, env)
    return venv / "bin"


def _run_fast_checks(root: Path, snapshot: Path, tracked: list[str], env: dict[str, str]) -> None:
    env["GIT_CEILING_DIRECTORIES"] = str(snapshot.parent)
    (snapshot / "node_modules").symlink_to(root / "node_modules", target_is_directory=True)
    # pnpm records the workspace path. Reuse the checkout's install in the temporary directory.
    env["PNPM_CONFIG_VERIFY_DEPS_BEFORE_RUN"] = "false"
    names = run_git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    files = [name for name in names.split("\0") if name and (snapshot / name).is_file(follow_symlinks=False)]
    if files and any(name.endswith(tuple(SOURCE_SUFFIXES["typescript"])) for name in tracked):
        _run_check(("pnpm", "exec", "prettier", "--check", "--ignore-unknown", "--", *files), snapshot, env)

    tools = None
    for suffixes, *checks in _PYTHON_CHECKS:
        if selected := [name for name in files if name.endswith(suffixes)]:
            tools = tools or _install_python_workspace(snapshot, env)
            for check in checks:
                tool, *args = check.split()
                _run_check((str(tools / tool), *args, "--", *selected), snapshot, env)

    if rust_files := [name for name in files if name.endswith(".rs")]:
        _run_check(
            ("rustfmt", "--check", "--edition", "2024", "--config", "skip_children=true", "--", *rust_files),
            snapshot,
            env,
        )


def _prepare_ci_repository(root: Path, snapshot: Path, env: dict[str, str]) -> None:
    # The staged files are already present. Supply only Git history and an independent index.
    clone = snapshot.with_name("history")
    run_git(root, "clone", "--quiet", "--shared", "--no-checkout", str(root), str(clone), env=env)
    (clone / ".git").rename(snapshot / ".git")
    if "origin" in run_git(root, "remote").splitlines():
        origin = run_git(root, "remote", "get-url", "origin").strip()
        run_git(snapshot, "remote", "set-url", "origin", origin, env=env)
    run_git(snapshot, "add", "--force", "--all", env=env)


def _run_ci_checks(root: Path, snapshot: Path, env: dict[str, str]) -> None:
    validate_shared_ci_script(Repository(snapshot))
    for name in (".npmrc", ".pnpmfile.cjs", ".pnpmfile.mjs"):
        if (root / name).exists() or (snapshot / name).exists():
            message = f"Unexpected {name} in full CI mode"
            raise RuntimeError(message)
    _prepare_ci_repository(root, snapshot, env)
    _run_check(("pnpm", "install", "--offline", "--frozen-lockfile", "--ignore-scripts"), snapshot, env)
    _install_python_workspace(snapshot, env)
    _run_check(CI_CHECK_COMMAND, snapshot, env)


def _generate_workspace_graph(
    root: Path, snapshot: Path, tracked: list[str], oracle: SourceOracle, env: dict[str, str]
) -> str:
    graph = snapshot / _WORKSPACE_GRAPH
    graph.unlink(missing_ok=True)
    sources = snapshot.parent / "source-snapshot.json"
    files = [name for name in tracked if (snapshot / name).is_file(follow_symlinks=False)]
    sources.write_text(oracle.serialize_classifications(files), encoding="utf-8")
    cz = root / "node_modules/.bin/cz"
    _run_check((str(cz), "workspace-graph", "--source-snapshot", str(sources)), snapshot, env)
    return graph.read_text(encoding="utf-8")


def validate_staged_changes(root: Path) -> None:
    git_vars = run_git(root, "rev-parse", "--local-env-vars").splitlines()
    env = {key: value for key, value in os.environ.items() if key not in git_vars}
    # Keep offline installs on the checkout's filesystem so pnpm uses the same package store.
    git_dir = run_git(root, "rev-parse", "--absolute-git-dir").strip()
    with TemporaryDirectory(dir=git_dir, prefix="cerberus-") as folder:
        snapshot = Path(folder) / "staged"
        snapshot.mkdir()
        checkout_staged_files(root, snapshot)
        settings = config.load(repo_root=snapshot)
        tracked = list_tracked_paths(root)
        if not settings.pre_commit_matches_ci:
            _run_fast_checks(root, snapshot, tracked, env)
        # Fast checks are read-only. CI commands may rewrite the files being measured.
        reports = {}
        if settings.pre_commit_stage_workspace_graph:
            reports[_WORKSPACE_GRAPH] = _generate_workspace_graph(root, snapshot, tracked, settings.source_oracle, env)
            if _WORKSPACE_GRAPH not in tracked:
                tracked.append(_WORKSPACE_GRAPH)
        if settings.pre_commit_stage_stats:
            reports[REPORT_NAME] = build_report(snapshot, list_report_paths(tracked), root.name, settings.source_oracle)
        if settings.pre_commit_matches_ci:
            if REPORT_NAME in reports:
                save_report(snapshot / REPORT_NAME, reports[REPORT_NAME])
            _run_ci_checks(root, snapshot, env)
    if reports:
        for name, content in reports.items():
            save_report(root / name, content)
        run_git(root, "add", "--", *reports)
