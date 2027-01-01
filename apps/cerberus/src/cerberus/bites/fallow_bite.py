"""Run pinned Fallow analyses for dead code, cycles and complexity."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from cerberus.models import CheckResult, Scope
from cerberus.shared.external_tools import pnpm_policy, subprocess_runner
from cerberus.shared.workspace_packages import workspace_members

if TYPE_CHECKING:
    import subprocess

    from cerberus.models import Repo
    from cerberus.shared.repository.context import Context

ID = "fallow"
SUMMARY = "fallow finds no unused code, circular imports, or functions above its complexity thresholds"
SCOPE = Scope.CONTENT

_SHARED_FLAGS = ["--quiet", "--fail-on-findings", "--format", "json"]

_MAX_INLINE_FINDINGS = 25
_REPORTS_DIR_NAME = ".reports"
_HEALTH_REPORT_FILENAME = "fallow-health.json"
_DEAD_CODE_REPORT_FILENAME = "fallow-dead-code.json"


def _load_report(report_path: Path) -> dict[str, Any] | None:
    try:
        parsed: dict[str, Any] = json.loads(report_path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    return parsed


_COMPLEXITY_METRICS = (
    ("cyclomatic", "max_cyclomatic_threshold", "cyclomatic", "high-cyclomatic-complexity"),
    ("cognitive", "max_cognitive_threshold", "cognitive", "high-cognitive-complexity"),
    ("crap", "max_crap_threshold", "CRAP", "high-crap-score"),
)


_MAINTAINABILITY_SCALE = ((85, "good"), (65, "moderate"))


def _maintainability_rating(score: float) -> str:
    return next((word for floor, word in _MAINTAINABILITY_SCALE if score >= floor), "low")


def _health_status_line(report: dict[str, Any]) -> str | None:
    summary = report.get("summary", {})
    above = summary.get("functions_above_threshold")
    analyzed = summary.get("functions_analyzed")
    maintainability = summary.get("average_maintainability")
    parts = []
    if above is not None:
        parts.append(f"{above} above threshold")
    if analyzed is not None:
        parts.append(f"{analyzed} analyzed")
    if maintainability is not None:
        parts.append(f"maintainability {maintainability:.1f} ({_maintainability_rating(maintainability)})")
    if not parts:
        return None
    glyph = "✗" if above else "✓"
    return f"{glyph} " + " · ".join(parts)


def _complexity_lines(report: dict[str, Any], rules: dict[str, str]) -> list[str]:
    thresholds = report["summary"]
    lines = []
    for finding in report["findings"]:
        offender = finding["details"]
        metrics = ", ".join(
            f"{label} {offender[metric]:g}/{thresholds[threshold]:g}"
            for metric, threshold, label, rule in _COMPLEXITY_METRICS
            if metric in offender and threshold in thresholds and rules.get(rule) != "off"
        )
        lines.append(f"    {offender['path']}:{offender['line']} {offender['name']} — {metrics}")
    return lines


def _dead_code_entry_name(entry: dict[str, Any]) -> str | None:
    parent_name = entry.get("parent_name")
    member_name = entry.get("member_name")
    if parent_name and member_name:
        return f"{parent_name}.{member_name}"
    return (
        entry.get("export_name")
        or entry.get("name")
        or entry.get("package_name")
        or member_name
        or entry.get("specifier")
    )


def _dead_code_issue_lines(report: dict[str, Any]) -> list[str]:
    lines = []
    for finding in report.get("findings", []):
        location = finding["location"]
        path = location["path"]
        if "line" in location:
            path += f":{location['line']}"
        name = _dead_code_entry_name(finding["details"])
        suffix = f" {name}" if name else ""
        lines.append(f"    {finding['rule']}: {path}{suffix}")
    return lines


def _persist_report(ctx: Context, report: dict[str, Any], filename: str) -> Path:
    repo_root = ctx.source.root.resolve()
    reports_dir = repo_root / _REPORTS_DIR_NAME
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / filename
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report_path.relative_to(repo_root)


@dataclass(frozen=True)
class _Analysis:
    outcome: subprocess.CompletedProcess[str]
    report: dict[str, Any] | None


def _record_dead_code(res: CheckResult, ctx: Context, analysis: _Analysis, *, verbose: bool, runner: str) -> None:
    outcome, report = analysis.outcome, analysis.report
    if outcome.returncode == 0:
        return
    rerun_hint = f"run `{runner} {pnpm_policy.format_spec('fallow')} dead-code` locally for details"
    issue_count = report.get("total_findings") if report is not None else None
    if report is None or issue_count is None:
        res.fail(f"fallow dead-code exited {outcome.returncode}; {rerun_hint}")
        return
    issue_lines: list[str] = _dead_code_issue_lines(report) if verbose else []
    if not issue_lines:
        res.fail(f"fallow found {issue_count} dead-code issues; {rerun_hint}")
    elif len(issue_lines) > _MAX_INLINE_FINDINGS:
        report_path = _persist_report(ctx, report, _DEAD_CODE_REPORT_FILENAME)
        res.fail(f"fallow found {issue_count} dead-code issues; see {report_path}")
    else:
        res.fail("\n".join([f"fallow found {issue_count} dead-code issues", *issue_lines]))


def _record_complexity(res: CheckResult, ctx: Context, analysis: _Analysis, *, runner: str) -> None:
    outcome, report = analysis.outcome, analysis.report
    if outcome.returncode == 0:
        return
    offenders = report.get("findings") if report is not None else None
    if report is None or not offenders:
        res.fail(
            f"fallow health exited {outcome.returncode};"
            f" run `{runner} {pnpm_policy.format_spec('fallow')} health` locally for details"
        )
        return
    header = _health_status_line(report) or f"fallow found {len(offenders)} functions above its complexity thresholds"
    if len(offenders) > _MAX_INLINE_FINDINGS:
        report_path = _persist_report(ctx, report, _HEALTH_REPORT_FILENAME)
        res.fail(f"{header}; see {report_path}")
    else:
        res.fail("\n".join([header, *_complexity_lines(report, ctx.config.fallow_rules)]))


def _packageless_member_dirs(repo: Repo, ctx: Context) -> list[str]:
    repo_root = ctx.source.root.resolve()
    members = workspace_members.member_paths(repo_root, workspace_members.ts_member_globs(repo, ctx))
    return [m.relative_to(repo_root).as_posix() for m in members if not (m / "package.json").is_file()]


def _validate_inputs(ctx: Context, res: CheckResult) -> None:
    repo_root = ctx.source.root.resolve()
    for entry in ctx.config.fallow_entry_points:
        path = (repo_root / entry).resolve()
        if not path.is_relative_to(repo_root) or not path.is_file():
            res.fail(f"fallow.entry must name existing repository files: {entry}")
    if ctx.config.fallow_rules["high-crap-score"] != "off":
        coverage_path = (repo_root / ctx.config.fallow_coverage_report).resolve()
        if not coverage_path.is_relative_to(repo_root):
            res.fail("fallow.health.coverage must be inside the repository")
        elif not coverage_path.is_file():
            res.fail(
                f"fallow.health.coverage must name an existing repository file: {ctx.config.fallow_coverage_report}"
            )


def _run_analyses(ctx: Context, ignored_dirs: list[str]) -> dict[str, _Analysis]:
    analyses: dict[str, _Analysis] = {}
    coverage_path = (ctx.source.root / ctx.config.fallow_coverage_report).resolve()
    with tempfile.TemporaryDirectory(prefix="cerberus-fallow-") as shield_dir:
        config_path = Path(shield_dir) / "fallow.json"
        shield_config: dict[str, Any] = {
            "ignorePatterns": ignored_dirs,
            "duplication": {"ignoreDefaults": False, "tests": {"ignore": False}},
            "rules": ctx.config.fallow_rules,
        }
        if ctx.config.fallow_entry_points:
            shield_config["entry"] = list(ctx.config.fallow_entry_points)
        config_path.write_text(json.dumps(shield_config))
        flags = [*_SHARED_FLAGS, "--root", str(ctx.source.root.resolve()), "--config", str(config_path)]
        for analysis in ("dead-code", "health"):
            # The pnpx subprocess chain can truncate large reports written to stdout.
            report_path = Path(shield_dir) / f"{analysis}-report.json"
            coverage_flags: list[str] = []
            if analysis == "health" and ctx.config.fallow_rules["high-crap-score"] != "off":
                coverage_flags = ["--coverage", str(coverage_path), "--crap-coverage", ctx.config.fallow_crap_coverage]
            argv = [
                "pnpx",
                pnpm_policy.format_spec("fallow"),
                analysis,
                *flags,
                *coverage_flags,
                "--output-file",
                str(report_path),
            ]
            outcome = subprocess_runner.run(argv, cwd=Path(shield_dir))
            analyses[analysis] = _Analysis(outcome, _load_report(report_path))
    return analyses


def run(repo: Repo, ctx: Context) -> CheckResult:
    res = CheckResult(ID, repo.name)
    if ctx.file(repo, "package.json") is None:
        res.skip("no package.json")
        return res
    _validate_inputs(ctx, res)
    if res.problems:
        return res
    try:
        analyses = _run_analyses(ctx, _packageless_member_dirs(repo, ctx))
    except yaml.YAMLError as exc:
        res.error(f"pnpm-workspace.yaml is not valid YAML: {exc}")
        return res
    except subprocess_runner.ToolNotFoundError as exc:
        res.error(str(exc))
        return res
    _record_dead_code(res, ctx, analyses["dead-code"], verbose=ctx.verbose, runner="pnpx")
    _record_complexity(res, ctx, analyses["health"], runner="pnpx")
    if not res.findings:
        if analyses["health"].report is not None:
            res.detail = _health_status_line(analyses["health"].report)
        res.ok("fallow found no dead code, cycles, or complexity offenders")
    return res
