# @story
from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from code_metrics_fixtures import read_row

if TYPE_CHECKING:
    from pathlib import Path

    from code_metrics_fixtures import ReportRepo

pytestmark = pytest.mark.usefixtures("metrics_encoding")

TS_SOURCE = "// tally the total\nconst total = 1 + 2;\n\nconst label = total > 2 ? 'big' : 'small';\n"


def test_44_1_1_splits_typescript_into_prose_code_and_branches(report_repo: ReportRepo) -> None:
    report_repo.write("tally.ts", TS_SOURCE)
    report_repo.stage()
    result = report_repo.invoke("stats")
    assert result.exit_code == 0, result.output
    report = report_repo.read("line_and_token_stats.md")
    assert read_row(report, "Line Counts", ".ts") == {
        "Files": "1",
        "Prose": "33.3%",
        "Code": "66.7%",
        "Branch": "33.3%",
        "Total": "3",
    }
    assert int(read_row(report, "Lexical Token and CST Node Counts", ".ts")["CST"]) > 0
    assert int(read_row(report, "BPE Token Counts", ".ts")["Total"]) > 0


@pytest.mark.parametrize(
    ("path", "source", "language"),
    [
        ("ui.tsx", "export const ui = <p>hello</p>;\n", ".tsx"),
        ("a.mts", "export const a = true;\n", ".ts"),
        ("a.cts", "export const a = 42;\n", ".ts"),
        ("a.py", '"""Description."""\nif True:\n    print("hello")\n', "Python"),
        ("a.css", "p { color: red; }\n", "CSS"),
        ("a.html", '<p class="intro">hello</p>\n', "HTML"),
        ("a.json", '{"key": true}\n', "JSON"),
        ("a.jsonc", '// description\n{"key": 42}\n', "JSON"),
        ("a.yaml", "message: |\n  hello\n  world\n", "YAML"),
        ("a.toml", 'message = "hello"\n', "TOML"),
        ("a.nix", '{ message = "hello"; }\n', "Nix"),
        ("a.sh", 'if true; then echo "hello"; fi\n', "Shell"),
        ("a.sql", "CREATE TABLE sessions (id TEXT);\n", "SQL"),
        ("Dockerfile", '# base image\nFROM node:26\nRUN echo "hello"\n', "Dockerfile"),
    ],
)
def test_44_1_2_measures_each_supported_grammar_without_network_access(
    report_repo: ReportRepo, path: str, source: str, language: str
) -> None:
    report_repo.write(path, source)
    report_repo.stage()
    result = report_repo.invoke("stats")
    assert result.exit_code == 0, result.output
    report = report_repo.read("line_and_token_stats.md")
    assert read_row(report, "Line Counts", language)["Files"] == "1"
    assert int(read_row(report, "Lexical Token and CST Node Counts", language)["Total"]) > 0


def test_44_1_3_keeps_prose_unknown_languages_and_binaries_distinct(report_repo: ReportRepo) -> None:
    report_repo.write("readme.md", "# Title\n\nSome prose.\n")
    report_repo.write("notes.txt", "first\n\nsecond\n")
    report_repo.write("logo.png", "image\0binary")
    report_repo.stage()
    assert report_repo.invoke("stats").exit_code == 0
    report = report_repo.read("line_and_token_stats.md")
    assert read_row(report, "Line Counts", "Markdown")["Prose"] == "100.0%"
    assert read_row(report, "Line Counts", ".txt")["Code"] == "—"
    assert "- `logo.png` — binary" in report
    assert read_row(report, "Line Counts", "**Total**")["Files"] == "2"


def test_44_1_4_rolls_up_typescript_without_counting_it_twice(report_repo: ReportRepo) -> None:
    report_repo.write("a.ts", TS_SOURCE)
    report_repo.write("ui.tsx", "export const ui = <p>hello</p>;\n")
    report_repo.stage()
    assert report_repo.invoke("stats").exit_code == 0
    report = report_repo.read("line_and_token_stats.md")
    assert read_row(report, "Line Counts", "TypeScript")["Total"] == "4"
    assert read_row(report, "Line Counts", "**Total**")["Files"] == "2"


