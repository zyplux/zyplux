"""Provide repository access and cache file reads across bites."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from cerberus.shared.source_files import Repository

if TYPE_CHECKING:
    from pathlib import Path

    from cerberus.models import Repo
    from cerberus.shared.config import Config


@dataclass
class Context:
    config: Config
    source: Repository
    fix: bool = False
    verbose: bool = False
    config_path: Path | None = None

    def repos(self) -> list[Repo]:
        return [self.source.get_repo()]

    def file(self, _repo: Repo, path: str) -> str | None:
        return self.source.file(path)

    def paths(self, _repo: Repo) -> list[str]:
        return self.source.list_paths()

    def file_at_ref(self, _repo: Repo, ref: str, path: str) -> str | None:
        return self.source.file_at_ref(ref, path)

    def write_file(self, _repo: Repo, path: str, content: str) -> None:
        self.source.write_file(path, content)

    def workflows(self, _repo: Repo) -> dict[str, str]:
        return self.source.workflows()


def local_context(
    config: Config, root: Path, *, fix: bool = False, verbose: bool = False, config_path: Path | None = None
) -> Context:
    return Context(config=config, source=Repository(root), fix=fix, verbose=verbose, config_path=config_path)
