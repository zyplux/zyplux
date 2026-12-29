# @story
from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

import pytest
from cerberus import GitHistoryUnavailableError, Repository, models

requires_git = pytest.mark.skipif(shutil.which("git") is None, reason="requires the `git` binary on PATH")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


@pytest.fixture
def git_checkout(tmp_path: Path) -> Path:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "ci@zyplux.test")
    _git(tmp_path, "config", "user.name", "ci")
    return tmp_path


@pytest.fixture
def versioned_checkout(git_checkout: Path) -> Path:
    (git_checkout / "tracked.txt").write_text("one")
    (git_checkout / "untouched.txt").write_text("stable")
    _git(git_checkout, "add", "-A")
    _git(git_checkout, "commit", "-m", "first")
    _git(git_checkout, "tag", "widget-v0.1.0")
    (git_checkout / "tracked.txt").write_text("two")
    _git(git_checkout, "add", "-A")
    _git(git_checkout, "commit", "-m", "second")
    return git_checkout


def test_17_1_1_names_the_repo_from_the_github_repository_environment_variable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("GITHUB_REPOSITORY", "zyplux/widget")

    assert Repository(tmp_path).get_repo() == models.Repo("widget")


def test_17_1_2_falls_back_to_the_checkout_directory_name_when_the_env_var_is_unset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)

    assert Repository(tmp_path).get_repo() == models.Repo(tmp_path.resolve().name)


def test_17_2_1_reads_the_content_of_a_file_at_a_given_path(tmp_path: Path) -> None:
    (tmp_path / "notes.txt").write_text("hello there")

    assert Repository(tmp_path).file("notes.txt") == "hello there"


def test_17_2_2_returns_nothing_for_a_path_that_does_not_exist(tmp_path: Path) -> None:
    assert Repository(tmp_path).file("missing.txt") is None


def test_17_2_3_writes_content_to_a_file_at_a_given_path(tmp_path: Path) -> None:
    src = Repository(tmp_path)

    src.write_file("notes.txt", "written content")

    assert (tmp_path / "notes.txt").read_text() == "written content"


@requires_git
def test_17_3_1_lists_tracked_files_and_skips_gitignored_paths(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    (tmp_path / ".gitignore").write_text("reference_clones/\nnode_modules/\n")
    (tmp_path / "package.json").write_text('{"scripts": {"test": "vitest run"}}')
    (tmp_path / "reference_clones").mkdir()
    (tmp_path / "reference_clones" / "vendor.test.ts").write_text("import 'bun:test';")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "dep.ts").write_text("export const x = 1;")
    _git(tmp_path, "add", "-A")

    paths = Repository(tmp_path).list_paths()

    assert paths == [".gitignore", "package.json"]


def test_17_3_2_falls_back_to_walking_the_filesystem_when_git_is_unavailable(tmp_path: Path, no_git: None) -> None:
    del no_git
    (tmp_path / "a.txt").write_text("one")
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "b.txt").write_text("two")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "dep.ts").write_text("export const x = 1;")

    paths = Repository(tmp_path).list_paths()

    assert paths == ["a.txt", "nested/b.txt"]


@requires_git
def test_17_3_3_includes_untracked_story_files_before_they_are_staged(git_checkout: Path) -> None:
    story = git_checkout / "tests/widget/stories/1-widget.md"
    story.parent.mkdir(parents=True)
    story.write_text("# A user story\n")

    assert Repository(git_checkout).list_paths() == ["tests/widget/stories/1-widget.md"]


@requires_git
def test_17_3_4_lists_only_current_files_after_an_unstaged_move(git_checkout: Path) -> None:
    original = git_checkout / "original.txt"
    original.write_text("content")
    _git(git_checkout, "add", "-A")
    original.rename(git_checkout / "renamed.txt")

    assert Repository(git_checkout).list_paths() == ["renamed.txt"]


def test_17_4_1_lists_yaml_workflow_files_under_github_workflows_by_name(tmp_path: Path) -> None:
    workflows_dir = tmp_path / ".github" / "workflows"
    workflows_dir.mkdir(parents=True)
    (workflows_dir / "ci.yml").write_text("name: ci\n")
    (workflows_dir / "release.yaml").write_text("name: release\n")
    (workflows_dir / "README.md").write_text("not a workflow")

    workflows = Repository(tmp_path).workflows()

    assert workflows == {"ci.yml": "name: ci\n", "release.yaml": "name: release\n"}


def test_17_4_2_returns_no_workflows_when_there_is_no_workflows_directory(tmp_path: Path) -> None:
    assert Repository(tmp_path).workflows() == {}


@requires_git
def test_17_6_1_errors_when_git_history_cannot_be_read_outside_a_repo(
    tmp_path: Path,
) -> None:
    with pytest.raises(GitHistoryUnavailableError):
        Repository(tmp_path).file_at_ref("widget-v0.1.0", "a.txt")


def test_17_6_2_errors_when_the_git_binary_is_missing(
    tmp_path: Path,
    no_git: None,
) -> None:
    del no_git
    with pytest.raises(GitHistoryUnavailableError):
        Repository(tmp_path).file_at_ref("widget-v0.1.0", "a.txt")


def test_17_7_1_serves_freshly_written_content_to_later_reads_in_the_same_run(tmp_path: Path) -> None:
    (tmp_path / "doc.md").write_text("before")
    disk_ctx = Repository(tmp_path)
    assert disk_ctx.file("doc.md") == "before"

    disk_ctx.write_file("doc.md", "after")

    assert disk_ctx.file("doc.md") == "after"
    assert (tmp_path / "doc.md").read_text() == "after"


@requires_git
def test_17_8_1_reads_file_content_at_each_git_ref(versioned_checkout: Path) -> None:
    disk_ctx = Repository(versioned_checkout)

    assert disk_ctx.file_at_ref("widget-v0.1.0", "tracked.txt") == "one"
    assert disk_ctx.file_at_ref("HEAD", "tracked.txt") == "two"
    assert disk_ctx.file_at_ref("widget-v0.1.0", "untouched.txt") == "stable"


@requires_git
def test_17_8_2_returns_nothing_for_a_file_missing_at_the_ref(versioned_checkout: Path) -> None:
    assert Repository(versioned_checkout).file_at_ref("HEAD", "missing.txt") is None


@requires_git
def test_17_8_3_errors_for_an_unavailable_git_ref(
    versioned_checkout: Path,
) -> None:
    with pytest.raises(GitHistoryUnavailableError):
        Repository(versioned_checkout).file_at_ref("missing-ref", "tracked.txt")
