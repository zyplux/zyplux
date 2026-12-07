(
    """VersionedCook for [skills] — Claude Code skills fetched from GitHub repos via the `skills` CLI (skills.sh), """
    """run through `pnpx`. Every add targets `--agent claude-code universal`: two distinct agent dirs keep the CLI """
    """in symlink mode (a single-agent add silently switches to copy mode and strands the store), so each """
    """skill's files live once in the canonical ~/.agents/skills store — the source of truth any agent can """
    """share — and ~/.claude/skills/<skill> symlinks into it. An agent entry that isn't that symlink (say a """
    """real-dir copy from an old copy-mode install) is drift: its upstream state reports unknown, which re-adds """
    """the repo and lets the CLI replace the copy with the symlink. The CLI's own """
    """~/.agents/.skill-lock.json holds one entry per skill, whose `skillFolderHash` (the GitHub tree SHA of the """
    """skill's folder) is the only content-change signal — the lockfile's `updatedAt` is rewritten on every """
    """`add`, changed or not. `find_latest` asks upstream with one unauthenticated GitHub trees call per """
    """installed repo (the same endpoint the CLI's own `update` uses, minus its token fallback), so a repo """
    """whose skills all match upstream skips `skills add` entirely; an unreachable GitHub degrades to """
    """refresh-every-run. The report is one row per installed skill, keyed `<repo>/<skill>`, valued by the """
    """skill's declared version (SKILL.md frontmatter, then package.json, then pyproject.toml) plus a short """
    """`#hash` content id; a never-installed repo's skills are unknowable before its first `add`, so it plans """
    """as a single repo row that the final report splits into per-skill rows once the install lands. A skill """
    """of the "cli" kind (e.g. peek) ships its own package.json `bin`; the skills CLI installs its files but """
    """never chmods or links that binary onto PATH, so this cook does — chmod +x plus a symlink in pnpm's """
    """global bin directory, on every sync (even a converged one), best-effort and idempotent. Runs as the """
    """invoking user; depends on [pnpm] (Node and pnpm)."""
)

import json
import os
import subprocess
import tomllib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import TYPE_CHECKING, TypedDict, override

import yaml
from loguru import logger
from pydantic import BaseModel, Field

from totchef import shell
from totchef.cook_base import EntrySpec, SyncOutcome, VersionedCook, VersionReport
from totchef.cooks.pnpm_cook import global_bin_dir
from totchef.harness import fetch_latest_concurrent, fetch_url, find_binary

if TYPE_CHECKING:
    from totchef.recipe_types import RecipeConfig

AGENTS = ("claude-code", "universal")
GITHUB_TREES_URL = "https://api.github.com/repos/{repo}/git/trees/{ref}?recursive=1"


class LockfileSkillInfo(BaseModel):
    (
        """One skill's entry in the `skills` CLI's own `~/.agents/.skill-lock.json`; field names translate its """
        """camelCase JSON to attributes so real dot-access replaces string-keyed lookups."""
    )

    source: str
    ref: str | None = None
    skill_path: str | None = Field(default=None, alias="skillPath")
    skill_folder_hash: str | None = Field(default=None, alias="skillFolderHash")
    updated_at: str | None = Field(default=None, alias="updatedAt")


class GithubTreeEntry(TypedDict):
    """One entry of a GitHub `git/trees` API response's `tree` array."""

    type: str
    path: str
    sha: str


class GithubTree(TypedDict):
    """A GitHub `git/trees?recursive=1` API response, as far as `find_folder_sha` reads it."""

    sha: str
    tree: list[GithubTreeEntry]


class SkillsConfig(EntrySpec):
    repos: list[str] = Field(default_factory=list)


def lockfile_path() -> Path:
    (
        """The `skills` CLI's own global lockfile; resolved at call time so it follows become_user's $HOME """
        """drop in a forked child."""
    )
    return Path.home() / ".agents" / ".skill-lock.json"


def canonical_skills_dir() -> Path:
    (
        """The CLI's canonical store, where a symlink-mode add puts each skill's files — the source of truth """
        """for version reads and CLI-binary linking; resolved at call time, same reasoning as lockfile_path."""
    )
    return Path.home() / ".agents" / "skills"


def agent_skills_dir() -> Path:
    (
        """Claude Code's own skills dir, resolved the way the CLI does (${CLAUDE_CONFIG_DIR:-~/.claude}/skills); """
        """a symlink-mode add fills it with symlinks into the canonical store."""
    )
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    return (Path(config_dir) if config_dir else Path.home() / ".claude") / "skills"


