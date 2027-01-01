"""Read a YAML document with a mapping at its root."""

from typing import Any

import yaml


def parse_yaml_mapping(content: str) -> dict[str | bool, Any] | None:
    try:
        doc = yaml.safe_load(content)
    except yaml.YAMLError:
        return None
    return doc if isinstance(doc, dict) else None
