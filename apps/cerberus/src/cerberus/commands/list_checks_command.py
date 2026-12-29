"""Display registered bites and their scope."""

from __future__ import annotations

from rich.table import Table

from cerberus.bites import registry
from cerberus.commands.presentation.console import console
from cerberus.models import Scope


def list_checks() -> None:
    """List every bite, its scope, and whether it runs in smoke mode."""
    table = Table(title="cerberus bites")
    table.add_column("id", no_wrap=True)
    table.add_column("scope")
    table.add_column("smoke")
    table.add_column("verifies")
    scope_label = {
        Scope.CONTENT: "content",
        Scope.GIT_HISTORY: "git-history",
    }
    for chk in registry.ALL:
        table.add_row(chk.id, scope_label[chk.scope], "yes" if chk.is_smoke else "", chk.summary)
    console.print(table)
