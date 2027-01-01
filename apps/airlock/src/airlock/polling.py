"""Control polling delays for the current release invocation."""

from contextvars import ContextVar
from time import sleep
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

poll_wait: ContextVar[Callable[[float], None]] = ContextVar("poll_wait", default=sleep)


def wait_before_retry(seconds: float) -> None:
    poll_wait.get()(seconds)