def test_44_2_1_includes_unchanged_files_and_ignores_untracked_files(report_repo: ReportRepo) -> None:
    report_repo.write("readme.md", "# Original\n")
    report_repo.stage()
    report_repo.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "baseline")
    report_repo.write("untracked.ts", TS_SOURCE)
    assert report_repo.invoke("stats").exit_code == 0
    report = report_repo.read("line_and_token_stats.md")
    assert "TLDR: prod 0/0 · infra 0/0 · tests 0/0" in report
    assert read_row(report, "Line Counts", "**Total**")["Files"] == "1"
    assert read_row(report, "Line Counts", "Markdown")["Total"] == "1"


def test_44_2_2_excludes_lockfiles_and_report_destinations(report_repo: ReportRepo) -> None:
    report_repo.write("readme.md", "# Title\n")
    report_repo.write("pnpm-lock.yaml", "lockfileVersion: 9\n")
    report_repo.write("uv.lock", "version = 1\n")
    report_repo.write("line_and_token_stats.md", "# Tracked stats report\n")
    report_repo.write("report.md", "# Previous report\n")
    report_repo.stage()
    assert report_repo.invoke("stats", "--out", "report.md").exit_code == 0
    assert read_row(report_repo.read("report.md"), "Line Counts", "**Total**")["Files"] == "1"


def test_44_2_3_uses_shared_source_categories_in_scoped_reports(report_repo: ReportRepo) -> None:
    report_repo.write(
        "cerberus.toml",
        '[source_oracle.types.prod]\nroots = ["services/*"]\n'
        '[source_oracle.types.infra]\nroots = ["services/ops"]\n'
        '[source_oracle.types.test]\nroots = ["services/checks"]\n'
        '[source_oracle.types.demo]\nroots = ["services/demo"]\n'
        '[source_oracle.types.docs]\nroots = ["services/docs"]\n'
        '[source_oracle.types.artifacts]\nroots = ["services/generated"]\n',
    )
    report_repo.write("services/api/server.ts", TS_SOURCE)
    report_repo.write("services/api/server.test.ts", TS_SOURCE)
    report_repo.write("services/demo/server.ts", TS_SOURCE)
    report_repo.write("services/ops/setup.ts", "// port configuration\nconst port = 80;\n")
    report_repo.write("services/ops/setup.test.ts", TS_SOURCE)
    report_repo.write("services/checks/cases.ts", TS_SOURCE)
    report_repo.write("services/docs/example.test.ts", TS_SOURCE)
    report_repo.write("services/generated/record.ts", TS_SOURCE)
    report_repo.stage()
    result = report_repo.invoke("stats", "services", "--title", "service corpus", "-o", "reports/services.md")
    assert result.exit_code == 0, result.output
    report = report_repo.read("reports/services.md")
    assert report.startswith("# Stats - service corpus\n\nTLDR: prod 2/48 · infra 1/13 · tests 6/144\n")
    assert read_row(report, "Line Counts", ".ts")["Files"] == "8"
    assert read_row(report, "Production Line Counts", ".ts")["Files"] == "1"


