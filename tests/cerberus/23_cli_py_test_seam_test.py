# @story
from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING

import pytest
from expected_findings import error, fail, ok, skip

if TYPE_CHECKING:
    from collections.abc import Callable

    from cerberus import models
    from seam_fixtures import RunCheckWithFiles

type RunCliPyTests = Callable[[dict[str, str]], models.CheckResult]

CHECK_ID = "cli_py_test_seam"

_ROOT_WS = '[tool.uv.workspace]\nmembers = ["apps/cli"]\n'
_ROOT_WS_LIB_ONLY = '[tool.uv.workspace]\nmembers = ["packages/lib"]\n'

_CLI_MANIFEST = (
    '[project]\nname = "demo-cli"\n\n[project.scripts]\ncli = "demo.cli:app"\n\n'
    '[tool.uv.build-backend]\nmodule-name = "demo"\n'
)
_CLI_MANIFEST_NO_BUILD_BACKEND = '[project]\nname = "demo-cli"\n\n[project.scripts]\ncli = "demo.cli:app"\n'
_LIB_MANIFEST = '[project]\nname = "demo-lib"\n\n[tool.uv.build-backend]\nmodule-name = "demolib"\n'

_ROOT_INIT = (
    '"""Demo package."""\n\nfrom __future__ import annotations\n\n\ndef greet() -> str:\n    return "hi"\n\n\n'
    "def _internal() -> None:\n    return None\n"
)
_CLI_MODULE = "from __future__ import annotations\n\nimport typer\n\napp = typer.Typer()\n"

_CLI_MANIFEST_NESTED_ENTRY = (
    '[project]\nname = "demo-cli"\n\n[project.scripts]\ncli = "demo.sub.cli:app"\n\n'
    '[tool.uv.build-backend]\nmodule-name = "demo"\n'
)
_NESTED_CLI_MODULE = "from __future__ import annotations\n\nimport typer\n\napp = typer.Typer()\n"
_DECOY_CLI_MODULE = "from __future__ import annotations\n\n\ndef unrelated() -> None:\n    return None\n"

_STORY_FILE = "apps/cli/tests/stories/1_first_test.py"
_BASE_FILES = {
    "pyproject.toml": _ROOT_WS,
    "apps/cli/pyproject.toml": _CLI_MANIFEST,
    "apps/cli/src/demo/__init__.py": _ROOT_INIT,
    "apps/cli/src/demo/cli.py": _CLI_MODULE,
}

_OK_MESSAGE = "tests and helpers use public interfaces of CLI apps"


def _with_story(content: str) -> dict[str, str]:
    return {**_BASE_FILES, _STORY_FILE: f"# @story\n{content}"}


@pytest.fixture
def run_cli_py_tests(run_check_with_files: RunCheckWithFiles) -> RunCliPyTests:
    return partial(run_check_with_files, CHECK_ID)


