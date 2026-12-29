# @story
"""Observe CLI reports, live terminal output and saved logs."""

import re
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from act_fixtures import Totchef
    from arrange_fixtures import FakeHttp, FakeSystem, FakeTerminal, RecipeBuilder
    from container_fixtures import ContainerRun

# 8.1 See a clear, color-coded report of what happened


@pytest.mark.usefixtures("color_output")
def test_t8_1_1_report_table_color_coded_on_terminal_plain_toon_otherwise(
    scenario: Callable[[], RecipeBuilder],
    chef: Callable[[RecipeBuilder], Totchef],
    terminal: FakeTerminal,
    totchef: Totchef,
) -> None:
    (
        """A table with cook-node/before/current/latest/action; rich color-coded on a """
        """terminal, plain TOON text on a non-terminal."""
    )
    totchef.recipe.declares("file", "f", path=str(totchef.workdir / "f"), content="X\n")

    plan = totchef.plan()
    assert '{"cook-node",before,current,latest,action}' in plan.report  # plain TOON off-terminal
    plan.assert_colored("would apply", "yellow")  # a pending change → yellow

    totchef.up().assert_colored("applied", "green")  # a change made → green

    boom = scenario().declares("bash", "boom", apply="explode")
    terminal.arrange("explode", exit_code=1)
    chef(boom).up().assert_colored("failed", "red bold")  # a failure → red


def test_t8_1_2_up_shows_changed_rows_plus_footer_plan_shows_all(
    recipe: RecipeBuilder, totchef: Totchef, tmp_path: Path
) -> None:
    """A real up shows only changed/failed rows plus a footer (unchanged count, elapsed); a plan shows every row."""
    settled = tmp_path / "settled"
    settled.write_text("X\n")
    settled.chmod(0o644)
    recipe.declares("file", "settled", path=str(settled), content="X\n")
    recipe.declares("file", "changed", path=str(tmp_path / "changed"), content="Y\n")

    plan = totchef.plan()
    assert "file.settled" in plan.report  # plan shows all …
    assert "file.changed" in plan.report  # … every row

    report = totchef.up()
    assert "file.changed" in report.report  # up shows only the changed row …
    assert "file.settled" not in report.report  # … and hides the unchanged one
    report.assert_shows("file.settled", "unchanged")  # though it is still in the results
    assert "1 unchanged" in report.report  # the footer summarizes what was left alone


def test_t8_1_3_content_hash_diffs_humanized_matches_or_differs(
    recipe: RecipeBuilder, totchef: Totchef, tmp_path: Path
) -> None:
    (
        """A hash equal to the rendered recipe content reads `matches`, a drifting one """
        """`differs`, a missing file `absent`; `latest` carries the short content id."""
    )
    drift = tmp_path / "drift"
    drift.write_text("OLD\n")  # exists but will be rewritten
    settled = tmp_path / "settled"
    settled.write_text("SAME\n")  # already matches
    settled.chmod(0o644)  # …and mode
    recipe.declares("file", "drift", path=str(drift), content="NEW\n")
    recipe.declares("file", "settled", path=str(settled), content="SAME\n")
    recipe.declares("file", "fresh", path=str(tmp_path / "fresh"), content="NEW\n")

    plan = totchef.plan()

    assert 'file.drift,differs,differs,"#21998928",would apply' in plan.report  # #sha256("NEW\n")[:8]
    assert 'file.settled,matches,matches,"#e4426b0f",ok' in plan.report  # #sha256("SAME\n")[:8]
    assert 'file.fresh,absent,absent,"#21998928",would apply' in plan.report

    report = totchef.up()

    assert 'file.drift,differs,matches,"#21998928",applied' in report.full_table
    assert 'file.fresh,absent,matches,"#21998928",applied' in report.full_table


