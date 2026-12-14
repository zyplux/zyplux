from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tarfile
import tokenize
import tomllib
import zipfile
from email.parser import BytesParser
from functools import cache
from io import StringIO
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING
from urllib.parse import quote

import tomlkit
import tree_sitter_typescript
import typer
from docker.utils import exclude_paths
from tomlkit.items import Table
from tree_sitter import Language, Parser, Query, QueryCursor

from airlock import proc
from airlock.contracts import VERSION_OBJECT, ActionSpec, PackageSpec
from airlock.dependencies import load_dependencies, validate_dependency_cycles, validate_prepared_dependencies
from airlock.npm_archives import pack_npm
from airlock.targets import load_targets, parse_stable_version, resolve_container_paths

if TYPE_CHECKING:
    from airlock.contracts import ReleaseKind, ReleaseTarget

type ArchiveEntry = tuple[str, bool, bytes]

SCRIPT_METADATA = re.compile(r"^# /// script\r?\n(?:#(?: [^\r\n]*)?\r?\n)*# ///\r?$", re.MULTILINE)
JS_LINE_BREAKS = (b"\r\n", b"\n", b"\r", "\u2028".encode(), "\u2029".encode())
JS_DELIMITERS = b"()[]{};,:"


def read_archive(archive: Path) -> list[ArchiveEntry]:
    if archive.suffix == ".whl":
        with zipfile.ZipFile(archive) as wheel:
            return [
                (
                    member.filename,
                    bool(member.external_attr >> 16 & stat.S_IXUSR),
                    wheel.read(member),
                )
                for member in wheel.infolist()
                if not member.is_dir()
            ]
    entries = []
    with tarfile.open(archive) as package:
        for member in package:
            if member.isdir():
                continue
            stream = package.extractfile(member)
            if stream is None or not member.isfile():
                msg = f"{archive.name}: unsupported package entry {member.name}"
                raise ValueError(msg)
            path = "/".join(PurePosixPath(member.name).parts[1:])
            entries.append((path, bool(member.mode & stat.S_IXUSR), stream.read()))
    return entries


def is_included(path: str, includes: list[str]) -> bool:
    relative = PurePosixPath(path)
    return any(relative.full_match(glob) for glob in includes if not glob.startswith("!")) and not any(
        relative.full_match(glob[1:]) for glob in includes if glob.startswith("!")
    )


def has_excluded_readme(target: ReleaseTarget) -> bool:
    if target.spec.kind != "pypi":
        return False
    project = tomllib.loads((target.directory / "pyproject.toml").read_text(encoding="utf-8")).get("project", {})
    readme = project.get("readme")
    filename = readme.get("file") if isinstance(readme, dict) else readme
    return isinstance(filename, str) and not is_included(filename, target.spec.includes)


def strip_python_comments(contents: bytes) -> bytes:
    if b"#" not in contents:
        return contents
    try:
        source = contents.decode()
        tokens = tokenize.generate_tokens(StringIO(source).readline)
        comments = [token for token in tokens if token.type == tokenize.COMMENT]
    except UnicodeDecodeError, tokenize.TokenError, IndentationError:
        return contents
    metadata_rows: set[int] = set()
    for block in SCRIPT_METADATA.finditer(source):
        first = source.count("\n", 0, block.start()) + 1
        metadata_rows.update(range(first, first + block[0].count("\n") + 1))
    lines = StringIO(source).readlines()
    for token in comments:
        row, column = token.start
        if row in metadata_rows:
            continue
        if row in {1, 2} and (token.string.startswith("#!") or re.search(r"coding[:=]", token.string)):
            continue
        if token.string[1:].lstrip().startswith("type:"):
            continue
        prefix = lines[row - 1][:column].rstrip(" \t")
        lines[row - 1] = prefix + token.line[token.end[1] :] if prefix else ""
    return "".join(lines).encode()


@cache
def get_js_parser() -> tuple[Parser, Query]:
    language = Language(tree_sitter_typescript.language_typescript())
    return Parser(language), Query(language, "(comment) @comment")


def is_js_directive(comment: bytes) -> bool:
    body = comment[2:].lstrip()
    return (
        comment.startswith(b"///")
        or body.startswith((b"!", b"@", b"#__"))
        or (comment.startswith(b"/**") and b"@" in body)
        or re.search(rb"^#\s*source|\bwebpack\w+\s*:", body) is not None
    )


def get_js_separator(code: bytearray, comment: bytes, next_byte: int) -> bytes:
    if not code or code.endswith(JS_LINE_BREAKS):
        return b""
    # A line break inside a block comment can trigger automatic semicolon insertion.
    if any(line in comment for line in JS_LINE_BREAKS):
        return b"\n"
    if code[-1] in b" \t" + JS_DELIMITERS or next_byte in JS_DELIMITERS:
        return b""
    return b" "