def test_44_3_1_reports_missing_repositories(report_repo: ReportRepo, tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside"
    outside.mkdir()
    missing = report_repo.invoke("stats", str(outside))
    assert missing.exit_code == 1
    assert "not inside a git repository" in missing.stderr


def test_44_3_2_refuses_to_overwrite_a_linked_file(report_repo: ReportRepo) -> None:
    source = report_repo.write("main.ts", TS_SOURCE)
    report_repo.stage()
    (report_repo.root / "line_and_token_stats.md").symlink_to(source)
    result = report_repo.invoke("stats")
    assert result.exit_code == 1
    assert "symbolic link" in result.stderr
    assert source.read_text() == TS_SOURCE


def test_44_4_1_measures_staged_changes_without_including_unstaged_edits(report_repo: ReportRepo) -> None:
    report_repo.write("apps/example/main.ts", "const original = 1;\n")
    report_repo.write("deleted.ts", "const removed = 1;\n")
    report_repo.stage()
    report_repo.git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-qm", "baseline")
    report_repo.write("apps/example/main.ts", "const staged = 2;\n")
    report_repo.write("added.ts", "const added = 3;\n")
    report_repo.git("rm", "deleted.ts")
    report_repo.stage()
    assert report_repo.invoke("stats").exit_code == 0
    expected = report_repo.read("line_and_token_stats.md")
    report_repo.write("apps/example/main.ts", "const unstaged = 4;\nconst extra = 5;\n")
    report_repo.write("added.ts", "const unstagedAddition = 6;\nconst extra = 7;\n")
    report_repo.write("deleted.ts", "const restoredOnlyInWorktree = 8;\n")
    before_index = report_repo.git("ls-files", "--stage")
    before_diff = report_repo.git("diff")
    assert report_repo.invoke("stats").exit_code == 0
    assert report_repo.read("line_and_token_stats.md") == expected
    assert read_row(expected, "Line Counts", ".ts")["Files"] == "2"
    assert read_row(expected, "Line Counts", ".ts")["Total"] == "2"
    assert report_repo.git("ls-files", "--stage") == before_index
    assert report_repo.git("diff") == before_diff


def test_44_4_2_uses_staged_classification_and_excludes_the_report(report_repo: ReportRepo) -> None:
    report_repo.write("cerberus.toml", '[source_oracle.types.prod]\nroots = ["services"]\n')
    report_repo.write("services/main.ts", "const example = 1;\n")
    report_repo.write("line_and_token_stats.md", "# Previous report\n")
    report_repo.stage()
    assert report_repo.invoke("stats").exit_code == 0
    expected = report_repo.read("line_and_token_stats.md")
    report_repo.write("cerberus.toml", '[source_oracle.types.docs]\nroots = ["services"]\n')
    assert report_repo.invoke("stats").exit_code == 0
    assert report_repo.read("line_and_token_stats.md") == expected
    assert read_row(expected, "Production Line Counts", ".ts")["Files"] == "1"


def test_44_4_3_handles_staged_deletion_of_the_last_file(report_repo: ReportRepo) -> None:
    report_repo.write("only.ts", "const example = 1;\n")
    report_repo.stage()
    report_repo.git("rm", "-f", "only.ts")
    assert report_repo.invoke("stats").exit_code == 0
    assert "TLDR: prod 0/0 · infra 0/0 · tests 0/0" in report_repo.read("line_and_token_stats.md")


def test_44_4_4_preserves_report_when_staged_classification_is_invalid(report_repo: ReportRepo) -> None:
    report_repo.write("cerberus.toml", "invalid = [")
    report_repo.write("main.ts", "const example = 1;\n")
    report_repo.stage()
    report_repo.write("line_and_token_stats.md", "Previous report\n")
    before = report_repo.git("ls-files", "--stage")
    assert report_repo.invoke("stats").exit_code != 0
    assert report_repo.read("line_and_token_stats.md") == "Previous report\n"
    assert report_repo.git("ls-files", "--stage") == before


def test_44_4_5_counts_linked_source_once(report_repo: ReportRepo) -> None:
    report_repo.write("main.ts", TS_SOURCE)
    (report_repo.root / "alias.ts").symlink_to("main.ts")
    report_repo.stage()
    result = report_repo.invoke("stats")
    assert result.exit_code == 0, result.output
    assert read_row(report_repo.read("line_and_token_stats.md"), "Line Counts", ".ts")["Files"] == "1"


def test_44_4_6_unresolved_conflicts_preserve_the_previous_report(report_repo: ReportRepo) -> None:
    ours = report_repo.git("hash-object", "-w", "--stdin", stdin=TS_SOURCE).strip()
    theirs = report_repo.git("hash-object", "-w", "--stdin", stdin="const staged = 2;\n").strip()
    report_repo.git("update-index", "--index-info", stdin=f"100644 {ours} 2\tmain.ts\n100644 {theirs} 3\tmain.ts\n")
    report_repo.write("line_and_token_stats.md", "Previous report\n")
    result = report_repo.invoke("stats")
    assert result.exit_code == 1
    assert "Resolve index conflicts" in result.stderr
    assert report_repo.read("line_and_token_stats.md") == "Previous report\n"
