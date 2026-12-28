# @story
from __future__ import annotations

import re
import shutil
import tomllib
from importlib import resources
from operator import itemgetter
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from cerberus import __version__
from cerberus.cli import app
from rich.text import Text
from typer.testing import CliRunner

if TYPE_CHECKING:
    from collections.abc import Callable

    from cerberus.context import Context
    from cerberus.model import CheckResult, Repo
    from seam_fixtures import RegisterFakeCheck
    from typer.testing import Result


runner = CliRunner()

USAGE_ERROR_EXIT = 2

requires_just = pytest.mark.skipif(shutil.which("just") is None, reason="requires the `just` binary on PATH")

BASELINE_JUST = resources.files("cerberus").joinpath("baseline.just").read_text()
CONFORMING_JUSTFILE = f"# BASELINE\n{BASELINE_JUST}\n# CUSTOM\n"

JUSTFILE_WITH_TRAILING_WS = CONFORMING_JUSTFILE.replace(
    "check: install knip typecheck lint test cerberus\n",
    "check: install knip typecheck lint test cerberus   \n",
)

CONFORMING_CI = """\
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review, converted_to_draft]
  push:
    branches: [main]
jobs:
  ci:
    if: github.event_name != 'pull_request' || !github.event.pull_request.draft
    concurrency:
      group: ci-${{ github.ref }}
      cancel-in-progress: true
    runs-on: ubuntu-latest
    steps:
      - run: echo ci
      - run: uvx zyplux-cerberus
"""

CONFORMING_CODEOWNERS = """\
* @zyplux/maintainers
/.github/ @zyplux/admins
"""


@pytest.fixture
def conforming_repo(tmp_path: Path, rumdl_canonical: str) -> Path:
    (tmp_path / "justfile").write_text(CONFORMING_JUSTFILE)
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text(CONFORMING_CI)
    (tmp_path / ".github" / "CODEOWNERS").write_text(CONFORMING_CODEOWNERS)
    (tmp_path / ".rumdl.toml").write_text(rumdl_canonical)
    return tmp_path


@pytest.fixture
def invoke_lint(conforming_repo: Path) -> Callable[..., Result]:
    def invoke(*args: str) -> Result:
        return runner.invoke(app, [str(conforming_repo), *args])

    return invoke


@requires_just
def test_16_1_1_passes_a_fully_conforming_checkout_given_an_explicit_path(invoke_lint: Callable[..., Result]) -> None:
    result = invoke_lint()
    assert result.exit_code == 0, result.output
    assert "all bites pass" in result.output


