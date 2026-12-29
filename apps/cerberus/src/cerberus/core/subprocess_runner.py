"""Run external commands with captured output and explicit executable lookup."""

from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


class ToolNotFoundError(RuntimeError):
    def __init__(self, tool: str) -> None:
        super().__init__(f"`{tool}` not found on PATH")


def run(
    argv: list[str], cwd: Path | None = None, *, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Run an argument vector directly. Only the explicit pre-commit command runs repository CI instructions."""
    executable = shutil.which(argv[0])
    if executable is None:
        raise ToolNotFoundError(argv[0])
    return subprocess.run([executable, *argv[1:]], capture_output=True, text=True, check=False, cwd=cwd, env=env)
