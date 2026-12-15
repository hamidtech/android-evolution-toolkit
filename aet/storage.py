"""Project identity, path containment, and atomic workspace storage."""

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
PROJECT_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
WORK_DIRS = (
    "project-profile", "architecture", "specifications", "web-twin",
    "design-system", "scenarios", "device-matrix", "tests", "audits",
    "benchmarks", "evidence", "reports", "backlog", "decisions", "history",
)


class AetError(Exception):
    """An actionable local operation error."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def encoded(data: object) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def read_json(path: Path, limit: int = 8_000_000):
    def reject_constant(value):
        raise ValueError(f"Invalid JSON constant {value}")
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise AetError("JSON input exceeded the size limit.")
    return json.loads(data, parse_constant=reject_constant)


def write_bytes(path: Path, data: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path: Path, data: object) -> None:
    write_bytes(path, encoded(data))


def overlaps(left: Path, right: Path) -> bool:
    return left.is_relative_to(right) or right.is_relative_to(left)


def contained(root: Path, relative: str) -> Path:
    """Resolve a relative artifact path without following alias components."""
    pieces = relative.split("/")
    if any(part in {"", ".", ".."} or "\\" in part or ":" in part for part in pieces):
        raise AetError("Expected a portable relative path.")
    candidate = root
    for part in pieces:
        candidate = candidate / part
        if candidate.is_symlink() or candidate.resolve() != candidate:
            raise AetError("Artifact paths may not traverse filesystem aliases.")
    return candidate


@dataclass(frozen=True)
class Project:
    id: str
    source: Path
    workspace: Path
    config: dict

    def path(self, relative: str) -> Path:
        return contained(self.workspace, relative)


class Registry:
    def __init__(self, root: Path):
        self.root = root.expanduser().resolve()
        if overlaps(self.root, ROOT):
            raise AetError("Choose a registry outside the AET checkout.")
        self.index = contained(self.root, "projects.json")

    def entries(self) -> dict:
        return read_json(self.index) if self.index.exists() else {}

    def open(self, project_id: str) -> Project:
        record = self.entries().get(project_id)
        if record is None:
            raise AetError(f"Unknown project ID: {project_id}")
        workspace = Path(record["workspace"])
        source = Path(record["source"])
        if workspace.resolve() != workspace or source.resolve() != source:
            raise AetError("A registered root changed its filesystem target.")
        if overlaps(workspace, source) or overlaps(workspace, ROOT):
            raise AetError("Registered workspace overlaps a protected checkout.")
        config = read_json(contained(workspace, "project.yaml"))
        if config["id"] != project_id or config["source_root"] != str(source):
            raise AetError("Project manifest differs from its registered identity.")
        return Project(project_id, source, workspace, config)

    def register(self, project_id: str, source: Path, workspace: Path, repository: str | None) -> Project:
        if not PROJECT_ID.fullmatch(project_id):
            raise AetError("Use 1–64 lowercase letters, digits, hyphens or underscores for the project ID.")
        source = source.expanduser().resolve(strict=True)
        workspace = workspace.expanduser().resolve()
        if not source.is_dir() or overlaps(source, ROOT) or overlaps(source, self.root):
            raise AetError("Select a separate project directory.")
        if overlaps(workspace, source) or overlaps(workspace, ROOT) or workspace == self.root or self.root.is_relative_to(workspace):
            raise AetError("Choose an isolated workspace.")
        if repository and not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
            raise AetError("GitHub repository must use OWNER/REPO.")
        self.root.mkdir(parents=True, exist_ok=True)
        lock = contained(self.root, ".registry.lock")
        try:
            lock.mkdir()
        except FileExistsError as error:
            raise AetError("Registration is locked. Inspect the prior registration before clearing a stale lock.") from error
        try:
            entries = self.entries()
            prior = entries.get(project_id)
            if prior == {"source": str(source), "workspace": str(workspace)}:
                project = self.open(project_id)
                if repository and project.config.get("issue_repository") != repository:
                    raise AetError("Project ID uses a different GitHub repository.")
                return project
            if prior:
                raise AetError("Project ID already refers to another checkout or workspace.")
            for previous in entries.values():
                for target in (Path(previous["source"]), Path(previous["workspace"])):
                    if overlaps(source, target) or overlaps(workspace, target):
                        raise AetError("Project paths overlap another registered project.")

            config = {"schema_version": "1.0", "id": project_id, "source_root": str(source),
                      "adapter": "native-android", "workspace_mode": "local", "external_ai_enabled": False}
            if repository:
                config["issue_repository"] = repository

            workspace.mkdir(parents=True, exist_ok=True)
            manifest = contained(workspace, "project.yaml")
            if any(workspace.iterdir()) and (not manifest.is_file() or read_json(manifest) != config):
                raise AetError("Choose an empty workspace, or resume a matching interrupted registration.")
            if not manifest.exists():
                write_json(manifest, config)
            for name in WORK_DIRS:
                contained(workspace, name).mkdir(exist_ok=True)
            entries[project_id] = {"source": str(source), "workspace": str(workspace)}
            write_json(self.index, entries)
        finally:
            lock.rmdir()
        return Project(project_id, source, workspace, config)
