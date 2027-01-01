"""Check imports in Python tests and supporting code against public package interfaces."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from cerberus.bites.story_tests.python_story_discovery import (
    list_testable_python_packages,
    load_package_manifest,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from cerberus.models import CheckResult, Repo
    from cerberus.shared.repository.context import Context

_INIT_PY_SUFFIX = "/__init__.py"
_MIN_PATH_SEGMENTS = 2  # a package-relative match needs at least "<name>/<file>"


def _project_scripts(manifest: dict[str, Any]) -> dict[str, str]:
    project = manifest.get("project")
    scripts = project.get("scripts") if isinstance(project, dict) else None
    if not isinstance(scripts, dict):
        return {}
    return {name: target for name, target in scripts.items() if isinstance(target, str)}


def is_cli_app(manifest: dict[str, Any]) -> bool:
    return bool(_project_scripts(manifest))


def _script_modules(manifest: dict[str, Any]) -> frozenset[str]:
    modules = (target.split(":", 1)[0].strip() for target in _project_scripts(manifest).values())
    return frozenset(module for module in modules if module)


def _build_backend_module_name(manifest: dict[str, Any]) -> str | None:
    tool = manifest.get("tool")
    uv = tool.get("uv") if isinstance(tool, dict) else None
    backend = uv.get("build-backend") if isinstance(uv, dict) else None
    name = backend.get("module-name") if isinstance(backend, dict) else None
    return name if isinstance(name, str) and name else None


def _shallowest_init(package: str, paths: list[str], dir_name: str | None) -> tuple[str, str] | None:
    """Find the shallowest `__init__.py` under `package`, as `(parent dir name, parent dir path)`.

    When `dir_name` is given, only an `__init__.py` whose immediate parent
    directory is named `dir_name` is considered.
    """
    prefix = f"{package}/" if package else ""
    best: tuple[int, str, str] | None = None
    for path in paths:
        if not path.startswith(prefix) or not path.endswith(_INIT_PY_SUFFIX):
            continue
        parts = path[len(prefix) :].split("/")
        if len(parts) < _MIN_PATH_SEGMENTS or (dir_name is not None and parts[-2] != dir_name):
            continue
        depth = len(parts)
        if best is None or depth < best[0]:
            best = (depth, parts[-2], path[: -len(_INIT_PY_SUFFIX)])
    return (best[1], best[2]) if best else None


def _root_module_from_sources(package: str, paths: list[str]) -> str | None:
    found = _shallowest_init(package, paths, dir_name=None)
    return found[0] if found else None


def resolve_root_module(package: str, manifest: dict[str, Any], paths: list[str]) -> str | None:
    return _build_backend_module_name(manifest) or _root_module_from_sources(package, paths)


def _root_module_dir(package: str, paths: list[str], root: str) -> str | None:
    found = _shallowest_init(package, paths, dir_name=root)
    return found[1] if found else None


def _module_source_path(root: str, root_dir: str, paths: list[str], module: str) -> str | None:
    if module == root:
        init_path = f"{root_dir}{_INIT_PY_SUFFIX}"
        return init_path if init_path in paths else None

    anchor = f"{root_dir}/{module[len(root) + 1 :].replace('.', '/')}"
    flat_module = f"{anchor}.py"
    package_init = f"{anchor}{_INIT_PY_SUFFIX}"
    if flat_module in paths:
        return flat_module
    if package_init in paths:
        return package_init
    return None


def _all_literal_elements(node: ast.Assign) -> set[str] | None:
    if not (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "__all__"):
        return None
    if not isinstance(node.value, (ast.List, ast.Tuple)):
        return None
    return {elt.value for elt in node.value.elts if isinstance(elt, ast.Constant) and isinstance(elt.value, str)}


def _is_public(name: str) -> bool:
    return not name.startswith("_")


def _bound_names(node: ast.stmt) -> set[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return {node.name} if _is_public(node.name) else set()
    if isinstance(node, ast.Assign):
        return {target.id for target in node.targets if isinstance(target, ast.Name) and _is_public(target.id)}
    if isinstance(node, ast.AnnAssign):
        return {node.target.id} if isinstance(node.target, ast.Name) and _is_public(node.target.id) else set()
    return set()


@dataclass(frozen=True)
class _ModuleExports:
    names: set[str]
    declared: set[str]


def _module_exports(source: str) -> _ModuleExports:
    names: set[str] = set()
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and (declared := _all_literal_elements(node)) is not None:
            return _ModuleExports(declared, declared)
        names.update(_bound_names(node))
    return _ModuleExports(names, set())


@dataclass
class _PackageInterface:
    modules: dict[str, _ModuleExports]

    def check_import(self, res: CheckResult, path: str, module: str, names: list[ast.alias]) -> None:
        exports = self.modules.get(module)
        if exports is None:
            res.fail(f"{path}: test imports outside the public interface — {module!r}")
            return
        for alias in names:
            if alias.name not in exports.names:
                res.fail(f"{path}: test imports non-public name {alias.name!r} from {module!r}")

    def check_access(self, res: CheckResult, path: str, target: str) -> None:
        parts = target.split(".")
        for index, part in enumerate(parts[1:], 1):
            prefix = ".".join(parts[:index])
            module = f"{prefix}.{part}"
            if module in self.modules or any(key.startswith(f"{module}.") for key in self.modules):
                continue
            if prefix in self.modules and part not in self.modules[prefix].names:
                res.fail(f"{path}: test uses non-public name {part!r} from {prefix!r}")
            break


def _load_interface(repo: Repo, ctx: Context, package: str, manifest: dict[str, Any], root: str) -> _PackageInterface:
    paths = ctx.paths(repo)
    root_dir = _root_module_dir(package, paths, root)
    interface = _PackageInterface({})
    pending = {root, *_script_modules(manifest)}
    while pending:
        module = pending.pop()
        source_path = _module_source_path(root, root_dir, paths, module) if root_dir else None
        source = ctx.file(repo, source_path) if source_path else None
        exports = _module_exports(source or "")
        interface.modules[module] = exports
        if root_dir:
            for name in exports.declared:
                child = f"{module}.{name}"
                if _module_source_path(root, root_dir, paths, child):
                    pending.add(child)
    return interface


def _patch_target(call: ast.Call) -> str | None:
    if not call.args or not isinstance(call.args[0], ast.Constant) or not isinstance(call.args[0].value, str):
        return None
    func = call.func
    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
    return call.args[0].value if name in {"patch", "setattr", "delattr", "import_module", "__import__"} else None


def _check_test(res: CheckResult, path: str, tree: ast.Module, interfaces: dict[str, _PackageInterface]) -> None:
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if node.level:
                spec = f"{'.' * node.level}{module}"
                res.fail(f"{path}: test imports outside the public interface — {spec!r}")
            elif interface := interfaces.get(module.partition(".")[0]):
                interface.check_import(res, path, module, node.names)
                aliases.update({
                    item.asname or item.name: child
                    for item in node.names
                    if (child := f"{module}.{item.name}") in interface.modules
                })
        elif isinstance(node, ast.Import):
            for item in node.names:
                root = item.name.partition(".")[0]
                if interface := interfaces.get(root):
                    interface.check_import(res, path, item.name, [])
                    if item.name in interface.modules:
                        aliases[item.asname or root] = item.name if item.asname else root
    _check_references(res, path, tree, interfaces, aliases)


def _check_references(
    res: CheckResult, path: str, tree: ast.Module, interfaces: dict[str, _PackageInterface], aliases: dict[str, str]
) -> None:
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load):
            owner = ast.unparse(node.value) if isinstance(node.value, (ast.Name, ast.Attribute)) else ""
            name, _, suffix = owner.partition(".")
            if name in aliases:
                base = aliases[name]
                module = f"{base}.{suffix}" if suffix else base
                interface = interfaces[base.partition(".")[0]]
                if module in interface.modules:
                    interface.check_access(res, path, f"{module}.{node.attr}")
        elif (
            isinstance(node, ast.Call)
            and (target := _patch_target(node))
            and (interface := interfaces.get(target.partition(".")[0]))
        ):
            interface.check_access(res, path, target)


@dataclass(frozen=True)
class SeamGroup:
    """One side of the cli-app/library split: how to select its packages and word its verdicts."""

    label: str
    ok_message: str
    includes: Callable[[dict[str, Any]], bool]


def _is_library(manifest: dict[str, Any]) -> bool:
    return not is_cli_app(manifest)


CLI_APPS = SeamGroup(
    "cli apps",
    "tests and helpers use public interfaces of CLI apps",
    is_cli_app,
)
LIBRARIES = SeamGroup(
    "libraries",
    "tests and helpers use public interfaces of libraries",
    _is_library,
)


def run_seam_check(repo: Repo, ctx: Context, res: CheckResult, group: SeamGroup) -> None:
    paths = ctx.paths(repo)
    packages = list_testable_python_packages(repo, ctx, paths)
    if not packages:
        res.skip("no Python packages")
        return

    interfaces: dict[str, _PackageInterface] = {}
    for package in sorted(packages):
        manifest = load_package_manifest(repo, ctx, package)
        if not group.includes(manifest):
            continue
        root = resolve_root_module(package, manifest, paths)
        if not root:
            res.error(f"{package or '.'}: could not determine the package's import root")
            continue
        try:
            interfaces[root] = _load_interface(repo, ctx, package, manifest, root)
        except SyntaxError as exc:
            res.error(f"{root}: could not parse public interface: {exc}")
    if not interfaces:
        if not res.problems:
            res.skip(f"no {group.label}")
        return
    _check_test_files(repo, ctx, res, interfaces)
    if not res.problems:
        res.ok(group.ok_message)


def _check_test_files(repo: Repo, ctx: Context, res: CheckResult, interfaces: dict[str, _PackageInterface]) -> None:
    for path in ctx.paths(repo):
        if not path.endswith((".py", ".pyi")) or not ctx.config.source_oracle.is_test_file(path):
            continue
        try:
            tree = ast.parse(ctx.file(repo, path) or "")
        except SyntaxError:
            res.error(f"{path}: could not parse for import analysis")
            continue
        _check_test(res, path, tree, interfaces)
