from __future__ import annotations

import os
from functools import partial
from typing import TYPE_CHECKING
from unittest.mock import patch

import httpx
from cerberus import models, run_bite
from cli_fixture import Request

if TYPE_CHECKING:
    from release_fixture import ReleaseFixture


def check_surface(fixture: ReleaseFixture, base: str | None = None) -> list[dict[str, str]]:
    client = httpx.Client
    env = {**fixture.env, "AIRLOCK_TEST_ENDPOINT": fixture.endpoint}
    if base:
        env["GITHUB_BASE_REF"] = base.removeprefix("origin/")

    def respond(request: httpx.Request) -> httpx.Response:
        reply = fixture.respond(Request(str(request.url), request.method, dict(request.headers)))
        if reply.error:
            raise httpx.ReadTimeout(reply.error, request=request)
        return httpx.Response(reply.status, json=reply.body, request=request)

    with (
        patch.dict(os.environ, env, clear=True),
        patch(
            "httpx.Client",
            side_effect=partial(client, transport=httpx.MockTransport(respond)),
        ),
    ):
        return [
            {"message": finding.message, "status": finding.status.name.lower()}
            for finding in run_bite("release_surface_version_bump", fixture.root).findings
        ]


def check_readiness(fixture: ReleaseFixture) -> models.CheckResult:
    with patch.dict(os.environ, {**fixture.env, "AIRLOCK_TEST_ENDPOINT": fixture.endpoint}, clear=True):
        return run_bite("release_readiness", fixture.root)