def test_t8_1_4_before_and_current_diverge_on_upgrade(
    recipe: RecipeBuilder, terminal: FakeTerminal, totchef: Totchef, system: FakeSystem
) -> None:
    (
        """After an upgrade, `before` shows the pre-sync version and `current` shows the """
        """post-sync version, so the row reads as a real diff."""
    )
    recipe.declares("url", "claude", url="https://claude.ai/install.sh", update_action=["update"])
    system.has("claude")
    terminal.arrange("claude --version", "2.1.152")  # pre-sync probe

    def _claude_now_updated() -> None:
        terminal.arrange("claude --version", "2.1.153")

    terminal.arrange("claude update", effect=_claude_now_updated)  # post-sync probe sees the new version

    report = totchef.up()

    report.assert_shows("url.claude", "upgraded")
    assert "url.claude,2.1.152,2.1.153,—,upgraded" in report.full_table  # before ≠ current after a real version bump


def test_t8_1_5_failed_install_keeps_before_equal_current(
    recipe: RecipeBuilder, terminal: FakeTerminal, http: FakeHttp, totchef: Totchef, system: FakeSystem
) -> None:
    """A failed install reads `before == current ≠ latest` — the row tells the operator the new version didn't land."""
    recipe.declares("uv", packages=["brokentool"])
    system.has("uv")
    http.arrange("pypi.org/pypi/brokentool/json", '{"info": {"version": "1.0"}}')
    terminal.arrange("uv tool list", "")  # nothing installed yet
    terminal.arrange("uv tool install brokentool", exit_code=1)  # the install errors

    report = totchef.up()

    report.assert_hard_failed()
    assert 'uv.brokentool,(none),(none),"1.0",failed' in report.full_table  # before == current, latest unmet


# 8.2 Watch progress while a long run executes


@pytest.fixture(scope="module")
def interactive_run(run_in_container: Callable[..., str]) -> tuple[str, str]:
    transcript = run_in_container(
        """set -e
echo '[bash.first]
apply="echo first-output"
[bash.second]
depends_on=["bash.first"]
apply="echo second-output >&2"' > recipe.toml
TERM=xterm totchef up --recipe ~/recipe.toml
echo ---saved-log---
cat ~/.local/state/totchef/logs/*.log
""",
        "--tty",
    )
    terminal, log = transcript.split("---saved-log---")
    return terminal, log


def test_t8_2_1_transient_progress_bar_cleared_on_exit(interactive_run: tuple[str, str]) -> None:
    terminal, _ = interactive_run
    progress, report = terminal.rsplit("Report", 1)
    assert "Cooking" in progress
    assert "0/2" in progress
    assert "2/2" in progress
    assert re.search(r"\d+:\d\d:\d\d", progress.split("Cooking", 1)[1].splitlines()[0])
    assert "\x1b[2K" in progress.rsplit("Cooking", 1)[1]
    assert progress.rindex("completed") < progress.rindex("\x1b[2K")
    assert "Cooking" not in report


def test_t8_2_2_log_lines_colorized_and_tagged_per_cook(interactive_run: tuple[str, str]) -> None:
    terminal, _ = interactive_run

    def colors(name: str) -> set[str]:
        tags = re.findall(r"\x1b\[([\d;]+)m" + re.escape(name) + r" +\x1b\[0m", terminal)
        assert len(tags) > 1
        return set(tags)

    first = colors("bash.first")
    second = colors("bash.second")
    assert len(first) == len(second) == 1
    assert first != second


def test_t8_2_3_start_and_completion_lines_announce_waits_and_unblocks(interactive_run: tuple[str, str]) -> None:
    _, log = interactive_run
    assert re.search(r"bash.first +INFO +started.*queueing: bash.second", log)
    assert re.search(r"bash.first +INFO +completed .*unlocked: bash.second", log)
    assert "depends_on bash.first" in log


# 8.3 Keep a timestamped log of every run


