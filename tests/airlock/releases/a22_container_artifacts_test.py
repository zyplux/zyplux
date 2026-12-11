# @story
from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from cli_fixture import Reply, Response
from release_fixture import PUBLISHED_RELEASE, prepare_publication

if TYPE_CHECKING:
    from cli_fixture import Request
    from release_fixture import ContainerPublication, ReleaseFixture

DIGEST = f"sha256:{'1' * 64}"
MANIFEST_URL = f"https://ghcr.io/v2/zyplux/ci/manifests/{DIGEST}"
GHCR_AUTH_URL = "https://ghcr.io/token?service=ghcr.io&scope=repository:zyplux/ci:pull"


def test_a22_1_1_builds_from_the_declared_dockerfile_and_context_and_uploads_a_digest_pinned_manifest(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.configure("ghcr", 'dockerfile = "containers/ci/Containerfile"\nbuild_context = "."')
    prepare_publication(release)
    release.publish_batch(container.batch)
    assert json.loads(container.manifest) == {"image": f"ghcr.io/zyplux/ci@sha256:{'1' * 64}", "version": "3.4.5"}
    assert release.matching("podman build")[0].argv == [
        "build",
        "--file",
        str(release.root / "containers/ci/Containerfile"),
        "--label",
        "org.opencontainers.image.version=3.4.5",
        "--label",
        "org.opencontainers.image.revision=reviewed-sha",
        "-t",
        "ghcr.io/zyplux/ci:3.4.5",
        str(release.root),
    ]
    assert release.matching("podman push")[0].argv[0:2] == ["push", "--digestfile"]
    assert [call.argv[1] for call in release.matching("gh release")] == ["create", "upload", "edit"]
    assert release.matching("podman logout ghcr.io")


def test_a22_1_2_rebuilds_unfinished_releases_despite_an_existing_image_tag(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.on("gh api graphql", '{"data":{"repository":{"release":{"isDraft":true,"releaseAssets":{"nodes":[]}}}}}')
    release.publish_batch(container.batch)
    release.published(ghcr=True)
    release.on("git rev-parse HEAD", "retry-sha")
    release.publish_batch(container.batch)
    assert f"sha256:{'2' * 64}" in container.manifest
    build_attempts = 2
    assert len(release.matching("podman build")) == build_attempts
    assert "org.opencontainers.image.revision=retry-sha" in release.matching("podman build")[-1].text


@pytest.mark.parametrize(
    ("command", "reply", "reason"),
    [
        ("podman build", Reply(exit_code=1), "command failed"),
        ("podman push", Reply(exit_code=1), "command failed"),
        ("podman push", "", "ENOENT"),
    ],
)
def test_a22_1_3_keeps_releases_unpublished_and_removes_credentials_when_image_publication_fails(
    release: ReleaseFixture, container: ContainerPublication, command: str, reply: Reply | str, reason: str
) -> None:
    release.on(command, reply)
    release.publish_batch(container.batch, error=reason)
    assert not release.matching("gh release")
    assert release.matching("podman logout ghcr.io")


def test_a22_1_4_preserves_a_finalized_release_and_its_manifest(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.published(ghcr=True)
    release.on("gh api graphql", PUBLISHED_RELEASE)
    release.publish_batch(container.batch)
    assert not release.matching("podman|gh release (create|upload|edit)")


def test_a22_1_5_rejects_a_finalized_release_whose_image_is_missing_without_changing_its_manifest(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.published(ghcr=True)
    release.serve(f"https://ghcr.io/v2/zyplux/ci/manifests/sha256:{'1' * 64}", Response(status=404))
    release.on("gh api graphql", PUBLISHED_RELEASE)
    release.plan("ci-image-v3.4.5", error="is missing image")
    release.publish_batch(container.batch, error="published release ci-image-v3.4.5 is missing image")
    assert not release.matching("podman|gh release (create|upload|edit)")


def test_a22_1_6_requires_the_pushed_image_in_the_registry_before_creating_its_release(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    container.is_published = False
    release.publish_batch(
        container.batch, error=f"GHCR manifest HEAD timed out after push for ghcr.io/zyplux/ci@{DIGEST} (HTTP 404)"
    )
    assert [request.url for request in release.requests if request.method == "HEAD"] == [MANIFEST_URL] * 4
    assert len(release.matching("podman push")) == 1
    assert not release.matching("gh release")
    assert release.matching("podman logout ghcr.io")


def test_a22_1_7_leaves_the_release_as_a_draft_when_manifest_upload_fails(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.on("gh release upload", Reply(exit_code=1))
    release.publish_batch(container.batch, error="command failed")
    assert release.matching("gh release create ci-image-v3.4.5 --draft")
    assert not release.matching("gh release edit")
    assert release.matching("podman logout ghcr.io")


@pytest.mark.parametrize("ignorefile", [".dockerignore", ".containerignore"])
def test_a22_1_8_builds_with_the_selected_adjacent_ignore_file(
    release: ReleaseFixture, container: ContainerPublication, ignorefile: str
) -> None:
    release.configure("ghcr", 'dockerfile = "containers/ci/Containerfile"\nbuild_context = "."')
    release.write(".containerignore", "src\n")
    selected = f"containers/ci/{ignorefile}"
    release.write(selected, "docs\n")
    prepare_publication(release)
    release.publish_batch(container.batch)
    command = release.matching("podman build")[0].argv
    assert command[command.index("--file") + 1] == str(release.root / "containers/ci/Containerfile")
    assert command[command.index("--ignorefile") + 1] == str(release.root / selected)
    assert command[-1] == str(release.root)


def test_a22_1_9_publishes_after_the_pushed_digest_becomes_visible(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    statuses = iter((404, 200))

    def read_manifest(request: Request) -> Response:
        assert request.method == "HEAD"
        assert request.url == MANIFEST_URL
        assert container.builds == 1
        return Response(status=next(statuses))

    release.serve(MANIFEST_URL, read_manifest)
    release.publish_batch(container.batch)

    assert [request.url for request in release.requests if request.method == "HEAD"] == [MANIFEST_URL, MANIFEST_URL]
    assert len(release.matching("podman build")) == len(release.matching("podman push")) == 1
    assert json.loads(container.manifest) == {"image": f"ghcr.io/zyplux/ci@{DIGEST}", "version": "3.4.5"}
    assert [call.argv[1] for call in release.matching("gh release")] == ["create", "upload", "edit"]


@pytest.mark.parametrize(("url", "status"), [(GHCR_AUTH_URL, 401), (GHCR_AUTH_URL, 404), (MANIFEST_URL, 403)])
def test_a22_1_10_surfaces_registry_authentication_failures_without_retrying(
    release: ReleaseFixture, container: ContainerPublication, url: str, status: int
) -> None:
    release.serve(url, Response(status=status))
    release.publish_batch(container.batch, error=f"fetch {url} failed: {status}")
    assert sum(request.url == url for request in release.requests) == 1
    assert len(release.matching("podman push")) == 1
    assert not release.matching("gh release")
    assert release.matching("podman logout ghcr.io")


def test_a22_1_11_identifies_the_digest_when_a_manifest_request_times_out(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.serve(MANIFEST_URL, Response(error="read timed out"))
    release.publish_batch(
        container.batch, error=f"GHCR manifest HEAD timed out after push for ghcr.io/zyplux/ci@{DIGEST}: read timed out"
    )
    assert [request.url for request in release.requests if request.method == "HEAD"] == [MANIFEST_URL]
    assert not release.matching("gh release")


@pytest.mark.parametrize(
    "fields",
    [
        'build_context = "../outside"',
        'build_context = "/tmp"',
        'dockerfile = "../Dockerfile"',
        'dockerfile = "/tmp/Dockerfile"',
    ],
)
def test_a22_2_1_requires_repository_relative_build_paths(
    release: ReleaseFixture, container: ContainerPublication, fields: str
) -> None:
    release.configure("ghcr", fields)
    release.publish_batch(container.batch, error="release paths must be repository-relative")
    assert not release.matching("podman")


@pytest.mark.parametrize("fields", ['artifact_command = ["custom-builder"]', 'assets = ["custom.json"]'])
def test_a22_2_2_rejects_unsupported_custom_builder_declarations(release: ReleaseFixture, fields: str) -> None:
    release.configure("ghcr", fields)
    release.plan(error="Unrecognized key")


def test_a22_2_4_rejects_published_container_releases_with_missing_manifests_during_planning(
    release: ReleaseFixture, container: ContainerPublication
) -> None:
    release.published(ghcr=True)
    release.on("gh api graphql", '{"data":{"repository":{"release":{"isDraft":false,"releaseAssets":{"nodes":[]}}}}}')
    release.plan(container.batch["tags"][0], error="missing required assets")
    assert not release.matching("podman")


@pytest.mark.parametrize("digest", ["", "sha256:short", f"sha512:{'1' * 64}", f"sha256:{'g' * 64}"])
def test_a22_2_5_rejects_malformed_pushed_digests_before_uploading_the_manifest(
    release: ReleaseFixture, container: ContainerPublication, digest: str
) -> None:
    container.digest = digest
    release.publish_batch(container.batch, error="")
    assert not release.matching("gh release")
    assert release.matching("podman logout ghcr.io")