def is_agent_linked(name: str) -> bool:
    (
        """Whether a skill's agent entry is the symlink into the canonical store that a symlink-mode add """
        """creates — anything else (a real-dir copy from an old copy-mode install, a dangling or foreign """
        """link) is drift, repaired by re-adding the repo."""
    )
    agent_entry = agent_skills_dir() / name
    return (
        agent_entry.is_symlink()
        and agent_entry.exists()
        and agent_entry.resolve() == (canonical_skills_dir() / name).resolve()
    )


def lockfile_skills() -> dict[str, LockfileSkillInfo]:
    try:
        payload = json.loads(lockfile_path().read_text(encoding="utf-8"))
    except OSError, json.JSONDecodeError:
        return {}
    return {name: LockfileSkillInfo.model_validate(info) for name, info in payload.get("skills", {}).items()}


def read_skill_md_version(skill_dir: Path) -> str | None:
    (
        """The version declared in SKILL.md's YAML frontmatter, wherever the wild puts it: nested under """
        """`metadata:` (zyp-skills, vercel-labs — including flow-style `metadata: {"version": ...}`) or at """
        """the top level (last30days). A real YAML parse, because a line match false-positives on `version:` """
        """continuation lines inside plain multi-line descriptions."""
    )
    skill_md = skill_dir / "SKILL.md"
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError:
        return None
    if not text.startswith("---"):
        return None
    try:
        frontmatter = yaml.safe_load(text[3:].split("\n---", 1)[0])
    except yaml.YAMLError:
        return None
    if not isinstance(frontmatter, dict):
        return None
    metadata = frontmatter.get("metadata")
    version = frontmatter.get("version") or (metadata.get("version") if isinstance(metadata, dict) else None)
    return str(version) if version is not None else None


def read_package_json_version(skill_dir: Path) -> str | None:
    try:
        return json.loads((skill_dir / "package.json").read_text(encoding="utf-8")).get("version")
    except OSError, json.JSONDecodeError:
        return None


def read_pyproject_version(skill_dir: Path) -> str | None:
    try:
        return (
            tomllib.loads((skill_dir / "pyproject.toml").read_text(encoding="utf-8")).get("project", {}).get("version")
        )
    except OSError, tomllib.TOMLDecodeError:
        return None


def read_skill_version(name: str) -> str | None:
    (
        """A skill's declared version, from the first manifest that states one: SKILL.md frontmatter, then """
        """package.json, then pyproject.toml."""
    )
    skill_dir = canonical_skills_dir() / name
    return read_skill_md_version(skill_dir) or read_package_json_version(skill_dir) or read_pyproject_version(skill_dir)


def skill_state(name: str, info: LockfileSkillInfo) -> str:
    (
        """One skill's report value: its declared version when it states one, plus a short content id from """
        """the lockfile's folder hash. The hash — not `updatedAt`, which the CLI rewrites on every `add` — """
        """is what actually moves when the skill's content changed."""
    )
    folder_hash = info.skill_folder_hash
    content_id = f"#{folder_hash[:8]}" if folder_hash else (info.updated_at or "?")
    version = read_skill_version(name)
    return f"{version} {content_id}" if version else content_id


def read_skill_states() -> dict[str, str]:
    (
        """Every installed skill keyed `<repo>/<skill>`, straight from the lockfile the `skills` CLI already """
        """maintains."""
    )
    return {f"{info.source}/{name}": skill_state(name, info) for name, info in lockfile_skills().items()}


def skills_for_source(skills: dict[str, LockfileSkillInfo], source: str) -> dict[str, str]:
    return {name: skill_state(name, info) for name, info in skills.items() if info.source == source}


def repo_ref(skills: dict[str, LockfileSkillInfo], repo: str) -> str:
    (
        """The git ref a repo's skills were installed from (the lockfile records one when the source pinned """
        """it), HEAD — the default branch — otherwise."""
    )
    return next((info.ref for info in skills.values() if info.source == repo and info.ref), "HEAD")


def find_folder_sha(tree: GithubTree, skill_path: str) -> str | None:
    (
        """The tree SHA of one skill's folder inside a fetched repo tree — mirrors the skills CLI's """
        """getSkillFolderHashFromTree, including the root-level-skill case where the repo's own SHA is the """
        """folder hash."""
    )
    folder = skill_path.replace("\\", "/")
    if folder.lower().endswith("skill.md"):
        folder = folder[: -len("skill.md")]
    folder = folder.rstrip("/")
    if not folder:
        return tree.get("sha")
    return next(
        (
            entry.get("sha")
            for entry in tree.get("tree", [])
            if entry.get("type") == "tree" and entry.get("path") == folder
        ),
        None,
    )


