"""Native Android inventory and source identity without evaluating build scripts."""

from dataclasses import asdict
import os
from pathlib import Path
import re

from aet.adapters.android import NativeAndroidAdapter
from aet.local_tools import git
from aet.storage import AetError, digest, encoded

_COMPOSE = re.compile(r"(?m)^\s*import\s+androidx\.compose\.|@Composable\b")
_SKIP = {".git", ".gradle", ".idea", "build", "node_modules", ".venv"}
_MAX_FILES = 50_000
_MAX_BYTES = 65_536
_INSPECT_LIMIT = 500
_SUFFIXES = {".kt", ".java", ".kts", ".gradle", ".xml", ".toml"}


def inventory(root: Path) -> dict:
    discovered = asdict(NativeAndroidAdapter().discover(root))
    files, modules, capabilities, warnings = [], set(), set(), set(discovered["warnings"])
    remaining = _MAX_FILES
    for directory, dirs, names in os.walk(root, followlinks=False,
                                          onerror=lambda _: warnings.add("A directory could not be read.")):
        folder = Path(directory)
        parts = folder.relative_to(root).parts
        dirs[:] = sorted(name for name in dirs if name not in _SKIP and
                         (folder / name).resolve() == folder / name)
        remaining -= len(dirs) + len(names)
        if len(parts) >= 16:
            if dirs:
                warnings.add("Directory depth limit reached.")
            dirs.clear()
        if remaining < 0:
            warnings.add("Inventory entry limit reached.")
            break
        for name in sorted(names):
            relative = (*parts, name)
            path = folder / name
            if path.suffix not in _SUFFIXES or path.resolve() != path or not path.is_file():
                continue
            if len(files) >= _INSPECT_LIMIT:
                warnings.add("Inventory sample limit reached.")
                break
            try:
                with path.open("rb") as stream:
                    prefix = stream.read(_MAX_BYTES + 1)
            except OSError:
                warnings.add("A candidate file could not be read.")
                continue
            source_set = "src" in parts
            present = []
            if name == "AndroidManifest.xml" and source_set:
                modules.add("/".join(parts[:parts.index("src")]) or ".")
                present.append("android_manifest")
            if source_set and path.suffix in {".kt", ".java"}:
                present.append("kotlin" if path.suffix == ".kt" else "java")
                if path.suffix == ".kt" and _COMPOSE.search(prefix.decode("utf-8", errors="replace")):
                    present.append("compose")
            if len(parts) >= 2 and parts[-2] == "res" and (
                parts[-1] == "layout" or parts[-1].startswith("layout-")
            ) and path.suffix == ".xml":
                present.append("xml_views")
            capabilities.update(present)
            files.append({"path": "/".join(relative), "observations": present,
                          "sha256": digest(prefix[:_MAX_BYTES]), "truncated": len(prefix) > _MAX_BYTES})
        if len(files) >= _INSPECT_LIMIT:
            break
    return {"schema_version": "1.0", "discovery": discovered, "modules": sorted(modules),
            "capabilities": sorted(capabilities), "files": files, "warnings": sorted(warnings)}


def source_identity(root: Path, snapshot: dict) -> dict:
    try:
        head = git(root, "rev-parse", "--verify", "HEAD", check=False)
        status = git(root, "status", "--porcelain=v1", "--untracked-files=normal", check=False)
    except AetError:
        head = status = None
    commit = head.stdout.strip() if head and not head.returncode else None
    state = "not_git" if not commit else "dirty"
    if commit and status and not status.returncode and not status.stdout:
        state = "clean"
    return {"commit": commit, "tree_state": state, "snapshot_sha256": digest(encoded(snapshot))}
