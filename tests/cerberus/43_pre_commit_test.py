# @story
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from cerberus.cli import app
from typer.testing import CliRunner

if TYPE_CHECKING:
    from seam_fixtures import RunCheckOnDisk, RunCheckWithFiles

CHECK_ID = "pre_commit"
_INSTALLATION = {
    "package.json": (
        '{"devDependencies":{"lefthook":"catalog:"},"scripts":{"prepare":"test ! -e .git || lefthook install",'
        '"check:ci":"uv run --locked cerberus"}}'
    ),
    "pnpm-workspace.yaml": "catalog: {lefthook: 2.3.3}\nallowBuilds: {lefthook: true}",
}
_HOOK = """pre-commit:
  piped: true
  jobs:
    - name: validate-staged-files
      run: uv run --no-sync cerberus pre-commit
"""
_FAST_HOOK = _HOOK + "    - run: pnpm run local-check\n"
_CI_SETUP = """jobs:
  ci:
    steps:
      - uses: actions/checkout@v7
      - uses: ./apps/action-setup-pm
"""
_CONFIG_CI = _CI_SETUP + "      - run: pnpm run check:ci\n"


@pytest.mark.parametrize(
    ("hook", "ci", "expected_error"),
    [
        (_HOOK, _CONFIG_CI, ""),
        (_FAST_HOOK, _CONFIG_CI, "one pre-commit job"),
        (_HOOK, "jobs: {}", "ci job"),
        (_HOOK, "invalid: [", "not valid YAML"),
        (_HOOK, _CI_SETUP, "pnpm run check:ci"),
        (_HOOK, _CONFIG_CI + "        env: {GH_TOKEN: '${{ github.token }}'}\n", ""),
        (_HOOK, _CONFIG_CI + "      - run: pnpm run extra\n", "pnpm run check:ci"),
        (_HOOK, _CONFIG_CI.replace("check:ci", "validate *.md"), "pnpm run check:ci"),
        (_HOOK, "defaults: {run: {working-directory: subdir}}\n" + _CONFIG_CI, "defaults"),
        (_HOOK, _CONFIG_CI.replace("    steps:", "    defaults: {run: {shell: sh}}\n    steps:"), "defaults"),
        (_HOOK, _CONFIG_CI + "        env: {MODE: fast}\n", "pnpm run check:ci"),
        (_HOOK, _CONFIG_CI.replace("action-setup-pm", "other"), "before checks"),
        ("", _CONFIG_CI, "lefthook.yml"),
        (_HOOK.replace("run:", "skip: true\n      run:"), _CONFIG_CI, "unconditional"),
        (_HOOK.replace("pre-commit\n", "pre-commit || true\n"), _CONFIG_CI, "unconditional"),
        (_HOOK, _CONFIG_CI.replace("check:ci", "check:ci\n        if: false"), "unconditional"),
        (_HOOK, _CONFIG_CI.replace("check:ci", "check:ci || true"), "unconditional"),
        (_HOOK, _CONFIG_CI.replace("check:ci", "check:ci\n        working-directory: subdir"), "unconditional"),
        (_HOOK, _CONFIG_CI.replace("v7\n", "v7\n      - run: pnpm run extra\n"), "immediately after checkout"),
    ],
)
def test_43_1_1_opted_in_repositories_run_the_same_checks_before_commit_and_in_ci(
    run_check_with_files: RunCheckWithFiles, hook: str, ci: str, expected_error: str
) -> None:
    files = {**_INSTALLATION, ".github/workflows/ci.yml": ci, "lefthook.yml": hook}
    result = run_check_with_files(CHECK_ID, files, "pre_commit.matches_ci = true")
    if expected_error:
        assert len(result.problems) == 1
        assert expected_error in result.problems[0].message
    else:
        assert not result.problems


@pytest.mark.parametrize(
    ("overrides", "expected_error"),
    [
        ({}, ""),
        ({"package.json": "{}"}, "package.json"),
        (
            {
                "package.json": _INSTALLATION["package.json"].replace(
                    "lefthook install", "git config core.hooksPath .githooks"
                )
            },
            "prepare",
        ),
        ({"pnpm-workspace.yaml": "catalog: {}"}, "catalog"),
        ({"lefthook.yml": _FAST_HOOK.replace("piped: true", "parallel: true")}, "piped"),
        ({"lefthook.yml": "pre-commit: {piped: true, jobs: []}"}, "piped"),
        ({".githooks/pre-commit": "echo bypass"}, ".githooks/pre-commit"),
        ({".husky/pre-commit": "echo bypass"}, ".husky/pre-commit"),
    ],
)
def test_43_2_1_repositories_install_lefthook_and_can_keep_fast_checks(
    run_check_with_files: RunCheckWithFiles, overrides: dict[str, str], expected_error: str
) -> None:
    result = run_check_with_files(CHECK_ID, {**_INSTALLATION, "lefthook.yml": _FAST_HOOK, **overrides})
    assert [expected_error in problem.message for problem in result.problems] == ([True] if expected_error else [])