def fetch_repo_trees(repos: list[str], skills: dict[str, LockfileSkillInfo]) -> dict[str, GithubTree | None]:
    (
        """One unauthenticated GitHub trees call per repo, concurrently — the same endpoint the skills CLI's """
        """own `update` uses. Deliberately no token fallback: a rate-limited or unreachable check degrades to """
        """'latest unknown' (refresh-every-run), it never spawns a credential prompt."""
    )

    def fetch_one(repo: str) -> str:
        return fetch_url(GITHUB_TREES_URL.format(repo=repo, ref=repo_ref(skills, repo))).decode()

    trees: dict[str, GithubTree | None] = {}
    for repo, payload in fetch_latest_concurrent(repos, fetch_one).items():
        try:
            trees[repo] = json.loads(payload) if payload else None
        except json.JSONDecodeError:
            trees[repo] = None
    return trees


def upstream_skill_state(name: str, info: LockfileSkillInfo, tree: GithubTree) -> str | None:
    (
        """What one skill's report value would read after a sync, judged from upstream: the installed state """
        """when the upstream folder SHA matches the lockfile (nothing to do), the new short content id when """
        """it moved, unknown when the lock entry or tree can't say."""
    )
    locked_hash, skill_path = info.skill_folder_hash, info.skill_path
    if not locked_hash or not skill_path:
        return None
    upstream_sha = find_folder_sha(tree, skill_path)
    if not upstream_sha:
        return None
    return skill_state(name, info) if upstream_sha == locked_hash else f"#{upstream_sha[:8]}"


def describe_skill_changes(before: dict[str, str], after: dict[str, str]) -> str:
    (
        """A per-skill new/updated/unchanged breakdown for one repo's sync, read from the lockfile snapshot """
        """taken before and after `skills add` ran."""
    )
    new = sorted(set(after) - set(before))
    updated = sorted(name for name in after.keys() & before.keys() if after[name] != before[name])
    unchanged = sorted(name for name in after.keys() & before.keys() if after[name] == before[name])
    parts = [
        f"{label}: {', '.join(names)}"
        for label, names in (("new", new), ("updated", updated), ("unchanged", unchanged))
        if names
    ]
    return "; ".join(parts) if parts else "no skills found"


