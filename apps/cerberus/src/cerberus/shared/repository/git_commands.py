"""Read Git history and check out staged files."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cerberus.shared.external_tools import subprocess_runner

if TYPE_CHECKING:
    from pathlib import Path


class GitHistoryUnavailableError(RuntimeError):
    """Git history could not be read — git failed or is absent."""


def run_git(root: Path, *args: str, env: dict[str, str] | None = None) -> str:
    try:
        result = subprocess_runner.run(["git", "-C", str(root), *args], env=env)
    except subprocess_runner.ToolNotFoundError as exc:
        raise GitHistoryUnavailableError(str(exc)) from exc
    if result.returncode:
        raise GitHistoryUnavailableError(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout


def list_tracked_paths(root: Path) -> list[str]:
    return run_git(root, "ls-files", "--cached", "-z").split("\0")[:-1]


def checkout_staged_files(root: Path, destination: Path) -> None:
    if run_git(root, "ls-files", "--unmerged", "-z"):
        message = "Resolve index conflicts before checking staged files"
        raise ValueError(message)
    run_git(root, "checkout-index", "--all", f"--prefix={destination}/")
