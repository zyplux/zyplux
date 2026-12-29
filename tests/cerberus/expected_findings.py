"""Build expected findings for bite assertions."""

from functools import partial

from cerberus import models

ok = partial(models.Finding, models.Status.PASS)
fail = partial(models.Finding, models.Status.FAIL)
skip = partial(models.Finding, models.Status.SKIP)
error = partial(models.Finding, models.Status.ERROR)
