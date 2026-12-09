"""Build and check the npm archive used by Airlock."""

from __future__ import annotations

from typing import TYPE_CHECKING

from airlock import proc
from airlock.contracts import NpmPackage

if TYPE_CHECKING:
    from pathlib import Path

    from airlock.contracts import ReleaseTarget


def pack_npm(target: ReleaseTarget, archive: Path) -> None:
    directory = target.directory
    scripts = NpmPackage.model_validate_json((directory / "package.json").read_bytes()).scripts
    if {"prepublishOnly", "publish", "postpublish"}.intersection(scripts):
        msg = f"{target.package_name}: publish-only hooks are unsupported; use build or a packing hook"
        raise ValueError(msg)
    if "build" in scripts and not {"prepack", "prepare"}.intersection(scripts):
        proc.run("pnpm", "run", "build", cwd=directory)
    proc.run("pnpm", "pack", "--out", str(archive), cwd=directory)

    root = proc.find_root(directory)
    manifest = root / "package.json"
    if manifest.is_file() and "lint:package" in NpmPackage.model_validate_json(manifest.read_bytes()).scripts:
        proc.run("pnpm", "run", "lint:package", str(archive), cwd=root)