def test_t8_3_1_timestamped_log_under_user_state_dir_chowned_back(
    apply_in_container: Callable[[str, list[str]], ContainerRun],
) -> None:
    (
        """A run's timestamped log under the user's state dir is chowned back, so the """
        """operator owns it though the apply ran as root. In a container."""
    )
    run = apply_in_container('[file.f]\npath = "/home/tester/f"\ncontent = "x\\n"\n', ["/home/tester/f"])

    assert run.log_owner == "tester", run.transcript


def test_t8_3_2_terminal_and_log_show_cook_output_in_order(interactive_run: tuple[str, str]) -> None:
    for transcript in interactive_run:
        assert re.findall(r"(?:first|second)-output", transcript) == ["first-output", "second-output"]
        assert transcript.index("second-output") < transcript.index("Report")
        assert not re.search(r"\b[a-f0-9]{32}\b", transcript)


def test_t8_3_3_dry_run_shows_only_plan_on_terminal_but_logs_everything(run_in_container: Callable[..., str]) -> None:
    transcript = run_in_container(
        """set -e
echo '[bash.preview]
apply="echo changed"' > recipe.toml
totchef plan --recipe ~/recipe.toml
echo ---saved-log---
cat ~/.local/state/totchef/logs/*.log
"""
    )
    terminal, log = transcript.split("---saved-log---")
    assert "bash.preview" in terminal
    assert "would apply" in terminal
    assert "started" not in terminal
    assert "completed" not in terminal
    assert "started" in log
    assert "completed" in log


def test_t8_3_4_a_failed_run_names_its_log_file(
    scenario: Callable[[], RecipeBuilder], chef: Callable[[RecipeBuilder], Totchef], terminal: FakeTerminal
) -> None:
    (
        """A failed run's final summary names the run's log file, so an operator who saw """
        """only the report knows which file to open for the captured error."""
    )
    boom = scenario().declares("bash", "boom", apply="explode")
    terminal.arrange("explode", exit_code=1)

    report = chef(boom).up()

    report.assert_hard_failed()
    report.assert_logged("apply aborted; full log:")
    report.assert_logged(".log")


def test_t8_3_5_every_run_logs_the_totchef_version_up_front(
    recipe: RecipeBuilder, totchef: Totchef, tmp_path: Path, totchef_version: str
) -> None:
    """Every plan/up logs `totchef <version>` first, naming the exact build behind any log file or scrollback."""
    recipe.declares("file", "f", path=str(tmp_path / "f"), content="X\n")

    for run in (totchef.plan(), totchef.up()):
        run.assert_logged(f"totchef {totchef_version}")
        assert f"totchef {totchef_version}" in run.logs.splitlines()[0]


# 8.4 See follow-up actions after the report


def test_t8_4_1_delayed_messages_print_after_the_report_labeled_by_cook_node(
    recipe: RecipeBuilder, totchef: Totchef, tmp_path: Path
) -> None:
    (
        """A cook's delayed_message is logged live, then repeated in an `Action required` """
        """block after the report, labeled by cook node; none for a dry run."""
    )
    source = tmp_path / "brave.desktop"
    source.write_text("[Desktop Entry]\nExec=/usr/bin/brave %U\n")
    recipe.declares("desktop", "brave", desktop=str(source), switches=["use-gl=egl"])

    plan = totchef.plan()
    assert "Action required" not in plan.terminal_report  # a dry run applies nothing, so no follow-ups

    report = totchef.up()

    report.assert_logged("Restart the app to apply the new Exec= line.")  # still emitted live during the session
    shown = report.terminal_report
    assert shown.index("Report") < shown.index("Action required")  # the block follows the report table
    block = shown.split("Action required", 1)[1]
    assert "desktop.brave" in block  # labeled with the cook node that asks for it
    assert "Restart the app to apply the new Exec= line." in block

    rerun = totchef.up()
    assert "Action required" not in rerun.terminal_report  # nothing changed, nothing to follow up
