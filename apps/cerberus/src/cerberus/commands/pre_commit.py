"""Run checks on the files in the Git index."""

from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

import typer

from cerberus.commands.console import err
from cerberus.core import config, context, subprocess_runner
from cerberus.core.ci_workflow import list_ci_checks
from cerberus.core.source_languages import SOURCE_SUFFIXES

if TYPE_CHECKING:
    from collections.abc import Iterator

_STAGED_CHECKS = (
    ((".py", ".pyi", ".ipynb"), "uv run --no-sync ruff check --no-fix --force-exclude"),
    ((".py", ".pyi", ".ipynb"), "uv run --no-sync ruff format --check --force-exclude"),
    ((".md", ".markdown", ".mdx"), "uv run --no-sync rumdl check --no-cache"),
    ((".md", ".markdown", ".mdx"), "uv run --no-sync rumdl fmt --check"),
    ((".rs",), "rustfmt --check --edition 2024 --config skip_children=true"),
)


def _run_git(root: Path, *args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess_runner.run(["git", *args], cwd=root, env=env)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout


def _list_staged_checks(root: Path, snapshot: Path) -> Iterator[tuple[str, ...]]:
    names = _run_git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    files = [name for name in names.split("\0") if name and (snapshot / name).is_file(follow_symlinks=False)]
    typescript = tuple(SOURCE_SUFFIXES["typescript"])
    if files and any(name.endswith(typescript) for name in _run_git(root, "ls-files", "-z").split("\0")):
        yield ("pnpm", "exec", "prettier", "--check", "--ignore-unknown", "--", *files)
    for suffixes, command in _STAGED_CHECKS:
        if selected := [name for name in files if name.endswith(suffixes)]:
            yield (*command.split(), "--", *selected)


def _run_check(command: tuple[str, ...], cwd: Path, env: dict[str, str]) -> None:
    sys.stdout.write(f"$ {shlex.join(command)}\n")
    result = subprocess_runner.run(list(command), cwd=cwd, env=env)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode:
        message = f"{command[0]} failed with exit code {result.returncode}"
        raise RuntimeError(message)


def _validate_package_scripts(root: Path, snapshot: Path) -> None:
    for name in (".npmrc", ".pnpmfile.cjs", ".pnpmfile.mjs"):
        if (root / name).exists() or (snapshot / name).exists():
            message = f"Unexpected {name} in full CI mode"
            raise RuntimeError(message)
    reviewed = json.loads(_run_git(root, "show", "refs/remotes/origin/main:package.json"))["scripts"]
    staged = json.loads((snapshot / "package.json").read_text())["scripts"]
    for scripts in (staged, reviewed):
        scripts.pop("prepare", None)
    if staged != reviewed:
        message = "Staged package scripts differ from origin/main"
        raise RuntimeError(message)


def _run_pre_commit(root: Path) -> None:
    git_dir = _run_git(root, "rev-parse", "--absolute-git-dir").strip()
    with TemporaryDirectory(dir=git_dir, prefix="staged-files-") as folder:
        snapshot = Path(folder)
        git_vars = _run_git(root, "rev-parse", "--local-env-vars").splitlines()
        env = {key: value for key, value in os.environ.items() if key not in git_vars}
        _run_check(("git", "clone", "--quiet", "--shared", "--no-checkout", str(root), folder), root, env)
        if "origin" in _run_git(root, "remote").splitlines():
            origin = _run_git(root, "remote", "get-url", "origin").strip()
            _run_git(snapshot, "remote", "set-url", "origin", origin, env=env)
        _run_git(root, "checkout-index", "--all", f"--prefix={snapshot}/")
        settings = config.load(repo_root=snapshot)
        if settings.pre_commit_matches_ci:
            ctx = context.local_context(settings, snapshot)
            repo = ctx.repos()[0]
            commands = list_ci_checks(repo, ctx)
            _run_check(("git", "add", "--force", "--all"), snapshot, env)
            _validate_package_scripts(root, snapshot)
            _run_check(("pnpm", "install", "--offline", "--frozen-lockfile", "--ignore-scripts"), snapshot, env)
            env.pop("VIRTUAL_ENV", None)
            env["UV_PROJECT_ENVIRONMENT"] = str(snapshot / ".venv")
            _run_check(("uv", "sync", "--offline", "--locked", "--all-packages", "--all-groups"), snapshot, env)
        else:
            (snapshot / "node_modules").symlink_to(root / "node_modules", target_is_directory=True)
            # pnpm records the workspace path. Reuse the checkout's install in the temporary directory.
            env["PNPM_CONFIG_VERIFY_DEPS_BEFORE_RUN"] = "false"
            env["UV_PROJECT_ENVIRONMENT"] = str(root / ".venv")
            commands = list(_list_staged_checks(root, snapshot))
        for command in commands:
            _run_check(command, snapshot, env)


def check_staged_files() -> None:
    """Check staged files or run the repository's CI validation commands on the staged snapshot."""
    try:
        _run_pre_commit(Path.cwd())
    except (OSError, RuntimeError, ValueError) as exc:
        err.print(str(exc), markup=False)
        raise typer.Exit(code=1) from exc
