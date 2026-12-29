"""Inspect npm package export targets."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any


def build_export_map(exports: object) -> dict[str, Any]:
    if exports is None:
        return {}
    if isinstance(exports, dict) and any(key.startswith(".") for key in exports):
        return exports
    return {".": exports}


def list_targets(target: object) -> list[str]:
    if isinstance(target, str):
        return [target]
    if isinstance(target, dict):
        return [entry for child in target.values() for entry in list_targets(child)]
    if isinstance(target, list):
        return [entry for child in target for entry in list_targets(child)]
    return []


def list_source_targets(exports: object) -> list[str]:
    return [
        target
        for target in list_targets(exports)
        if PurePosixPath(target).suffix in {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"}
    ]
