"""Define pnpm's release quarantine and the exact versions of tools run through pnpx."""

from __future__ import annotations

RELEASE_AGE_MINUTES = 1440

NPM_TOOL_PINS: dict[str, str] = {
    "jscpd": "5.5.0",
    "fallow": "4.1.0",
}


def format_spec(tool: str) -> str:
    return f"{tool}@{NPM_TOOL_PINS[tool]}"


def get_tool_pins() -> dict[str, str]:
    """Return the npm versions Cerberus invokes through pnpx."""
    return NPM_TOOL_PINS.copy()
