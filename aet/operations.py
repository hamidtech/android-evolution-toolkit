"""CLI wiring for registered-project use cases and local artifact workflows."""

from argparse import ArgumentParser
from pathlib import Path
import os

from aet import audit, dashboard, devices, github, jobs, providers, trace, twin, verification
from aet.adapters import instrumentation
from aet.inventory import inventory
from aet.schema import validate_data
from aet.storage import AetError, Registry, encoded, read_json


def save_new(path: Path, payload: bytes) -> dict:
    with path.open("xb") as output:
        output.write(payload)
    return {"file": str(path)}


def registry_root() -> Path:
    return Path(os.environ.get("AET_HOME", str(Path.home() / ".aet")))


def add_commands(commands) -> None:
    def parser(name, help, **defaults):
        result = commands.add_parser(name, help=help)
        result.set_defaults(**defaults)
        return result

    register = parser("register", "register a local Android checkout", operation="register")
    register.add_argument("project_id")
    register.add_argument("source", type=Path)
    register.add_argument("--workspace", type=Path)
    register.add_argument("--repository")
    parser("projects", "list registered projects", operation="projects")

    for name, help_text in (("inventory", "inspect sources without Gradle"),
                            ("audit", "record a local evidence and report bundle"),
                            ("history", "list historical workspace runs"),
                            ("device-list", "list workspace device profiles"),
                            ("device-coverage", "inspect configured device and profile coverage")):
        target = parser(name, help_text, operation=name)
        target.add_argument("project_id")
        if name == "audit":
            target.add_argument("--policy", type=Path)
            target.add_argument("--measurements", type=Path)
    verify = parser("verify-run", "verify report and evidence digests and show release readiness", operation="verify-run")
    verify.add_argument("project_id")
    verify.add_argument("run_id")

    importing = parser("device-import", "import validated device JSON", operation="device-import")
    importing.add_argument("project_id")
    importing.add_argument("file", type=Path)
    exporting = parser("device-export", "export the validated registry to a new file", operation="device-export")
    exporting.add_argument("project_id")
    exporting.add_argument("file", type=Path)
    browser = parser("serve", "serve the project dashboard on localhost", operation="serve")
    browser.add_argument("--port", type=int, default=8765)

    parser("adb-devices", "list locally authorized Android devices", operation="adb-devices")
    adb = parser("adb-profile", "measure a selected ADB profile", operation="adb-profile")
    adb.add_argument("serial")
    adb.add_argument("profile_id")
    adb.add_argument("--form", required=True, choices=["phone", "tablet", "foldable"])
    adb.add_argument("--orientation", required=True, choices=["portrait", "landscape"])
    adb.add_argument("--posture", required=True, choices=["flat", "folded", "unfolded"])

    native = parser("native-test", "run a selected installed Android instrumentation test", operation="native-test")
    native.add_argument("serial")
    native.add_argument("runner")
    native.add_argument("selector")
    native.add_argument("scenario_id")
    native.add_argument("fixture_digest")
    native.add_argument("--timeout", type=int, default=60)
    native.add_argument("--apply", action="store_true")

    review = parser("provider-review", "preview or send a curated prompt to a configured provider",
                    operation="provider-review")
    review.add_argument("config", type=Path)
    review.add_argument("prompt", type=Path)
    review.add_argument("--send", action="store_true")
    scenario = parser("fixture", "generate deterministic scenario data", operation="fixture")
    scenario.add_argument("scenario", type=Path)
    scenario.add_argument("--seed", type=int, default=0)
    web = parser("twin", "render an approved specification into a local HTML prototype", operation="twin")
    web.add_argument("spec", type=Path)
    web.add_argument("output", type=Path)
    parser("twin-handoff", "export reviewed native implementation specifications",
           operation="twin-handoff").add_argument("spec", type=Path)
    test = parser("twin-test", "evaluate scenario assertions against Web Twin behavior", operation="twin-test")
    test.add_argument("spec", type=Path)
    test.add_argument("scenario", type=Path)
    test.add_argument("--seed", type=int, default=0)
    visual = parser("visual", "compare two matching PNG captures", operation="visual")
    visual.add_argument("baseline", type=Path)
    visual.add_argument("current", type=Path)
    visual.add_argument("--tolerance", type=float, default=0)
    visual.add_argument("--threshold", type=int, default=0)
    visual.add_argument("--diff", type=Path)
    parity = parser("parity", "compare results from two targets", operation="parity")
    parity.add_argument("first", type=Path)
    parity.add_argument("second", type=Path)

    graph = parser("impact", "compute traceability impact before a change", operation="impact")
    graph.add_argument("graph", type=Path)
    graph.add_argument("ids", nargs="+")
    benchmarks = parser("benchmark-import", "record sourced benchmark observations", operation="benchmark-import")
    benchmarks.add_argument("project_id")
    benchmarks.add_argument("file", type=Path)
    benchmarks.add_argument("record")
    pipeline = parser("pipeline", "run a bounded local audit pipeline across registered projects", operation="pipeline")
    pipeline.add_argument("projects", nargs="+")
    pipeline.add_argument("--policy", type=Path)
    parser("plan-run", "run allowlisted local roles with dependencies and a start window",
           operation="plan-run").add_argument("file", type=Path)

    issue = parser("issue-create", "create or reconcile an Issue in the registered GitHub repository",
                   operation="issue-create")
    issue.add_argument("project_id")
    issue.add_argument("key")
    issue.add_argument("title")
    issue.add_argument("body", type=Path)
    issue.add_argument("--apply", action="store_true")
    tree = parser("worktree", "create an Issue-linked isolated worktree", operation="worktree")
    tree.add_argument("project_id")
    tree.add_argument("issue", type=int)
    tree.add_argument("base")
    tree.add_argument("destination", type=Path)
    tree.add_argument("--apply", action="store_true")
    commit = parser("commit", "commit selected files in an Issue worktree", operation="commit")
    commit.add_argument("project_id")
    commit.add_argument("issue", type=int)
    commit.add_argument("worktree", type=Path)
    commit.add_argument("message")
    commit.add_argument("paths", nargs="+")
    commit.add_argument("--apply", action="store_true")
    pull = parser("draft-pr", "create an Issue-linked draft PR", operation="draft-pr")
    pull.add_argument("project_id")
    pull.add_argument("issue", type=int)
    pull.add_argument("worktree", type=Path)
    pull.add_argument("base")
    pull.add_argument("title")
    pull.add_argument("--apply", action="store_true")
    pull.add_argument("--push", action="store_true")


