from __future__ import annotations

import subprocess
from contextlib import chdir
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import httpx
from airlock import poll_wait
from airlock.cli import app
from typer.testing import CliRunner

if TYPE_CHECKING:
    from typer.testing import Result

HTTP_CLIENT = httpx.Client


def run_cli(root: Path, env: dict[str, str], args: tuple[str, ...]) -> Result:
    with HTTP_CLIENT(base_url=env["AIRLOCK_TEST_ENDPOINT"], trust_env=False, timeout=60) as relay:

        def fetch(request: httpx.Request) -> httpx.Response:
            reply = relay.post(
                "/fetch",
                headers={
                    **dict(request.headers),
                    "x-airlock-url": str(request.url),
                    "x-airlock-method": request.method,
                },
            )
            if reply.headers.get("x-airlock-error"):
                raise httpx.ReadTimeout(reply.headers["x-airlock-error"], request=request)
            return httpx.Response(reply.status_code, content=reply.content, request=request)

        def execute(argv: list[str], **options: object) -> subprocess.CompletedProcess[str]:
            response = relay.post(
                "/command",
                json={
                    "program": Path(argv[0]).name,
                    "argv": argv[1:],
                    "cwd": str(options.get("cwd") or Path.cwd()),
                    "stdin": options.get("input") or "",
                    "env": options.get("env") or {},
                },
            )
            response.raise_for_status()
            reply = response.json()
            return subprocess.CompletedProcess(argv, reply["exit_code"], reply["stdout"], reply["stderr"])

        def create_client(*, timeout: float, follow_redirects: bool) -> httpx.Client:
            return HTTP_CLIENT(transport=httpx.MockTransport(fetch), timeout=timeout, follow_redirects=follow_redirects)

        with (
            chdir(root),
            patch.dict("os.environ", env, clear=True),
            patch("httpx.Client", side_effect=create_client),
            patch("subprocess.run", side_effect=execute),
            poll_wait.set(lambda _seconds: None),
        ):
            return CliRunner().invoke(app, list(args), catch_exceptions=False)