def bin_entries(package_json: Path) -> dict[str, str]:
    (
        """The script path(s) a skill's package.json declares as `bin` — a dict of {name: path} for one-or-many """
        """named binaries, or a bare string for a single binary named after the package itself."""
    )
    try:
        manifest = json.loads(package_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("could not read {package_json}: {exc}", package_json=package_json, exc=exc)
        return {}
    bin_field = manifest.get("bin")
    if isinstance(bin_field, dict):
        return {
            name: path
            for name, path in bin_field.items()
            if isinstance(name, str) and name and "/" not in name and isinstance(path, str)
        }
    if isinstance(bin_field, str):
        package_name = manifest.get("name")
        bin_name = package_name.rsplit("/", 1)[-1] if isinstance(package_name, str) else package_json.parent.name
        return {bin_name: bin_field} if bin_name else {}
    return {}


def link_cli_binaries(name: str) -> None:
    (
        """A skill of the "cli" kind ships its own package.json `bin`; the skills CLI installs the files but """
        """never chmods or links the binary onto PATH. Chmod the script executable (git doesn't preserve """
        """the bit) and symlink it into pnpm's global bin directory. Best-effort and idempotent — runs on """
        """every sync, so a """
        """converged re-run restores the link if it was removed."""
    )
    skill_dir = canonical_skills_dir() / name
    package_json = skill_dir / "package.json"
    if not package_json.exists():
        return
    entries = bin_entries(package_json)
    if not entries:
        return
    bin_dir = global_bin_dir()
    bin_dir.mkdir(parents=True, exist_ok=True)
    skill_root = skill_dir.resolve()
    for bin_name, bin_path in entries.items():
        script = (skill_dir / bin_path).resolve()
        if not script.is_relative_to(skill_root) or not script.is_file():
            continue
        script.chmod(script.stat().st_mode | 0o111)
        link = bin_dir / bin_name
        if link.is_symlink() and link.resolve() == script.resolve():
            continue
        if not link.is_symlink() and link.exists():
            logger.warning(
                "{name}: could not link {bin_name} CLI binary: {link} exists and is not a symlink",
                name=name,
                bin_name=bin_name,
                link=link,
            )
            continue
        try:
            if link.is_symlink():
                link.unlink()
            link.symlink_to(script)
            logger.info("Linked {bin_name} CLI binary", bin_name=bin_name)
        except OSError as exc:
            logger.warning("{name}: could not link {bin_name} CLI binary: {exc}", name=name, bin_name=bin_name, exc=exc)


class SkillsCook(VersionedCook):
    entry_model = SkillsConfig

    def __init__(self, section: RecipeConfig) -> None:
        super().__init__(section)
        config = SkillsConfig.model_validate(section)
        self.repos = config.repos
        self.hooks = (config.pre_hook, config.post_hook)

    @override
    def list_requested(self) -> list[str]:
        (
            """Per-skill keys for every repo the lockfile already knows, the bare repo as a placeholder """
            """otherwise — its skills are unknowable before the first `skills add`."""
        )
        skills = lockfile_skills()
        requested: list[str] = []
        for repo in self.repos:
            skill_keys = sorted(f"{repo}/{name}" for name, info in skills.items() if info.source == repo)
            requested += skill_keys or [repo]
        return requested

    @override
    def list_installed(self) -> dict[str, str]:
        return read_skill_states()

    @override
    def read_version_report(self, requested: list[str], latest: dict[str, str | None]) -> VersionReport:
        (
            """Row keys per declared repo: every skill installed after the sync — including one a re-add newly """
            """landed, which no requested key could name up front — plus any requested key nothing landed for """
            """(a fresh-repo placeholder whose add failed, a skill that vanished), so failures keep their """
            """rows."""
        )
        installed = self.list_installed()
        reportable: list[str] = []
        for repo in self.repos:
            landed = sorted(key for key in installed if key.startswith(f"{repo}/"))
            lost = [key for key in requested if key.startswith(f"{repo}/") and key not in installed]
            reportable += (landed + lost) or [repo]
        return VersionReport(reportable, installed, latest)

    @override
    def find_latest(self, names: list[str]) -> dict[str, str | None]:
        (
            """Upstream state per requested key, from one trees call per already-installed repo. A fresh-repo """
            """placeholder stays unknown (its skills are unknowable before the first add), as does every key """
            """of an unreachable repo and every drifted skill (its agent entry isn't the store symlink) — """
            """unknown falls back to refresh-every-run."""
        )
        skills = lockfile_skills()
        installed_repos = [repo for repo in self.repos if any(info.source == repo for info in skills.values())]
        trees = fetch_repo_trees(installed_repos, skills)
        latest: dict[str, str | None] = {}
        for key in names:
            repo = self._repo_of(key)
            tree = trees.get(repo)
            if key == repo or tree is None:
                latest[key] = None
                continue
            name = key.removeprefix(f"{repo}/")
            latest[key] = upstream_skill_state(name, skills[name], tree) if is_agent_linked(name) else None
        return latest

    @override
    def sync(self, to_install: list[str], to_upgrade: list[str]) -> SyncOutcome:
        node = find_binary("node")
        pnpx = find_binary("pnpx")
        pnpm = find_binary("pnpm")
        if not node or not pnpx or not pnpm:
            return SyncOutcome("hard_fail", "node/pnpm/pnpx not found — the [pnpm] section must run before [skills].")

        repos = list(dict.fromkeys(self._repo_of(target) for target in to_install + to_upgrade))
        failures: list[str] = []
        changes: dict[str, str] = {}
        if repos:
            logger.info(
                "Installing/refreshing skills from {count} repo(s): {repos}", count=len(repos), repos=", ".join(repos)
            )
            tag_width = max(len(repo) for repo in repos)
            with ThreadPoolExecutor() as pool:
                pending = {pool.submit(self._add_one, pnpx, repo, tag_width): repo for repo in repos}
                for future in as_completed(pending):
                    repo = pending[future]
                    try:
                        changes[repo] = future.result()
                    except (subprocess.CalledProcessError, OSError) as exc:
                        failures.append(repo)
                        logger.exception("{repo} failed: {exc}", repo=repo, exc=exc)

        for name, info in lockfile_skills().items():
            if info.source in self.repos:
                link_cli_binaries(name)

        if failures:
            return SyncOutcome("hard_fail", f"{len(failures)} skill repo(s) failed: " + ", ".join(failures))
        return SyncOutcome("ok", "; ".join(f"{repo} ({change})" for repo, change in changes.items()))

    def _repo_of(self, target: str) -> str:
        (
            """The declared repo a diff key belongs to — itself for a fresh-repo placeholder, its `<repo>/` """
            """prefix for a per-skill key."""
        )
        return next(repo for repo in self.repos if target == repo or target.startswith(f"{repo}/"))

    @staticmethod
    def _add_one(pnpx: Path, repo: str, tag_width: int) -> str:
        before = skills_for_source(lockfile_skills(), repo)
        shell.stream(
            [str(pnpx), "skills", "add", repo, "-g", "--agent", *AGENTS, "--skill", "*", "-y"],
            f"[{repo:>{tag_width}}]",
            note="Installing skills",
        )
        return describe_skill_changes(before, skills_for_source(lockfile_skills(), repo))
