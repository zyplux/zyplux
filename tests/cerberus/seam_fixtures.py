"""Run registered bites on test repositories and substitute external dependencies."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass, field
from functools import partial
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING, Protocol
from urllib.parse import quote

import httpx
import pytest
from cerberus import get_tool_pins, models, run_bite

if TYPE_CHECKING:
    from collections.abc import Callable


class RunCheckWithFiles(Protocol):
    """Run a check by id against a temporary checkout, optionally under a repo cerberus.toml overlay."""

    def __call__(self, check_id: str, files: dict[str, str], config_toml: str | None = None) -> models.CheckResult: ...


type RunCheckWithWorkflows = Callable[[str, dict[str, str]], models.CheckResult]
type RunCheckOnDisk = Callable[..., models.CheckResult]
type NpmToolSpec = Callable[[str], str]


def _write_files(root: Path, files: dict[str, str]) -> None:
    for path, content in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)


@pytest.fixture
def run_check_with_files(tmp_path: Path) -> RunCheckWithFiles:
    def _run(check_id: str, files: dict[str, str], config_toml: str | None = None) -> models.CheckResult:
        with tempfile.TemporaryDirectory(dir=tmp_path) as directory:
            root = Path(directory)
            _write_files(root, files)
            if config_toml is not None:
                (root / "cerberus.toml").write_text(config_toml)
            return run_bite(check_id, root)

    return _run


@pytest.fixture
def run_check_with_workflows(run_check_with_files: RunCheckWithFiles) -> RunCheckWithWorkflows:
    def _run(check_id: str, workflows: dict[str, str]) -> models.CheckResult:
        return run_check_with_files(check_id, {f".github/workflows/{name}": text for name, text in workflows.items()})

    return _run


@pytest.fixture
def run_check_on_disk(tmp_path: Path) -> RunCheckOnDisk:
    def _run(check_id: str, files: dict[str, str], *, fix: bool = False, verbose: bool = False) -> models.CheckResult:
        _write_files(tmp_path, files)
        return run_bite(check_id, tmp_path, fix=fix, verbose=verbose)

    return _run


@pytest.fixture
def no_git(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", "")


@pytest.fixture
def rumdl_canonical() -> str:
    return tomllib.loads(resources.files("cerberus").joinpath("cerberus.toml").read_text())["rumdl"]["canonical"]


@pytest.fixture
def npm_tool_pins() -> dict[str, str]:
    return get_tool_pins()


@pytest.fixture
def npm_tool_spec(npm_tool_pins: dict[str, str]) -> NpmToolSpec:
    return lambda name: f"{name}@{npm_tool_pins[name]}"


def _strip_pin(spec: str) -> str:
    name = spec.rpartition("@")[0]
    return name or spec


@dataclass
class FakeProc:
    """Serve external tool output without launching the tools.

    Outcomes are served per tool — the program a `pnpx <tool> ...` invocation
    launches, or `argv[0]` itself for direct invocations; a version-pinned
    spec (`tool@1.2.3`) is served under the bare tool name. A tool that runs
    distinct subcommands can be served per subcommand via a `"tool subcommand"`
    key. `output_files` are written into the directory the invocation names
    after `--output`, mimicking tools that emit report files there.
    `serve_report_file` writes to the single file path the invocation names
    after `--output-file`, mimicking a tool that writes one named report file
    rather than a directory of them — real fallow does this so a large report
    never has to cross the subprocess stdout pipe. `config_snapshots` captures
    the content of the file each invocation names after `--config` — checks
    write that file into a temp dir that is gone by the time a test can look,
    so the double reads it at call time.
    """

    outcomes: dict[str, subprocess.CompletedProcess[str]] = field(default_factory=dict)
    served_output_files: dict[str, dict[str, str]] = field(default_factory=dict)
    served_report_files: dict[str, str] = field(default_factory=dict)
    calls: list[tuple[list[str], Path | None]] = field(default_factory=list)
    config_snapshots: list[str] = field(default_factory=list)
    missing: set[str] = field(default_factory=set)

    def serve(
        self,
        tool: str,
        *,
        returncode: int = 0,
        stdout: str = "",
        stderr: str = "",
        output_files: dict[str, str] | None = None,
    ) -> None:
        self.outcomes[tool] = subprocess.CompletedProcess([tool], returncode, stdout, stderr)
        if output_files is not None:
            self.served_output_files[tool] = dict(output_files)

    def serve_report_file(self, tool: str, content: str) -> None:
        self.served_report_files[tool] = content

    def serve_missing(self, tool: str) -> None:
        self.missing.add(tool)

    def _write_output_files(self, tool: str, argv: list[str]) -> None:
        files = self.served_output_files.get(tool)
        if files is None or "--output" not in argv:
            return
        out_dir = Path(argv[argv.index("--output") + 1])
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (out_dir / name).write_text(text, encoding="utf-8")

    def _write_report_file(self, tool: str, argv: list[str]) -> None:
        content = self.served_report_files.get(tool)
        if content is None or "--output-file" not in argv:
            return
        out_path = Path(argv[argv.index("--output-file") + 1])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")

    def _snapshot_config_file(self, argv: list[str]) -> None:
        if "--config" in argv:
            self.config_snapshots.append(Path(argv[argv.index("--config") + 1]).read_text(encoding="utf-8"))

    def run(self, argv: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        self.calls.append((list(argv), cwd))
        if argv[0] in self.missing:
            raise FileNotFoundError(argv[0])
        self._snapshot_config_file(argv)
        launched = argv[1:] if argv[0] == "pnpx" and len(argv) > 1 else argv
        launched_tool = _strip_pin(launched[0])
        subcommand_key = " ".join([launched_tool, *launched[1:2]])
        tool = subcommand_key if subcommand_key in self.outcomes else launched_tool
        self._write_output_files(tool, argv)
        self._write_report_file(tool, argv)
        outcome = self.outcomes[tool]
        return subprocess.CompletedProcess(argv, outcome.returncode, outcome.stdout, outcome.stderr)


@pytest.fixture
def fake_proc(monkeypatch: pytest.MonkeyPatch) -> FakeProc:
    fake = FakeProc()
    execute = subprocess.run
    find = shutil.which

    def which(tool: str) -> str | None:
        if tool in fake.missing:
            return None
        return find(tool) if tool in {"git", "just"} else tool

    def run(argv: list[str], **options: object) -> subprocess.CompletedProcess[str]:
        cwd = options.get("cwd")
        assert cwd is None or isinstance(cwd, Path)
        if Path(argv[0]).name in {"git", "just"} and Path(argv[0]).name not in fake.outcomes:
            return execute(argv, capture_output=True, text=True, check=False, cwd=cwd)
        return fake.run(argv, cwd=cwd)

    monkeypatch.setattr(shutil, "which", which)
    monkeypatch.setattr(subprocess, "run", run)
    return fake


@dataclass
class FakeRegistry:
    """Registry responses served through the shared HTTP transport."""

    payloads: dict[tuple[str, str], object] = field(default_factory=dict)
    requests: list[tuple[str, str]] = field(default_factory=list)
    request_headers: list[dict[str, str]] = field(default_factory=list)

    def serve_npm(
        self,
        package: str,
        latest: str,
        *,
        host: str = "registry.npmjs.org",
        release_times: dict[str, str] | None = None,
    ) -> None:
        encoded = quote(package, safe="")
        release_times = {latest: "2000-01-01T00:00:00Z"} if release_times is None else release_times
        self.payloads[host, f"/{encoded}"] = {
            "dist-tags": {"latest": latest},
            "versions": {version: {} for version in release_times},
            "time": release_times,
        }

    def serve_pypi(self, distribution: str, latest: str) -> None:
        self.payloads["pypi.org", f"/pypi/{distribution}/json"] = {"info": {"version": latest}}

    def serve_ghcr(self, image: str, tags: list[str]) -> None:
        self.payloads["ghcr.io", f"/token?service=ghcr.io&scope=repository:{image}:pull"] = {"token": "anonymous"}
        self.payloads["ghcr.io", f"/v2/{image}/tags/list"] = {"tags": tags}

    def respond(self, request: httpx.Request) -> httpx.Response:
        host, path = request.url.host, request.url.raw_path.decode()
        self.requests.append((host, path))
        self.request_headers.append(dict(request.headers))
        if (host, path) not in self.payloads:
            failure = f"https://{host}{path}: connection refused"
            raise httpx.ConnectError(failure, request=request)
        return httpx.Response(200, json=self.payloads[host, path], request=request)


@pytest.fixture
def fake_registry(monkeypatch: pytest.MonkeyPatch, fake_proc: FakeProc) -> FakeRegistry:
    for name in ("NODE_AUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN", "GITHUB_ACTOR"):
        monkeypatch.delenv(name, raising=False)
    fake_proc.serve("gh auth", returncode=1)
    fake = FakeRegistry()
    monkeypatch.setattr(httpx, "Client", partial(httpx.Client, transport=httpx.MockTransport(fake.respond)))
    return fake