@pytest.mark.parametrize("mode", ["lefthook", "custom", "redirected", "disabled"])
def test_43_2_2_git_uses_the_lefthook_pre_commit_hook(
    run_check_on_disk: RunCheckOnDisk, tmp_path: Path, mode: str
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    hook = tmp_path / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\n" + ("echo bypass" if mode == "custom" else "lefthook run pre-commit"))
    hook.chmod(0o755)
    if mode in {"redirected", "disabled"}:
        path = ".githooks" if mode == "redirected" else "/dev/null"
        subprocess.run(["git", "config", "core.hooksPath", path], cwd=tmp_path, check=True)
    result = run_check_on_disk(CHECK_ID, {**_INSTALLATION, "lefthook.yml": _FAST_HOOK})
    assert bool(result.problems) == (mode != "lefthook")


@pytest.fixture
def staged_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    for key in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE"):
        monkeypatch.delenv(key, raising=False)
    subprocess.run(["git", "init", "-q"], check=True)
    for name, body in _INSTALLATION.items():
        (tmp_path / name).write_text(body)
    (tmp_path / "pnpm-lock.yaml").touch()
    (tmp_path / "example file.md").write_text("staged")
    tools = tmp_path / "bin"
    tools.mkdir()
    for tool in ("pnpm", "uv", "rustfmt"):
        script = tools / tool
        script.write_text(
            "#!/bin/sh\n"
            'printf "%s %s\\n" "${0##*/}" "$*" >> "$CHECK_LOG"\n'
            'test "$(cat "example file.md")" = staged || exit 2\n'
            'test -z "$GIT_INDEX_FILE" || exit 4\n'
            'if [ "$1" = sync ]; then\n'
            '  test "$UV_PROJECT_ENVIRONMENT" = "$PWD/.venv" && test -z "$VIRTUAL_ENV" || exit 5\n'
            '  mkdir -p .venv/bin && cp "$0" .venv/bin/ruff && cp "$0" .venv/bin/rumdl || exit 14\n'
            '  exit "${SYNC_EXIT:-0}"\n'
            'elif [ "$*" = "run check:ci" ]; then\n'
            '  test "$(git remote get-url origin)" = https://github.com/example/staged.git || exit 11\n'
            "  git rev-parse --verify refs/tags/v1 || exit 9\n"
            "  test ! -L node_modules || exit 10\n"
            '  test "$UV_PROJECT_ENVIRONMENT" = "$PWD/.venv" || exit 5\n'
            '  git ls-files --error-unmatch "example file.md" || exit 8\n'
            '  grep -q "staged-check" package.json || exit 12\n'
            '  pwd > "$CHECK_LOG.snapshot"\n'
            '  git show :line_and_token_stats.md > "$CHECK_LOG.report" || exit 15\n'
            '  cmp line_and_token_stats.md "$CHECK_LOG.report" || exit 16\n'
            "  echo rewritten > main.ts\n"
            "  git init -q nested && git -C nested config local.test true || exit 6\n"
            "  test -d nested/.git || exit 7\n"
            '  exit "$CHECK_EXIT"\n'
            'elif [ "$1" != install ]; then\n'
            "  if git rev-parse --git-dir 2>/dev/null; then exit 13; fi\n"
            "fi\n"
        )
        script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CHECK_LOG", str(tmp_path / "checks.log"))
    subprocess.run(
        ["git", "add", "package.json", "pnpm-workspace.yaml", "pnpm-lock.yaml", "example file.md"], check=True
    )
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "Baseline"],
        check=True,
    )
    subprocess.run(["git", "tag", "v1"], check=True)
    return tmp_path


def _assert_staged_report(root: Path) -> None:
    report = root / "line_and_token_stats.md"
    assert CliRunner().invoke(app, ["stats", "-o", "expected.md"]).exit_code == 0
    expected = (root / "expected.md").read_bytes()
    assert report.read_bytes() == expected
    assert subprocess.check_output(["git", "show", f":{report.name}"]) == expected