def test_23_1_1_skips_repos_with_no_python_packages(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests({})
    assert result.findings == [skip("no Python packages")]


def test_23_1_2_skips_workspaces_with_no_cli_app(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests({
        "pyproject.toml": _ROOT_WS_LIB_ONLY,
        "packages/lib/pyproject.toml": _LIB_MANIFEST,
        "packages/lib/src/demolib/__init__.py": "",
    })
    assert result.findings == [skip("no cli apps")]


def test_23_2_1_resolves_the_root_module_from_build_backend_module_name(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests({
        "pyproject.toml": _ROOT_WS,
        "apps/cli/pyproject.toml": _CLI_MANIFEST,
        _STORY_FILE: "# @story\nfrom demo.internal import Thing\n",
    })
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — 'demo.internal'")]


def test_23_2_2_resolves_the_root_module_from_the_shallowest_init_file_when_module_name_is_absent(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    result = run_cli_py_tests({
        "pyproject.toml": _ROOT_WS,
        "apps/cli/pyproject.toml": _CLI_MANIFEST_NO_BUILD_BACKEND,
        "apps/cli/src/demo/__init__.py": "",
        "apps/cli/src/demo/sub/__init__.py": "",
        _STORY_FILE: "# @story\nfrom demo.other import Thing\n",
    })
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — 'demo.other'")]


def test_23_2_3_errors_when_the_root_module_cannot_be_resolved(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests({
        "pyproject.toml": _ROOT_WS,
        "apps/cli/pyproject.toml": _CLI_MANIFEST_NO_BUILD_BACKEND,
    })
    assert result.findings == [error("apps/cli: could not determine the package's import root")]


def test_23_3_1_passes_a_story_test_importing_only_public_names_of_the_root_module(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    result = run_cli_py_tests(_with_story("from demo import greet\n"))
    assert result.findings == [ok(_OK_MESSAGE)]


def test_23_3_2_passes_a_story_test_importing_public_names_of_the_cli_entry_module(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    result = run_cli_py_tests(_with_story("from demo.cli import app\n"))
    assert result.findings == [ok(_OK_MESSAGE)]


def test_23_3_3_fails_a_story_test_with_a_relative_import(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests(_with_story("from .util import helper\n"))
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — '.util'")]


def test_23_3_4_fails_a_story_test_importing_a_deep_submodule(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests(_with_story("from demo.internal import Thing\n"))
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — 'demo.internal'")]


def test_23_3_5_fails_a_story_test_importing_a_non_public_name_from_the_root_module(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    result = run_cli_py_tests(_with_story("from demo import _internal\n"))
    assert result.findings == [fail(f"{_STORY_FILE}: test imports non-public name '_internal' from 'demo'")]


def test_23_3_6_allows_a_story_test_to_import_a_third_party_module_directly(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests(_with_story("import pytest\n"))
    assert result.findings == [ok(_OK_MESSAGE)]


def test_23_3_7_rejects_an_internal_import_guarded_under_type_checking(run_cli_py_tests: RunCliPyTests) -> None:
    guarded = (
        "from __future__ import annotations\n\nfrom typing import TYPE_CHECKING\n\n"
        "if TYPE_CHECKING:\n    from demo.internal import Thing\n"
    )
    result = run_cli_py_tests(_with_story(guarded))
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — 'demo.internal'")]


def test_23_3_8_does_not_exempt_an_import_in_the_else_branch_of_a_type_checking_guard(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    guarded_else = (
        "from __future__ import annotations\n\nfrom typing import TYPE_CHECKING\n\n"
        "if TYPE_CHECKING:\n    pass\nelse:\n    from demo.internal import Thing\n"
    )
    result = run_cli_py_tests(_with_story(guarded_else))
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — 'demo.internal'")]


def test_23_3_9_restricts_the_public_surface_to_a_declared_all_list(run_cli_py_tests: RunCliPyTests) -> None:
    root_init = (
        '"""Demo package."""\n\n'
        "from __future__ import annotations\n\n\n"
        '__all__ = ["greet"]\n\n\n'
        'def greet() -> str:\n    return "hi"\n\n\n'
        'def other() -> str:\n    return "meh"\n'
    )
    files = {
        **_BASE_FILES,
        "apps/cli/src/demo/__init__.py": root_init,
        _STORY_FILE: "# @story\nfrom demo import other\n",
    }
    result = run_cli_py_tests(files)
    assert result.findings == [fail(f"{_STORY_FILE}: test imports non-public name 'other' from 'demo'")]


def test_23_3_10_does_not_exempt_a_guard_on_a_custom_non_typing_type_checking_attribute(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    guarded = (
        "from __future__ import annotations\n\n\nclass Fake:\n    TYPE_CHECKING = True\n\n\n"
        "if Fake.TYPE_CHECKING:\n    from demo.internal import Thing\n"
    )
    result = run_cli_py_tests(_with_story(guarded))
    assert result.findings == [fail(f"{_STORY_FILE}: test imports outside the public interface — 'demo.internal'")]


def test_23_3_11_resolves_a_nested_cli_entry_module_over_a_shallower_decoy_with_the_same_basename(
    run_cli_py_tests: RunCliPyTests,
) -> None:
    files = {
        "pyproject.toml": _ROOT_WS,
        "apps/cli/pyproject.toml": _CLI_MANIFEST_NESTED_ENTRY,
        "apps/cli/src/demo/__init__.py": _ROOT_INIT,
        "apps/cli/src/demo/cli.py": _DECOY_CLI_MODULE,
        "apps/cli/src/demo/sub/cli.py": _NESTED_CLI_MODULE,
        _STORY_FILE: "# @story\nfrom demo.sub.cli import app\n",
    }
    result = run_cli_py_tests(files)
    assert result.findings == [ok(_OK_MESSAGE)]


def test_23_4_1_skips_cleanly_when_a_package_has_no_story_test_files_yet(run_cli_py_tests: RunCliPyTests) -> None:
    result = run_cli_py_tests(_BASE_FILES)
    assert result.findings == [ok(_OK_MESSAGE)]


@pytest.mark.parametrize(
    "helper",
    ["tests/cli/conftest.py", "tests/shared/arrange.py", "apps/cli/tests/helper.py", "tests/cli/test_plain.py"],
)
def test_23_4_2_checks_fixtures_helpers_and_ordinary_tests(run_cli_py_tests: RunCliPyTests, helper: str) -> None:
    result = run_cli_py_tests({**_BASE_FILES, helper: "from demo.internal import Secret"})
    assert result.findings == [fail(f"{helper}: test imports outside the public interface — 'demo.internal'")]


@pytest.mark.parametrize(
    "statement",
    [
        "from demo.cli import internal",
        "import demo.cli as entry\nentry.internal.run()",
        'patch("demo.cli.internal.run")',
    ],
)
def test_23_4_3_importing_a_dependency_does_not_publish_it(run_cli_py_tests: RunCliPyTests, statement: str) -> None:
    result = run_cli_py_tests({**_with_story(statement), "apps/cli/src/demo/cli.py": "from demo import internal"})
    assert len(result.problems) == 1
    assert "non-public name 'internal'" in result.problems[0].message
