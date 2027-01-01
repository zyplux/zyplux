"""Time each bite and report skipped checks and failures."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from time import monotonic
from typing import TYPE_CHECKING

from cerberus.models import CheckResult
from cerberus.shared.source_classification.source_languages import has_source

if TYPE_CHECKING:
    from cerberus.bites import registry
    from cerberus.models import Repo
    from cerberus.shared.repository.context import Context

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BiteRun:
    result: CheckResult
    elapsed_seconds: float


def _run_check(check: registry.Check, repo: Repo, ctx: Context) -> CheckResult:
    try:
        if check.languages and not any(has_source(repo, ctx, language) for language in check.languages):
            skipped = CheckResult(check.id, repo.name)
            skipped.skip(f"no {' or '.join(check.languages)} source files")
            return skipped
        return check.run(repo, ctx)
    except Exception as exc:
        logger.exception("bite %s crashed for %s", check.id, repo.name)
        crashed = CheckResult(check.id, repo.name)
        crashed.error(f"bite crashed: {exc}")
        return crashed


def time_check(check: registry.Check, repo: Repo, ctx: Context) -> BiteRun:
    started = monotonic()
    result = _run_check(check, repo, ctx)
    return BiteRun(result, monotonic() - started)