def local(arguments):
    name = arguments.operation
    if name == "adb-devices":
        return devices.adb_devices()
    if name == "adb-profile":
        return devices.adb_profile(arguments.serial, arguments.profile_id, arguments.form,
                                   arguments.orientation, arguments.posture)
    if name == "native-test":
        if not arguments.apply:
            return {"state": "planned", "runner": arguments.runner, "selector": arguments.selector,
                    "scenario_id": arguments.scenario_id}
        return instrumentation.run(arguments.serial, arguments.runner, arguments.selector, arguments.scenario_id,
                                   arguments.fixture_digest, arguments.timeout)
    if name == "provider-review":
        with arguments.prompt.open("rb") as source:
            prompt = source.read(16_385)
        return providers.request_review(read_json(arguments.config), prompt, send=arguments.send)
    if name == "fixture":
        return verification.fixture(read_json(arguments.scenario), arguments.seed)
    if name == "twin":
        return save_new(arguments.output, twin.render(read_json(arguments.spec)).encode())
    if name == "twin-handoff":
        return twin.handoff(read_json(arguments.spec))
    if name == "twin-test":
        scenario = read_json(arguments.scenario)
        fixture = verification.fixture(scenario, arguments.seed)
        return twin.execute(read_json(arguments.spec), scenario, fixture["digest"])
    if name == "visual":
        return verification.image_measurement(arguments.baseline, arguments.current, arguments.tolerance,
                                              arguments.threshold, arguments.diff)
    if name == "parity":
        return verification.comparable_results(read_json(arguments.first), read_json(arguments.second))
    if name == "impact":
        return trace.impact(read_json(arguments.graph), arguments.ids)
    return None


def registered(arguments):
    registry = Registry(arguments.home or registry_root())
    name = arguments.operation
    if name == "projects":
        return {"projects": sorted(registry.entries())}
    if name == "serve":
        return dashboard.serve(registry, arguments.port)
    if name == "register":
        workspace = arguments.workspace or registry.root / "workspaces" / arguments.project_id
        project = registry.register(arguments.project_id, arguments.source, workspace, arguments.repository)
        validate_data("project", project.config)
        return {"project_id": project.id, "workspace": str(project.workspace)}
    if name == "plan-run":
        return jobs.execute(registry, read_json(arguments.file))
    if name == "pipeline":
        if len(arguments.projects) > 10 or len(set(arguments.projects)) != len(arguments.projects):
            raise AetError("A pipeline expects up to ten distinct project IDs.")
        policy = read_json(arguments.policy) if arguments.policy else None
        results = []
        for identifier in arguments.projects:
            try:
                result = audit.run_audit(registry.open(identifier), policy)
                results.append({"project_id": identifier, "state": result["state"], "run_id": result["id"]})
            except (AetError, OSError, ValueError):
                results.append({"project_id": identifier, "state": "failed"})
        return {"runs": results, "state": "partial" if any(row["state"] != "succeeded" for row in results)
                else "succeeded"}
    project = registry.open(arguments.project_id)
    if name == "inventory":
        return inventory(project.source)
    if name == "audit":
        return audit.run_audit(project, read_json(arguments.policy) if arguments.policy else None,
                               arguments.measurements)
    if name == "verify-run":
        return audit.verify_run(project, arguments.run_id)
    if name == "history":
        return {"runs": audit.history(project)}
    if name == "device-import":
        return devices.import_devices(project, arguments.file)
    if name in {"device-list", "device-export", "device-coverage"}:
        data = devices.device_registry(project)
        devices.validate_registry(data)
        if name == "device-list":
            return data
        if name == "device-export":
            return save_new(arguments.file, encoded(data))
        return devices.coverage(data)
    if name == "benchmark-import":
        if not arguments.record.isascii() or not arguments.record.replace("-", "").isalnum():
            raise AetError("Use an ASCII benchmark record name.")
        path = project.path(f"benchmarks/{arguments.record}.json")
        return verification.import_benchmarks(path, read_json(arguments.file))
    if not arguments.apply:
        return {"state": "planned", "operation": name, "project": project.id,
                "repository": github.repo_name(project), "issue": getattr(arguments, "issue", None),
                "push": getattr(arguments, "push", False)}
    if name == "issue-create":
        with arguments.body.open("rb") as body_file:
            body = body_file.read(65_537)
        if len(body) > 65_536:
            raise AetError("Issue body exceeds the upload limit.")
        return github.create_issue(project, arguments.key, arguments.title, body.decode())
    if name == "worktree":
        return github.worktree(project, arguments.issue, arguments.base, arguments.destination)
    if name == "commit":
        return github.commit(project, arguments.issue, arguments.worktree, arguments.paths, arguments.message)
    if name == "draft-pr":
        return github.draft_pr(project, arguments.issue, arguments.worktree, arguments.base, arguments.title,
                               push=arguments.push)
    raise AetError("Operation unavailable.")