@pytest.mark.usefixtures("metrics_encoding")
@pytest.mark.parametrize("fail", [False, True])
def test_43_3_1_the_shared_ci_script_checks_the_staged_files(
    staged_repo: Path, monkeypatch: pytest.MonkeyPatch, *, fail: bool
) -> None:
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/example/staged.git"], check=True)
    (staged_repo / "cerberus.toml").write_text("[pre_commit]\nmatches_ci = true\nstage_stats = true\n")
    (staged_repo / "main.ts").write_text("const staged = 1;\n")
    package = json.loads(_INSTALLATION["package.json"])
    package["scripts"]["check:ci"] = "staged-check"
    (staged_repo / "package.json").write_text(json.dumps(package))
    workflow = staged_repo / ".github/workflows/ci.yml"
    workflow.parent.mkdir(parents=True)
    monkeypatch.setenv("CHECK_EXIT", str(int(fail)))
    workflow.write_text(_CONFIG_CI + "  publish:\n    steps:\n      - run: pnpm run publish\n")
    subprocess.run(["git", "add", ".github", "cerberus.toml", "main.ts", "package.json"], check=True)
    (staged_repo / "package.json").write_text(_INSTALLATION["package.json"])
    workflow.write_text("invalid: [")
    monkeypatch.setenv("GIT_INDEX_FILE", str(staged_repo / ".git/index"))
    (staged_repo / "example file.md").write_text("unstaged")
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == int(fail), result.output
    log = (staged_repo / "checks.log").read_text().splitlines()
    assert log == [
        "pnpm install --offline --frozen-lockfile --ignore-scripts",
        "uv sync --offline --locked --all-packages --all-groups",
        "pnpm run check:ci",
    ]
    assert (staged_repo / "example file.md").read_text() == "unstaged"
    assert not Path((staged_repo / "checks.log.snapshot").read_text().strip()).exists()
    assert (staged_repo / "main.ts").read_text() == "const staged = 1;\n"
    report = staged_repo / "line_and_token_stats.md"
    assert report.exists() == (not fail)
    if not fail:
        _assert_staged_report(staged_repo)
        assert (staged_repo / "checks.log.report").read_bytes() == report.read_bytes()


@pytest.mark.parametrize("has_typescript", [True, False])
def test_43_3_2_fast_checks_only_run_for_staged_file_types(staged_repo: Path, *, has_typescript: bool) -> None:
    if has_typescript:
        (staged_repo / "source.ts").touch()
        subprocess.run(["git", "add", "source.ts"], check=True)
    (staged_repo / "example file.md").write_text("staged\n")
    subprocess.run(["git", "add", "example file.md"], check=True)
    (staged_repo / "example file.md").write_text("unstaged")
    (staged_repo / "later.py").touch()
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == 0, result.output
    assert not (staged_repo / "line_and_token_stats.md").exists()
    assert (staged_repo / "checks.log").read_text().splitlines() == [
        *(["pnpm exec prettier --check --ignore-unknown -- example file.md source.ts"] if has_typescript else []),
        "uv sync --offline --locked --all-packages --all-groups",
        "rumdl check --no-cache -- example file.md",
        "rumdl fmt --check -- example file.md",
    ]


@pytest.mark.parametrize(
    ("workflow", "reason"),
    [
        ("jobs: [", "ci.yml is not valid YAML"),
        (_CONFIG_CI.replace("check:ci", "other"), "pnpm run check:ci"),
        (_CONFIG_CI, "package.json must define a check:ci script"),
    ],
)
def test_43_3_3_invalid_staged_ci_blocks_the_commit_before_checks_start(
    staged_repo: Path, workflow: str, reason: str
) -> None:
    (staged_repo / "cerberus.toml").write_text("pre_commit.matches_ci = true")
    path = staged_repo / ".github/workflows/ci.yml"
    path.parent.mkdir(parents=True)
    path.write_text(workflow)
    manifest = staged_repo / "package.json"
    manifest.write_text("{}")
    subprocess.run(["git", "add", ".github", "cerberus.toml", "package.json"], check=True)
    manifest.write_text(_INSTALLATION["package.json"])
    path.write_text(_CONFIG_CI)
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == 1
    assert reason in result.output
    assert not (staged_repo / "checks.log").exists()


