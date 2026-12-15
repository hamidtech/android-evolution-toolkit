"""Explicit, Issue-first GitHub and isolated worktree operations."""

import json
from pathlib import Path
import re
from urllib.parse import quote

from aet.local_tools import command, git
from aet.storage import AetError, Project, ROOT, contained, overlaps, read_json, write_json

_REPO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")


def repo_name(project: Project) -> str:
    repo = project.config.get("issue_repository", "")
    if not _REPO.fullmatch(repo):
        raise AetError("Register this project with its explicit GitHub repository.")
    return repo


def gh_api(endpoint: str, *arguments: str) -> dict | list:
    response = command(["gh", "api", "--hostname", "github.com", endpoint, *arguments])
    return json.loads(response.stdout)


def issue(project: Project, number: int) -> dict:
    if number < 1:
        raise AetError("Issue number must be positive.")
    found = gh_api(f"repos/{repo_name(project)}/issues/{number}")
    if found.get("state") != "open" or "pull_request" in found:
        raise AetError("An open issue is required before implementation.")
    return found


def create_issue(project: Project, operation: str, title: str, body: str) -> dict:
    if not re.fullmatch(r"[a-zA-Z0-9._-]{1,80}", operation) or not title.strip() or len(title) > 256:
        raise AetError("Supply a valid operation ID and a concise issue title.")
    repo = repo_name(project)
    marker = f"<!-- aet:{project.id}:{operation} -->"
    lock = project.path(f"backlog/{operation}.lock")
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise AetError("This Issue operation is locked. Reconcile the prior request before retrying.") from error
    try:
        path = project.path(f"backlog/{operation}.json")
        remote = command(["gh", "issue", "list", "--repo", repo, "--state", "all", "--limit", "100",
                          "--json", "number,body,url"])
        existing = next((item for item in json.loads(remote.stdout) if marker in item.get("body", "")), None)
        if existing:
            return {"number": existing["number"], "url": existing["url"], "reused": True}
        if path.exists():
            prior = read_json(path)
            if "number" in prior:
                return prior
            raise AetError("Prior Issue creation is uncertain. Verify the GitHub outcome before retrying.")
        write_json(path, {"status": "pending", "marker": marker})
        result = gh_api(f"repos/{repo}/issues", "--method", "POST", "-f", f"title={title}",
                        "-f", f"body={body}\n\n{marker}")
        receipt = {"number": result["number"], "url": result["html_url"], "reused": False}
        write_json(path, receipt)
        return receipt
    finally:
        lock.rmdir()


def worktree(project: Project, number: int, base: str, destination: Path) -> dict:
    issue(project, number)
    if not re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", base):
        raise AetError("Use the reviewed full base commit SHA.")
    destination = destination.resolve()
    if (destination.exists() or overlaps(destination, project.source) or overlaps(destination, ROOT)
            or not destination.is_relative_to(project.workspace)):
        raise AetError("Choose a new path within the selected project workspace.")
    relative = destination.relative_to(project.workspace).as_posix()
    if not relative.startswith("worktrees/"):
        raise AetError("Place isolated destinations beneath worktrees/ in the project workspace.")
    contained(project.workspace, relative)
    destination.parent.mkdir(parents=True, exist_ok=True)
    branch = f"aet/issue-{number}"
    git(project.source, "worktree", "add", "-b", branch, str(destination), base)
    return {"issue": number, "branch": branch, "base": base, "worktree": str(destination)}


def owned_worktree(project: Project, number: int, root: Path) -> str:
    root = root.resolve(strict=True)
    worktree_root = project.path("worktrees")
    if not root.is_relative_to(worktree_root):
        raise AetError("Refuse to modify a checkout outside registered AET worktrees.")
    actual = git(root, "rev-parse", "--show-toplevel").stdout.strip()
    branch = git(root, "symbolic-ref", "--short", "HEAD").stdout.strip()
    if Path(actual).resolve() != root or branch != f"aet/issue-{number}":
        raise AetError("Worktree or Issue branch does not match.")
    common = [git(path, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
              for path in (root, project.source)]
    if Path(common[0]).resolve() != Path(common[1]).resolve():
        raise AetError("Worktree belongs to a different source repository.")
    return branch


def commit(project: Project, number: int, root: Path, paths: list[str], message: str) -> dict:
    branch = owned_worktree(project, number, root)
    issue(project, number)
    root = root.resolve(strict=True)
    if not paths or not message.strip():
        raise AetError("Name the exact files and enter a commit message.")
    for path in paths:
        target = contained(root, path)
        if target.is_dir() or path.split("/")[0].casefold() == ".git":
            raise AetError("Only exact file paths are allowed for commits.")
    identity = []
    for field in ("user.name", "user.email"):
        local_value = git(root, "config", "--local", "--get", field, check=False)
        if local_value.returncode:
            global_value = command(["git", "config", "--global", "--get", field], check=False)
            if not global_value.returncode and global_value.stdout.strip():
                identity.extend(["-c", f"{field}={global_value.stdout.strip()}"])
    git(root, "--literal-pathspecs", "add", "--", *paths)
    git(root, *identity, "--literal-pathspecs", "commit", "--only", "-m", f"{message} (#{number})", "--", *paths)
    return {"branch": branch, "commit": git(root, "rev-parse", "HEAD").stdout.strip()}


def draft_pr(project: Project, number: int, root: Path, base: str, title: str, *, push: bool) -> dict:
    branch = owned_worktree(project, number, root)
    issue(project, number)
    repository = repo_name(project)
    base = git(root, "check-ref-format", "--branch", base).stdout.strip()
    if push:
        # An explicit HTTPS destination prevents choosing an unintended local remote.
        git(root, "-c", "credential.helper=", "-c", "credential.https://github.com.helper=!gh auth git-credential",
            "-c", "http.followRedirects=false", "push", f"https://github.com/{repository}.git",
            f"HEAD:refs/heads/{branch}")
    endpoint = f"repos/{repository}/pulls"
    matches = gh_api(f"{endpoint}?state=open&head={quote(repository.split('/')[0]+':'+branch)}&base={quote(base)}")
    if matches:
        return {"number": matches[0]["number"], "url": matches[0]["html_url"], "draft": matches[0]["draft"]}
    result = gh_api(endpoint, "--method", "POST", "-f", f"head={branch}", "-f", f"base={base}",
                    "-f", f"title={title}", "-f", f"body=Related to #{number}.", "-F", "draft=true")
    return {"number": result["number"], "url": result["html_url"], "draft": result["draft"]}
