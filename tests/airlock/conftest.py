from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from cli_fixture import Response
from release_fixture import ContainerPublication, ReleaseFixture, prepared_release, release

if TYPE_CHECKING:
    from cli_fixture import Command, Request

__all__ = ["prepared_release", "release"]


@pytest.fixture
def container(release: ReleaseFixture) -> ContainerPublication:
    publication = ContainerPublication(release.container())

    def push(call: Command) -> str:
        publication.builds += 1
        digest = publication.digest

        Path(call.argv[call.argv.index("--digestfile") + 1]).write_text(
            digest if digest is not None else f"sha256:{str(publication.builds) * 64}\n", encoding="utf-8"
        )
        return ""

    def read_manifest(_: Request) -> Response:
        return Response(status=200 if publication.builds and publication.is_published else 404)

    def upload(call: Command) -> str:

        publication.manifest = Path(call.argv[3]).read_text(encoding="utf-8")
        return ""

    release.on("podman push --digestfile", push)
    release.on("gh release upload", upload)
    release.serve("https://ghcr.io/v2/", read_manifest)
    return publication
