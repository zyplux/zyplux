from __future__ import annotations

import os
from functools import partial
from typing import TYPE_CHECKING
from unittest.mock import patch

import httpx
from cerberus import models
from cerberus.bites import bite_registry
from cerberus.bites.release_version_policy import check_release_surface
from cerberus.core import config
from cerberus.core.context import local_context
from cli_fixture import Request

if TYPE_CHECKING:
    from release_fixture import ReleaseFixture


def check_surface(fixture: ReleaseFixture, base: str | None = None) -> list[dict[str, str]]:
    client = httpx.Client

    def respond(request: httpx.Request) -> httpx.Response:
        reply = fixture.respond(Request(str(request.url), request.method, dict(request.headers)))
        if reply.error:
            raise httpx.ReadTimeout(reply.error, request=request)
        return httpx.Response(reply.status, json=reply.body, request=request)

    with (
        patch.dict(os.environ, {**fixture.env, "AIRLOCK_TEST_ENDPOINT": fixture.endpoint}, clear=True),
        patch(
            "airlock.registries.httpx.Client",
            side_effect=partial(client, transport=httpx.MockTransport(respond)),
        ),
    ):
        return [
            {"message": finding.message, "status": finding.status.name.lower()}
            for finding in check_release_surface(
                models.Repo("demo"), local_context(config.load(repo_root=fixture.root), fixture.root), base=base
            )
        ]


def check_readiness(fixture: ReleaseFixture) -> models.CheckResult:
    with patch.dict(os.environ, {**fixture.env, "AIRLOCK_TEST_ENDPOINT": fixture.endpoint}, clear=True):
        return bite_registry.BY_ID["release_readiness"].run(
            models.Repo("demo"), local_context(config.load(), fixture.root)
        )
