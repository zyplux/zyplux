"""Share console output settings across commands."""

from __future__ import annotations

from rich.console import Console

console = Console(highlight=False)
err = Console(stderr=True, highlight=False)
