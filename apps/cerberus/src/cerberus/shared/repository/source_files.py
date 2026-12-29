"""Read and write checkout files and retrieve Git history."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cerberus.models import Repo
from cerberus.shared.external_tools import subprocess_runner

if TYPE_CHECKING:
    from collections.abc import Callable


class GitHistoryUnavailableError(RuntimeError):
    """Git history could not be read — git failed or is absent."""


class Repository:
    """Reads a single repo from a working-tree checkout on disk."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._cache: dict[object, Any] = {}

    def _cached[T](self, key: object, producer: Callable[[], T]) -> T:
        if key not in self._cache:
            self._cache[key] = producer()
        return self._cache[key]

    def get_repo(self) -> Repo:
        slug = os.environ.get("GITHUB_REPOSITORY", "")
        name = slug.split("/", 1)[1] if "/" in slug else self.root.resolve().name
        return Repo(name=name)

    def file(self, path: str) -> str | None:
        return self._cached(("file", path), lambda: self._read_file(path))

    def _read_file(self, path: str) -> str | None:
        try:
            return (self.root / path).read_text()
        except OSError:
            return None

    def list_paths(self) -> list[str]:
        return self._cached("paths", self._current_paths)

    def _current_paths(self) -> list[str]:
        paths = self._list_git_paths()
        return paths if paths is not None else self._walk_files()

    def _list_git_paths(self) -> list[str] | None:
        """Existing tracked and untracked files using Git's standard exclusions."""
        try:
            result = subprocess_runner.run([
                "git",
                "-C",
                str(self.root),
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "-z",
            ])
        except subprocess_runner.ToolNotFoundError:
            return None
        if result.returncode != 0:
            return None
        return sorted(path for path in result.stdout.split("\0") if path and (self.root / path).is_file())

    def _git(self, args: list[str]) -> str:
        try:
            result = subprocess_runner.run(["git", "-C", str(self.root), *args])
        except subprocess_runner.ToolNotFoundError as exc:
            raise GitHistoryUnavailableError(str(exc)) from exc
        if result.returncode != 0:
            raise GitHistoryUnavailableError(result.stderr.strip() or f"git {args[0]} failed")
        return result.stdout

    def file_at_ref(self, ref: str, path: str) -> str | None:
        return self._cached(("git", ref, path), lambda: self._read_revision(ref, path))

    def _read_revision(self, ref: str, path: str) -> str | None:
        if not self._git(["ls-tree", "--name-only", ref, "--", path]).strip():
            return None
        return self._git(["show", f"{ref}:{path}"])

    def list_tags(self) -> list[str]:
        return self._git(["for-each-ref", "--format=%(refname:lstrip=2)", "refs/tags"]).splitlines()

    def _walk_files(self) -> list[str]:
        skip = {"node_modules", ".git", ".venv", "dist", ".output", "__pycache__"}
        out: list[str] = []
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [name for name in dirnames if name not in skip]
            base = Path(dirpath)
            out.extend((base / name).relative_to(self.root).as_posix() for name in filenames)
        return sorted(out)

    def write_file(self, path: str, content: str) -> None:
        (self.root / path).write_text(content)
        self._cache["file", path] = content
        self._cache.pop("paths", None)
        self._cache.pop(("directory", Path(path).parent), None)

    def list_directory_files(self, directory: Path) -> list[Path]:
        def list_files() -> list[Path]:
            folder = self.root / directory
            if not folder.is_dir():
                return []
            return sorted(directory / entry.name for entry in folder.iterdir() if entry.is_file())

        return self._cached(("directory", directory), list_files)