@requires_just
def test_16_1_2_defaults_to_the_current_directory_when_no_path_argument_is_given(
    conforming_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(conforming_repo)
    result = runner.invoke(app, [])
    assert result.exit_code == 0, result.output


@requires_just
def test_16_1_3_prints_each_active_bites_id_outcome_and_elapsed_time(
    conforming_repo: Path, invoke_lint: Callable[..., Result], known_check_ids: tuple[str, ...], ctx: Context
) -> None:
    (conforming_repo / ".github" / "CODEOWNERS").unlink()

    result = invoke_lint()

    assert result.exit_code == 1
    for check_id in known_check_ids:
        if check_id in ctx.config.disabled_bites:
            assert check_id not in result.output
            continue
        rendered = (f"🐾 {check_id}", f"💢 {check_id}:", f"○ {check_id}:")
        assert any(line in result.output for line in rendered)
    assert "error: 💢 codeowners_coverage:" in result.output
    assert "🐾 justfile" in result.output
    active_ids = set(known_check_ids) - ctx.config.disabled_bites
    assert len(re.findall(r"\b\d+ms$", result.output, re.MULTILINE)) == len(active_ids)


def test_16_1_4_appends_a_bites_measured_detail_to_its_line(
    invoke_lint: Callable[..., Result], register_fake_check: RegisterFakeCheck, check_result: type[CheckResult]
) -> None:
    def measured(repo: Repo, _ctx: Context) -> CheckResult:
        result = check_result("codeowners_coverage", repo.name)
        result.detail = "ts: 1167 (2.20%); py: 1623 (1.30%)"
        return result

    register_fake_check("codeowners_coverage", measured)

    result = invoke_lint("--check", "codeowners_coverage")

    assert result.exit_code == 0, result.output
    assert "🐾 codeowners_coverage ts: 1167 (2.20%); py: 1623 (1.30%)" in result.output


@requires_just
def test_16_1_5_accepts_a_repository_directory_named_lint(
    conforming_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conforming_repo.rename(conforming_repo.with_name("lint"))
    monkeypatch.chdir(conforming_repo.parent)
    result = runner.invoke(app, ["lint", "--check", "justfile"])
    assert result.exit_code == 0, result.output
    assert "🐾 justfile" in result.output


def test_16_1_6_shows_repository_options_and_named_commands_in_root_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0, result.output
    help_text = Text.from_ansi(result.output).plain
    assert all(name in help_text for name in ("--fix", "--check", "--config", "list", "version", "graph"))


@requires_just
def test_16_2_1_fails_when_the_ci_workflow_file_is_missing(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / ".github" / "workflows" / "ci.yml").unlink()
    result = invoke_lint()
    assert result.exit_code == 1
    assert "no .github/workflows/ci.yml" in result.output


@requires_just
def test_16_2_2_fails_on_trailing_whitespace_in_the_justfile(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / "justfile").write_text(JUSTFILE_WITH_TRAILING_WS)
    result = invoke_lint()
    assert result.exit_code == 1
    assert "whitespace" in result.output.lower()


@requires_just
def test_16_3_1_strips_trailing_whitespace_in_place_so_the_rerun_then_passes(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    justfile = conforming_repo / "justfile"
    justfile.write_text(JUSTFILE_WITH_TRAILING_WS)

    fix_result = invoke_lint("--fix")

    assert fix_result.exit_code == 0, fix_result.output
    assert all(line == line.rstrip(" \t") for line in justfile.read_text().split("\n"))
    assert invoke_lint().exit_code == 0


def test_16_4_1_runs_only_the_checks_named_on_the_command_line(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / ".github" / "workflows" / "ci.yml").unlink()
    result = invoke_lint("--check", "codeowners_coverage")
    assert result.exit_code == 0, result.output


def test_16_4_2_rejects_an_unknown_check_name_given_on_the_command_line(invoke_lint: Callable[..., Result]) -> None:
    result = invoke_lint("--check", "no-such-check")
    assert result.exit_code == USAGE_ERROR_EXIT
    assert "unknown bite" in result.output.lower()
    assert "no-such-check" in result.output


@requires_just
def test_16_5_1_uses_the_recipe_requirements_from_the_given_config_file_instead_of_the_bundled_defaults(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    baseline = invoke_lint("--check", "justfile")
    assert baseline.exit_code == 0, baseline.output

    config_path = conforming_repo / "cerberus.toml"
    config_path.write_text('[justfile]\ndefault_recipe_marker = "just --menu"\n')
    result = invoke_lint("--check", "justfile", "--config", str(config_path))

    assert result.exit_code == 1
    assert "`default` recipe should run `just --menu`" in result.output


def test_16_5_2_rejects_a_config_file_whose_section_is_not_a_table(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    config_path = conforming_repo / "cerberus.toml"
    scalar_section = 'jscpd = 0.5\n\n[justfile]\ndefault_recipe_marker = "just --list"\n'
    config_path.write_text(scalar_section)

    result = invoke_lint("--check", "codeowners_coverage", "--config", str(config_path))

    assert result.exit_code == 1
    assert "cerberus_schema" in result.output
    assert "jscpd: Input should be a valid dictionary" in result.output


@requires_just
def test_16_6_1_leaves_an_off_bite_out_of_the_run_and_the_output(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / ".github" / "CODEOWNERS").unlink()
    (conforming_repo / "cerberus.toml").write_text("[codeowners_coverage]\noff = true\n")

    result = invoke_lint()

    assert result.exit_code == 0, result.output
    assert "codeowners_coverage" not in result.output


def test_16_6_2_runs_an_off_bite_when_named_explicitly_with_check(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / ".github" / "CODEOWNERS").unlink()
    (conforming_repo / "cerberus.toml").write_text("[codeowners_coverage]\noff = true\n")

    result = invoke_lint("--check", "codeowners_coverage")

    assert result.exit_code == 1
    assert "error: 💢 codeowners_coverage:" in result.output


@requires_just
def test_16_6_3_re_enables_a_bundled_off_bite_when_the_repo_overlay_sets_off_to_false(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    without_overlay = invoke_lint()
    assert "tool_pins_latest" not in without_overlay.output

    (conforming_repo / "cerberus.toml").write_text("[tool_pins_latest]\noff = false\n")
    result = invoke_lint()

    assert result.exit_code == 0, result.output
    assert "○ tool_pins_latest: no cerberus tool pins source in the repo" in result.output


def test_16_6_4_rejects_an_off_table_naming_an_unknown_bite(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / "cerberus.toml").write_text("[no_such_bite]\noff = true\n")
    result = invoke_lint("--check", "codeowners_coverage")
    assert result.exit_code == 1, result.output
    assert "no_such_bite: Extra inputs are not permitted" in " ".join(Text.from_ansi(result.output).plain.split())


def test_16_6_5_disables_coverage_enforcement_independently_of_the_vitest_runner(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / "vitest.config.ts").write_text("export default {test: {}};\n")
    (conforming_repo / "cerberus.toml").write_text("[vitest_coverage]\noff = true\n")
    result = invoke_lint()
    assert result.exit_code == 0, result.output
    assert "vitest_coverage" not in result.output
    assert "🐾 vitest" in result.output


def test_16_7_1_lists_every_registered_check_by_id(known_check_ids: tuple[str, ...]) -> None:
    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0, result.output
    assert all(check_id in result.output for check_id in known_check_ids)


def test_16_8_1_prints_the_cerberus_version() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == __version__


@pytest.mark.parametrize("flag", ["--json", "--strict"])
def test_16_9_1_rejects_unknown_repository_options(invoke_lint: Callable[..., Result], flag: str) -> None:
    result = invoke_lint(flag)
    assert result.exit_code == USAGE_ERROR_EXIT
    assert flag.removeprefix("--") in result.output.lower()


def test_16_10_1_reports_a_crashing_check_as_an_error_instead_of_aborting_the_run(
    invoke_lint: Callable[..., Result], register_fake_check: RegisterFakeCheck
) -> None:
    def explode(_repo: Repo, _ctx: Context) -> CheckResult:
        msg = "boom"
        raise RuntimeError(msg)

    register_fake_check("codeowners_coverage", explode)

    result = invoke_lint("--check", "codeowners_coverage")

    assert result.exit_code == 1
    assert re.search(r"codeowners_coverage: bite crashed: boom \d+ms", result.output)


def test_16_11_1_renders_a_skipped_bite_with_its_skip_glyph_and_reason(
    invoke_lint: Callable[..., Result], register_fake_check: RegisterFakeCheck, check_result: type[CheckResult]
) -> None:
    def skipping(repo: Repo, _ctx: Context) -> CheckResult:
        result = check_result("codeowners_coverage", repo.name)
        result.skip("no airlock_targets.toml — repo publishes nothing")
        return result

    register_fake_check("codeowners_coverage", skipping)

    result = invoke_lint("--check", "codeowners_coverage")

    assert result.exit_code == 0, result.output
    assert "○ codeowners_coverage: no airlock_targets.toml — repo publishes nothing" in result.output
    assert "🐾 codeowners_coverage" not in result.output


_REPO_OVERRIDE_TOML = "[jscpd]\nthreshold = 7\n"


def _register_config_probe(register_fake_check: RegisterFakeCheck, check_result: type[CheckResult]) -> None:
    def probe(repo: Repo, ctx: Context) -> CheckResult:
        result = check_result("codeowners_coverage", repo.name)
        result.detail = f"threshold {ctx.config.jscpd_threshold:g} marker `{ctx.config.default_recipe_marker}`"
        return result

    register_fake_check("codeowners_coverage", probe)


def test_16_12_1_overlays_a_repo_root_cerberus_toml_onto_the_bundled_defaults(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    register_fake_check: RegisterFakeCheck,
    check_result: type[CheckResult],
) -> None:
    _register_config_probe(register_fake_check, check_result)
    (conforming_repo / "cerberus.toml").write_text(_REPO_OVERRIDE_TOML)

    result = invoke_lint("--check", "codeowners_coverage")

    assert result.exit_code == 0, result.output
    assert "threshold 7 marker `just --list`" in result.output


def test_16_12_2_applies_an_explicit_config_file_in_place_of_the_repos_own_overlay(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    register_fake_check: RegisterFakeCheck,
    check_result: type[CheckResult],
) -> None:
    _register_config_probe(register_fake_check, check_result)
    (conforming_repo / "cerberus.toml").write_text(_REPO_OVERRIDE_TOML)
    explicit = conforming_repo / "explicit.toml"
    explicit.write_text('[justfile]\ndefault_recipe_marker = "just --menu"\n')

    result = invoke_lint("--check", "codeowners_coverage", "--config", str(explicit))

    assert result.exit_code == 0, result.output
    assert "threshold 0.1 marker `just --menu`" in result.output


def test_16_13_1_prints_a_bites_verbose_lines_only_when_run_with_verbose(
    invoke_lint: Callable[..., Result], register_fake_check: RegisterFakeCheck, check_result: type[CheckResult]
) -> None:
    def measured_clones(repo: Repo, _ctx: Context) -> CheckResult:
        result = check_result("codeowners_coverage", repo.name)
        result.ok("duplication is under the threshold in every language")
        result.verbose_lines = ["    src/a.ts [4:1 - 24:9] duplicates src/b.ts [40:1 - 60:9]"]
        return result

    register_fake_check("codeowners_coverage", measured_clones)

    plain = invoke_lint("--check", "codeowners_coverage")
    assert plain.exit_code == 0, plain.output
    assert "duplicates" not in plain.output

    verbose = invoke_lint("--check", "codeowners_coverage", "--verbose")
    assert verbose.exit_code == 0, verbose.output
    assert "src/a.ts [4:1 - 24:9] duplicates src/b.ts [40:1 - 60:9]" in verbose.output


@pytest.mark.parametrize(
    "retirement",
    [
        ("package_exports", "consistent_package_export_entries"),
        ("package_side_effects", "explicit_module_side_effects"),
        ("project_references", "consistent_workspace_project_references"),
        ("worker_runtime", "no_worker_filesystem_imports"),
        ("cli_ts_test_seam", "test-seam-only-imports/use-package-type-exports/no-type-only-dependencies"),
        ("lib_ts_test_seam", "test-seam-only-imports/use-package-type-exports/no-type-only-dependencies"),
        ("fixture_roles_ts", "test-seam-only-imports/use-package-type-exports/no-type-only-dependencies"),
        ("contract_keepers", "repository-local tests"),
        ("dependency_direction", "repository-local tests"),
    ],
    ids=itemgetter(0),
)
@pytest.mark.parametrize("is_colored", [False, True])
def test_16_4_3_explains_replacements_for_retired_bites(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    retirement: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
    *,
    is_colored: bool,
) -> None:
    retired, replacement = retirement
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setenv("FORCE_COLOR", "1")
    if is_colored:
        monkeypatch.delenv("NO_COLOR", raising=False)
    else:
        monkeypatch.setenv("NO_COLOR", "1")
    result = invoke_lint("--check", retired)
    assert result.exit_code == USAGE_ERROR_EXIT
    assert f"retired bite `{retired}`" in result.output
    assert replacement in " ".join(Text.from_ansi(result.output).plain.replace("│", " ").split()), result.output
    (conforming_repo / "cerberus.toml").write_text(f"[{retired}]\noff = true\n")
    result = invoke_lint("--check", "codeowners_coverage")
    assert result.exit_code == 1, result.output
    assert f"{retired}: Extra inputs are not permitted" in " ".join(Text.from_ansi(result.output).plain.split())


def test_16_5_3_rejects_an_unknown_bite_setting(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
) -> None:
    (conforming_repo / "cerberus.toml").write_text("[vitest]\nmin_coverage = 95\n")
    result = invoke_lint("--check", "vitest_coverage")
    assert result.exit_code == 1
    diagnostic = " ".join(Text.from_ansi(result.output).plain.split())
    assert "vitest.min_coverage: Extra inputs are not permitted" in diagnostic


def test_16_14_1_bite_settings_match_module_names(bite_module_names: dict[str, str]) -> None:
    settings = tomllib.loads(resources.files("cerberus").joinpath("cerberus.toml").read_text())
    assert bite_module_names == {name: name for name in bite_module_names}
    assert settings.keys() == bite_module_names.keys() - {"cerberus_schema"}


def test_16_14_2_local_overrides_use_bite_names_and_explain_each_setting(bite_module_names: dict[str, str]) -> None:
    local = (Path(__file__).resolve().parents[2] / "cerberus.toml").read_text()
    assert tomllib.loads(local).keys() <= bite_module_names.keys()
    assignments = re.finditer(r"(?m)^[ \t]*(?:\"[^\"\n]+\"|'[^'\n]+'|[\w.-]+)[ \t]*=", local)
    undocumented = []
    for assignment in assignments:
        explanation = local[: assignment.start()].rstrip().rsplit("\n", 1)[-1].strip()
        if not explanation.startswith("#") or not explanation.removeprefix("#").strip():
            undocumented.append(assignment.group().rstrip("= ").strip())
    assert undocumented == []


def test_16_15_1_skips_source_bites_when_manifests_only_install_tools(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    (conforming_repo / "package.json").write_text(
        '{"private":true,"devDependencies":{"lefthook":"catalog:"},'
        '"scripts":{"prepare":"test ! -e .git || lefthook install"}}'
    )
    (conforming_repo / "pnpm-workspace.yaml").write_text(
        "catalog: {lefthook: 2.3.3}\nallowBuilds: {lefthook: true}\n"
        "minimumReleaseAge: 1440\nminimumReleaseAgeExcludePrune: true\n"
    )
    (conforming_repo / "lefthook.yml").write_text(
        "pre-commit:\n  piped: true\n  jobs:\n    - run: uv run --no-sync cerberus pre-commit\n"
    )
    (conforming_repo / "pyproject.toml").write_text("[tool.uv]\npackage = false\n")
    (conforming_repo / ".github/workflows/ci.yml").write_text(
        CONFORMING_CI.replace(
            "      - run: echo ci",
            (
                "      - uses: actions/checkout@v7\n"
                "      - uses: zyplux/zyplux/apps/action-setup-pm@main\n"
                "      - run: pnpm run lint:workflows\n"
                "      - run: uv run --no-sync rumdl check"
            ),
        )
    )
    result = invoke_lint()
    assert result.exit_code == 0, result.output
    assert "○ ruff: no Python source or ruff.toml" in result.output
    assert "○ knip: no TypeScript source or knip.prod.json" in result.output
    assert "○ pyrefly: no Python source or pyrefly.toml" in result.output
    assert "○ pytest: no Python source or coverage configuration" in result.output
    assert "○ jscpd: no python or typescript source files" in result.output
    assert "🐾 ci_check_sequence" in result.output


@pytest.mark.parametrize(
    "case",
    [
        ("app.py", "ruff", "knip", "no TypeScript source or knip.prod.json"),
        ("app.pyi", "ruff", "knip", "no TypeScript source or knip.prod.json"),
        ("app.ts", "knip", "ruff", "no Python source or ruff.toml"),
        ("app.py", "pyrefly", "knip", "no TypeScript source or knip.prod.json"),
        ("app.pyi", "pyrefly", "knip", "no TypeScript source or knip.prod.json"),
    ],
)
def test_16_15_2_runs_source_bites_only_for_languages_present(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    case: tuple[str, str, str, str],
) -> None:
    (conforming_repo / "package.json").write_text('{"private": true}')
    (conforming_repo / "pyproject.toml").write_text("[tool.uv]\npackage = false\n")
    source, active_check, skipped_check, reason = case
    (conforming_repo / source).write_text("")
    result = invoke_lint("--check", active_check, "--check", skipped_check)
    assert result.exit_code == 1, result.output
    assert f"error: 💢 {active_check}:" in result.output
    assert f"○ {skipped_check}: {reason}" in result.output


@pytest.mark.parametrize(
    "case",
    [
        ("ruff", "pyproject.toml", "[tool.ruff]\n", "ruff config lives in pyproject.toml"),
        ("ruff", "ruff.toml", "preview = [unterminated", "could not parse ruff.toml"),
        ("knip", "package.json", '{"knip": {}}', 'package.json must not have a "knip" key'),
        ("knip", "knip.json", "{unterminated", "could not parse knip.json"),
        ("knip", "knip.prod.json", "{unterminated", "could not parse knip.prod.json"),
        ("pyrefly", "pyproject.toml", "[tool.pyrefly]\n", "pyrefly config lives in pyproject.toml"),
        ("pyrefly", "pyrefly.toml", 'preset = "default"', 'pyrefly.toml must set `preset = "strict"`'),
        ("pytest", "pyproject.toml", "[tool.coverage.report]\nfail_under = 80", "below the required 90"),
    ],
)
def test_16_15_3_rejects_invalid_tool_configuration_without_source(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    case: tuple[str, str, str, str],
) -> None:
    check_id, path, content, diagnostic = case
    (conforming_repo / "package.json").write_text('{"private": true}')
    (conforming_repo / "pyproject.toml").write_text("[tool.uv]\npackage = false\n")
    (conforming_repo / path).write_text(content)

    result = invoke_lint("--check", check_id)

    assert result.exit_code == 1, result.output
    assert diagnostic in result.output


@pytest.mark.parametrize(
    ("check_id", "path", "content"),
    [
        ("ruff", "ruff.toml", 'preview = true\n[lint]\nselect = ["ALL"]'),
        ("knip", "knip.prod.json", '{"includeEntryExports": true, "ignoreWorkspaces": []}'),
        (
            "pyrefly",
            "pyrefly.toml",
            (
                'preset = "strict"\nmin-severity = "warn"\n'
                "disable-project-excludes-heuristics = true\nuse-ignore-files = false"
            ),
        ),
        ("pytest", "pyproject.toml", "[tool.coverage.report]\nfail_under = 90"),
    ],
)
def test_16_15_4_validates_compliant_tool_configuration_without_source(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    check_id: str,
    path: str,
    content: str,
) -> None:
    (conforming_repo / "package.json").write_text('{"private": true}')
    (conforming_repo / "pyproject.toml").write_text("[tool.uv]\npackage = false\n")
    (conforming_repo / path).write_text(content)

    result = invoke_lint("--check", check_id)

    assert result.exit_code == 0, result.output
    assert f"🐾 {check_id}" in result.output


@pytest.mark.parametrize(
    ("check_id", "files", "diagnostic"),
    [
        (
            "story_tests_lockstep_py",
            {"pyproject.toml": '[project]\nname = "sample"\n[project.scripts]\nsample = "sample:main"\n'},
            "exposes a public interface but has no",
        ),
        (
            "vitest",
            {"package.json": '{"scripts":{"test":"bun test"}}'},
            "`test` script runs bun's test runner",
        ),
        (
            "consistent_package_export_entries",
            {
                "package.json": (
                    '{"name":"sample","exports":{"./api":"./src/api.ts"},'
                    '"publishConfig":{"exports":{".":"./dist/index.js"}}}'
                ),
            },
            "source and published export keys must agree",
        ),
        (
            "explicit_module_side_effects",
            {
                "package.json": '{"name":"sample"}',
                "pnpm-workspace.yaml": "packages: [packages/*]",
                "packages/lib/package.json": '{"name":"lib"}',
            },
            "declare sideEffects as false or explicit module patterns",
        ),
        (
            "consistent_workspace_project_references",
            {
                "package.json": '{"name":"sample"}',
                "tsconfig.json": '{"references":[{"path":"./missing"}]}',
            },
            "is not a workspace TypeScript project",
        ),
    ],
)
def test_16_15_5_validates_package_metadata_without_implementation_files(
    conforming_repo: Path,
    invoke_lint: Callable[..., Result],
    check_id: str,
    files: dict[str, str],
    diagnostic: str,
) -> None:
    for path, content in files.items():
        target = conforming_repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    result = invoke_lint("--check", check_id)

    assert result.exit_code == 1, result.output
    assert diagnostic in " ".join(Text.from_ansi(result.output).plain.split())


@requires_just
def test_16_16_1_fixes_enabled_smoke_bites_and_leaves_full_only_bites_for_the_full_gate(
    conforming_repo: Path, invoke_lint: Callable[..., Result]
) -> None:
    justfile = conforming_repo / "justfile"
    justfile.write_text(justfile.read_text().rstrip() + "   \n")
    (conforming_repo / ".github" / "CODEOWNERS").unlink()
    (conforming_repo / "cerberus.toml").write_text(
        "[codeowners_coverage]\noff = true\n[tool_pins_latest]\noff = false\n"
    )

    result = invoke_lint("--smoke", "--fix")

    assert result.exit_code == 0, result.output
    assert "cerberus_schema" in result.output
    assert "justfile" in result.output
    assert "codeowners_coverage" not in result.output
    assert "release_readiness" in result.output
    assert "zyplux_deps_latest" in result.output
    assert "tool_pins_latest" in result.output
    assert "no_worker_filesystem_imports" not in result.output
    assert "fallow" not in result.output
    assert not justfile.read_text().endswith("   \n")


def test_16_16_2_rejects_mixing_smoke_mode_with_named_checks(invoke_lint: Callable[..., Result]) -> None:
    result = invoke_lint("--smoke", "--check", "justfile")
    assert result.exit_code == USAGE_ERROR_EXIT
    assert "--smoke and --check cannot be used together" in Text.from_ansi(result.output).plain