@pytest.mark.usefixtures("metrics_encoding")
@pytest.mark.parametrize("fail", [False, True])
def test_43_3_4_check_and_measure_one_staged_snapshot(
    staged_repo: Path, monkeypatch: pytest.MonkeyPatch, *, fail: bool
) -> None:
    report = staged_repo / "line_and_token_stats.md"
    report.write_text("Previous report\n")
    settings = staged_repo / "cerberus.toml"
    settings.write_text("pre_commit.stage_stats = true\n")
    source = staged_repo / "main.ts"
    source.write_text("const staged = 1;\n")
    subprocess.run(["git", "add", "main.ts", "cerberus.toml"], check=True)
    settings.write_text("pre_commit.stage_stats = false\n")
    source.write_text("const unstaged = 2;\nconst extra = 3;\n")
    if fail:

        def reject_tokenization(_name: str) -> None:
            pytest.fail("Failed fast checks must skip statistics")

        monkeypatch.setattr("tiktoken.get_encoding", reject_tokenization)
        (staged_repo / "bin/pnpm").write_text("#!/bin/sh\nexit 1\n")
    trace = staged_repo / "git-trace.json"
    monkeypatch.setenv("GIT_TRACE2_EVENT", str(trace))
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == int(fail), result.output
    events = [json.loads(line) for line in trace.read_text().splitlines()]
    commands = [event["name"] for event in events if event["event"] == "cmd_name"]
    assert commands.count("checkout-index") == 1
    assert "clone" not in commands
    staged = subprocess.check_output(["git", "diff", "--cached", "--name-only"], text=True).splitlines()
    assert staged == ["cerberus.toml", *([] if fail else [report.name]), "main.ts"]
    if fail:
        assert "pnpm failed with exit code 1" in result.stderr
        assert report.read_text() == "Previous report\n"
    else:
        _assert_staged_report(staged_repo)


@pytest.mark.usefixtures("metrics_encoding")
@pytest.mark.parametrize("fail", [False, True])
def test_43_3_5_stage_the_graph_and_statistics_together(staged_repo: Path, *, fail: bool) -> None:
    settings = staged_repo / "cerberus.toml"
    settings.write_text("[pre_commit]\nstage_workspace_graph = true\nstage_stats = true\n")
    graph = staged_repo / "WORKSPACE_GRAPH.md"
    graph.write_text("Previous graph\n")
    subprocess.run(["git", "add", settings, graph], check=True)
    settings.write_text("")
    (staged_repo / "package.json").write_text("unstaged")
    (staged_repo / "pnpm-workspace.yaml").write_text("invalid: [")
    (staged_repo / "later.py").touch()
    cz = staged_repo / "node_modules/.bin/cz"
    cz.parent.mkdir(parents=True)
    cz.write_text(
        "#!/bin/sh\nset -eu\n"
        'test "$1 $2" = "workspace-graph --source-snapshot"\n'
        'cp "$3" "$CHECK_LOG.sources"\n'
        "grep -q lefthook pnpm-workspace.yaml\n"
        "cp package.json WORKSPACE_GRAPH.md\n"
        f"exit {int(fail)}\n"
    )
    cz.chmod(0o755)
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == int(fail), result.output
    sources = json.loads((staged_repo / "checks.log.sources").read_text())
    assert "package.json" in sources
    assert "later.py" not in sources
    expected = "Previous graph\n" if fail else _INSTALLATION["package.json"]
    assert graph.read_text() == expected
    assert subprocess.check_output(["git", "show", f":{graph.name}"], text=True) == expected
    if fail:
        assert not (staged_repo / "line_and_token_stats.md").exists()
    else:
        _assert_staged_report(staged_repo)


@pytest.mark.parametrize("fail_sync", [False, True])
def test_43_3_6_python_and_markdown_checks_share_one_isolated_environment(
    staged_repo: Path, monkeypatch: pytest.MonkeyPatch, *, fail_sync: bool
) -> None:
    for name in ("example.py", "changes.md"):
        (staged_repo / name).touch()
    subprocess.run(["git", "add", "example.py", "changes.md"], check=True)
    monkeypatch.setenv("SYNC_EXIT", str(int(fail_sync)))
    monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", str(staged_repo / ".venv"))
    monkeypatch.setenv("VIRTUAL_ENV", str(staged_repo / ".venv"))
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == int(fail_sync), result.output
    checks = [
        "ruff check --no-fix --force-exclude -- example.py",
        "ruff format --check --force-exclude -- example.py",
        "rumdl check --no-cache -- changes.md",
        "rumdl fmt --check -- changes.md",
    ]
    assert (staged_repo / "checks.log").read_text().splitlines() == [
        "uv sync --offline --locked --all-packages --all-groups",
        *([] if fail_sync else checks),
    ]
    assert not (staged_repo / ".venv").exists()


def test_43_3_7_prettier_and_rustfmt_run_without_python_installation(staged_repo: Path) -> None:
    for name in ("example.rs", "example.ts"):
        (staged_repo / name).touch()
    subprocess.run(["git", "add", "example.rs", "example.ts"], check=True)
    result = CliRunner().invoke(app, ["pre-commit"])
    assert result.exit_code == 0, result.output
    assert (staged_repo / "checks.log").read_text().splitlines() == [
        "pnpm exec prettier --check --ignore-unknown -- example.rs example.ts",
        "rustfmt --check --edition 2024 --config skip_children=true -- example.rs",
    ]