def strip_javascript_comments(contents: bytes) -> bytes:
    if b"//" not in contents and b"/*" not in contents:
        return contents
    parser, query = get_js_parser()
    root = parser.parse(contents).root_node
    if root.has_error:
        return contents

    code = bytearray()
    offset = 0
    for _, captures in QueryCursor(query).matches(root):
        start, end = captures["comment"][0].byte_range
        comment = contents[start:end]
        if is_js_directive(comment):
            continue
        code.extend(contents[offset:start])
        offset = end
        while offset < len(contents) and contents[offset] in b" \t":
            offset += 1
        newline = next((line for line in JS_LINE_BREAKS if contents.startswith(line, offset)), b"")
        if newline or offset == len(contents):
            while code and code[-1] in b" \t":
                code.pop()
            if not code or code.endswith(JS_LINE_BREAKS):
                offset += len(newline)
        else:
            code.extend(get_js_separator(code, comment, contents[offset]))
    code.extend(contents[offset:])
    return bytes(code)


def normalize_contents(
    path: str,
    contents: bytes,
    *,
    exclude_readme: bool,
    kind: ReleaseKind | None,
    ignore_comments: bool,
) -> bytes:
    if ignore_comments and kind == "npm" and path.endswith((".js", ".mjs", ".cjs")):
        return strip_javascript_comments(contents)
    if ignore_comments and kind == "pypi" and path.endswith((".py", ".pyi")):
        return strip_python_comments(contents)
    if path == "package.json" and kind == "npm":
        manifest = VERSION_OBJECT.validate_json(contents)
        manifest.pop("devDependencies", None)
        return json.dumps(manifest, separators=(",", ":")).encode()
    if path == "pyproject.toml" and kind == "pypi":
        manifest = tomllib.loads(contents.decode())
        manifest.pop("dependency-groups", None)
        return tomlkit.dumps(manifest).encode()
    if exclude_readme and (path.endswith(".dist-info/METADATA") or PurePosixPath(path).name == "PKG-INFO"):
        metadata = BytesParser().parsebytes(contents)
        del metadata["Description"]
        del metadata["Description-Content-Type"]
        metadata.set_payload("")
        return metadata.as_bytes()
    return contents


def calc_content_hash(archives: list[Path], target: ReleaseTarget, *, prefix: str = "sha256:v3") -> str:
    if not archives:
        msg = "package build produced no archives"
        raise ValueError(msg)
    exclude_readme = has_excluded_readme(target)
    entries = [
        (
            archive.suffix,
            path,
            executable,
            hashlib.sha256(
                normalize_contents(
                    path,
                    contents,
                    exclude_readme=exclude_readme,
                    kind=None if prefix == "sha256" else target.spec.kind,
                    ignore_comments=prefix == "sha256:v3",
                )
            ).hexdigest(),
        )
        for archive in archives
        for path, executable, contents in read_archive(archive)
        if is_included(path, target.spec.includes) and not path.endswith(".dist-info/RECORD")
    ]
    if any(path == "airlock_targets.toml" for _, path, _, _ in entries):
        msg = "package archives must exclude airlock_targets.toml to avoid a self-referential fingerprint"
        raise ValueError(msg)
    fingerprint = calc_entries_hash(entries)
    return fingerprint.replace("sha256:", f"{prefix}:", 1)


def calc_entries_hash(entries: list[tuple[str, str, bool, str]]) -> str:
    digest = hashlib.sha256(json.dumps(sorted(entries), separators=(",", ":")).encode()).hexdigest()
    return f"sha256:{digest}"


def build_archives(target: ReleaseTarget, directory: Path) -> list[Path]:
    if target.spec.kind == "npm":
        archive = directory / f"{quote(target.tag, safe='')}.tgz"
        pack_npm(target, archive)
        return [archive]
    proc.run("uv", "build", "--package", target.package_name, "--out-dir", str(directory), cwd=target.directory)
    return sorted(directory.glob("*.whl")) + sorted(directory.glob("*.tar.gz"))


def list_action_files(root: Path, target: ReleaseTarget) -> set[Path]:
    includes = target.spec.includes
    if "includes" not in target.spec.model_fields_set:
        includes = [
            glob if glob.startswith("!") else (target.directory.relative_to(root) / glob).as_posix()
            for glob in includes
        ]
    for glob in includes:
        relative = PurePosixPath(glob.removeprefix("!"))
        if relative.is_absolute() or ".." in relative.parts:
            msg = f"Action includes must stay within the repository: {glob}"
            raise ValueError(msg)
    listing = proc.run("git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", str(root), cwd=root)
    return {root / path for path in listing.split("\0") if path and is_included(path, includes)}


