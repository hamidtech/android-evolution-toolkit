"""Allowlisted job orchestration across local AET roles."""

from collections import deque
from time import monotonic
from uuid import uuid4

from aet import audit, devices
from aet.inventory import inventory
from aet.storage import AetError, Registry, now, write_json

_ROLES = {
    "inspect": lambda project: {
        "capabilities": inventory(project.source)["capabilities"],
    },
    "audit": lambda project: {
        "run_id": audit.run_audit(project)["id"],
    },
    "device-coverage": lambda project: {
        "coverage": devices.coverage(devices.device_registry(project)),
    },
}


def execute(registry: Registry, plan: dict) -> dict:
    if plan.get("schema_version") != "1.0" or not 1 <= len(plan.get("jobs", [])) <= 20:
        raise AetError("Provide a version 1.0 plan with one to twenty jobs.")
    budget = plan.get("start_window_seconds", 120)
    if type(budget) is not int or not 1 <= budget <= 600:
        raise AetError("Job start window must be between one and 600 seconds.")
    jobs = {job["id"]: job for job in plan["jobs"]}
    if len(jobs) != len(plan["jobs"]) or any(
        not key or job["role"] not in _ROLES or any(item not in jobs for item in job.get("depends_on", []))
        for key, job in jobs.items()
    ):
        raise AetError("Plan has duplicate IDs, unknown local roles, or unknown dependencies.")
    for job in jobs.values():
        registry.open(job["project"])
    order = []
    pending = deque(jobs)
    visited = set()
    while pending:
        before = len(visited)
        for _ in range(len(pending)):
            key = pending.popleft()
            if set(jobs[key].get("depends_on", [])) <= visited:
                visited.add(key)
                order.append(key)
            else:
                pending.append(key)
        if len(visited) == before:
            raise AetError("Job dependencies contain a cycle.")
    directory = registry.root / "plans"
    if directory.resolve() != directory:
        raise AetError("Plan history path resolves through an alias.")
    directory.mkdir(exist_ok=True)
    plan_id = uuid4().hex
    output = directory / f"{plan_id}.json"
    record = {"id": plan_id, "started_at": now(), "state": "running", "jobs": {}}
    write_json(output, record)
    started = monotonic()
    for key in order:
        job = jobs[key]
        row = {"role": job["role"], "project": job["project"]}
        if monotonic() - started >= budget:
            row.update(state="canceled", reason="Job start window elapsed.")
        elif any(record["jobs"][prior]["state"] != "succeeded" for prior in job.get("depends_on", [])):
            row.update(state="canceled", reason="A prerequisite did not succeed.")
        else:
            try:
                row.update(state="succeeded", result=_ROLES[job["role"]](registry.open(job["project"])))
            except (AetError, OSError, ValueError):
                row.update(state="failed")
        record["jobs"][key] = row
        write_json(output, record)
    complete = all(row["state"] == "succeeded" for row in record["jobs"].values())
    record.update(state="succeeded" if complete else "partial", finished_at=now(),
                  elapsed_seconds=round(monotonic() - started, 3), external_cost=None)
    write_json(output, record)
    return record
