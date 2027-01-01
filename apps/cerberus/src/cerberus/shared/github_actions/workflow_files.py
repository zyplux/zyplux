"""Discover GitHub Actions workflow files in the checkout."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cerberus.shared.repository.source_files import Repository

_WORKFLOW_DIRECTORY = Path(".github/workflows")
_WORKFLOW_SUFFIXES = (".yml", ".yaml")
CI_WORKFLOW_PATH = _WORKFLOW_DIRECTORY / "ci.yml"


def find_ci_workflow(source: Repository) -> str | None:
    for suffix in _WORKFLOW_SUFFIXES:
        content = source.file(CI_WORKFLOW_PATH.with_suffix(suffix).as_posix())
        if content is not None:
            return content
    return None


def load_workflow_files(source: Repository) -> dict[Path, str]:
    return {
        path: content
        for path in source.list_directory_files(_WORKFLOW_DIRECTORY)
        if path.suffix in _WORKFLOW_SUFFIXES and (content := source.file(path.as_posix())) is not None
    }