def load_minor_version(root: Path, name: str) -> str:
    target = next((target for target in load_targets(root) if target.spec.name == name), None)
    if target is None:
        msg = f"unknown sync_minor_from target: {name}"
        raise ValueError(msg)
    version = parse_stable_version(target.version)
    return f"{version.major}.{version.minor}"


def calc_source_hash(target: ReleaseTarget) -> str:
    root = proc.find_root(target.directory)
    entries = []
    if target.spec.kind == "ghcr":
        context, dockerfile, ignorefile = resolve_container_paths(target)
        entries.extend([
            ("build_context", context.relative_to(root).as_posix(), False, ""),
            ("dockerfile", dockerfile.relative_to(root).as_posix(), False, ""),
        ])
        patterns = (
            []
            if ignorefile is None
            else [
                line.strip()
                for line in ignorefile.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.startswith("#")
            ]
        )
        included = exclude_paths(
            str(context), patterns, dockerfile=dockerfile.relative_to(context, walk_up=True).as_posix()
        )
        if any(".git" in Path(path).parts for path in included):
            msg = (
                f"{target.package_name}: container build context includes Git metadata; "
                "exclude .git in the container ignore file"
            )
            raise ValueError(msg)
        files = {context / path for path in included}
        files.add(dockerfile)
        if ignorefile is not None:
            files.add(ignorefile)
        files = {
            path
            for path in files
            if is_included(path.relative_to(target.directory, walk_up=True).as_posix(), target.spec.includes)
        }
    else:
        files = list_action_files(root, target)
        if isinstance(target.spec, ActionSpec) and target.spec.sync_minor_from is not None:
            name = target.spec.sync_minor_from
            entries.append(("sync_minor_from", name, False, load_minor_version(root, name)))
    # The manifest stores this fingerprint, so including it would make the hash depend on itself.
    files.discard(root / "airlock_targets.toml")
    for path in files:
        if path.is_symlink():
            kind, contents = "symlinks", os.fsencode(path.readlink())
        elif path.is_file():
            kind, contents = "files", path.read_bytes()
        else:
            continue
        entries.append((
            kind,
            path.relative_to(root).as_posix(),
            bool(path.lstat().st_mode & stat.S_IXUSR),
            hashlib.sha256(contents).hexdigest(),
        ))
    return calc_entries_hash(entries)


def validate_contents(target: ReleaseTarget, archives: list[Path] | None = None) -> list[ReleaseTarget]:
    expected_hash = target.spec.hash
    if expected_hash is None:
        msg = f"{target.package_name}: missing hash; run airlock prepare"
        raise ValueError(msg)
    if isinstance(target.spec, PackageSpec) and archives is None:
        with TemporaryDirectory(prefix="airlock-validate-") as directory:
            return validate_contents(target, build_archives(target, Path(directory)))
    fingerprint = (
        calc_source_hash(target)
        if archives is None
        else calc_content_hash(archives, target, prefix=expected_hash.rpartition(":")[0])
    )
    if fingerprint != expected_hash:
        msg = f"{target.package_name}: release contents differ from hash; run airlock prepare"
        if target.spec.kind == "ghcr":
            root = proc.find_root(target.directory)
            context, dockerfile, ignorefile = resolve_container_paths(target)
            msg = (
                f"{target.package_name}: build-input fingerprint differs from hash; run airlock prepare\n"
                f"build context: {context.relative_to(root)}\n"
                f"Dockerfile: {dockerfile.relative_to(root)}\n"
                f"ignore file: {ignorefile.relative_to(root) if ignorefile is not None else 'none'}"
            )
        raise ValueError(msg)
    if archives is None:
        return []
    dependencies = load_dependencies(target, archives)
    validate_prepared_dependencies(target, dependencies)
    validate_dependency_cycles(target, dependencies)
    return dependencies


def prepare_contents(target: ReleaseTarget) -> tuple[str, list[str] | None]:
    if not isinstance(target.spec, PackageSpec):
        return calc_source_hash(target), None
    with TemporaryDirectory(prefix="airlock-prepare-") as directory:
        archives = build_archives(target, Path(directory))
        return calc_content_hash(archives, target), sorted(
            dependency.spec.name for dependency in load_dependencies(target, archives)
        )


def update_content_hashes(targets: list[ReleaseTarget]) -> None:
    root = proc.find_root()
    hashes = {target.spec.name: prepare_contents(target) for target in targets}
    if not hashes:
        return
    path = root / "airlock_targets.toml"
    manifest = tomlkit.parse(path.read_text(encoding="utf-8"))
    for name, declaration in manifest.items():
        if isinstance(declaration, Table) and name in hashes:
            fingerprint, dependencies = hashes[name]
            declaration["hash"] = fingerprint
            if dependencies:
                declaration["depends_on"] = dependencies
            else:
                declaration.pop("depends_on", None)
            typer.echo(f"{name}: {fingerprint}")
    path.write_text(tomlkit.dumps(manifest), encoding="utf-8")
