"""Run local Android checks and publish immutable evidence bundles."""

from html import escape
import math
from pathlib import Path
import platform
from tempfile import mkdtemp
from uuid import uuid4
from xml.etree import ElementTree

from aet.devices import coverage, device_registry, validate_registry
from aet.inventory import inventory, source_identity
from aet.rendering import page, text
from aet.schema import validate_data
from aet.storage import AetError, Project, contained, digest, encoded, now, read_json, write_bytes, write_json

_CATEGORIES = (
    "functional", "ui_ux", "accessibility", "responsive", "device", "architecture", "code_quality",
    "performance", "security", "privacy", "dependencies", "localization", "test_coverage", "feature_gap",
    "regression", "release_readiness", "competitive", "parity",
)
_ANDROID = "{http://schemas.android.com/apk/res/android}"
_DEFAULT_POLICY = {"minimum_coverage": 0.5, "weights": {category: 1 for category in _CATEGORIES}}


def policy_config(policy: dict) -> tuple[float, dict]:
    threshold = policy["minimum_coverage"]
    if isinstance(threshold, bool) or not isinstance(threshold, (float, int)) or not 0 <= threshold <= 1:
        raise AetError("Minimum audit coverage must be a number between zero and one.")
    weights = policy["weights"]
    if not weights or any(
        category not in _CATEGORIES or isinstance(weight, bool) or not isinstance(weight, (float, int)) or
        not math.isfinite(weight) or not 0 < weight <= 10_000
        for category, weight in weights.items()
    ):
        raise AetError("Audit weights require known categories and positive values up to 10,000.")
    return threshold, weights


def inspect_xml(source: Path, snapshot: dict) -> list[dict]:
    observations = []
    for item in snapshot["files"]:
        if item["truncated"] or not {"android_manifest", "xml_views"}.intersection(item["observations"]):
            continue
        path = contained(source, item["path"])
        with path.open("rb") as stream:
            raw = stream.read(65_537)
        if digest(raw) != item["sha256"] or b"<!DOCTYPE" in raw.upper() or b"\0" in raw:
            continue
        try:
            root = ElementTree.fromstring(raw)
        except ElementTree.ParseError:
            continue
        if "android_manifest" in item["observations"] and root.tag == "manifest":
            app = root.find("application")
            observations.append({"path": item["path"], "kind": "manifest",
                                 "permissions": sorted({node.attrib[_ANDROID + "name"] for node in root
                                                        if node.tag == "uses-permission" and _ANDROID + "name" in node.attrib}),
                                 "cleartext_declared": app is not None and
                                 app.get(_ANDROID + "usesCleartextTraffic") == "true"})
        elif "xml_views" in item["observations"]:
            controls = [node for node in root.iter() if node.tag in {"ImageButton", "android.widget.ImageButton"}]
            observations.append({"path": item["path"], "kind": "layout",
                                 "image_buttons": len(controls),
                                 "without_local_label": sum(not node.get(_ANDROID + "contentDescription")
                                                            for node in controls)})
    return observations


def findings(project: Project, observations: list[dict], evidence: dict) -> list[dict]:
    output = []
    for observation in observations:
        cases = []
        if observation.get("without_local_label"):
            cases.append(("accessibility", "XML image buttons have no local contentDescription.",
                          "Review whether a programmatic label is supplied. If absent, add a localized accessible name.",
                          "Every interactive image button has an appropriate accessible name in its rendered state."))
        if observation.get("cleartext_declared"):
            cases.append(("security", "The source manifest explicitly enables cleartext traffic.",
                          "Review the effective build variant and scope cleartext exceptions where necessary.",
                          "Required release traffic uses HTTPS or a documented, narrowly scoped exception."))
        for category, description, recommendation, acceptance in cases:
            output.append({
                "schema_version": "1.0",
                "id": f"{category}-{digest(observation['path'].encode())[:12]}",
                "category": category, "description": description, "evidence": [evidence],
                "severity": "medium", "confidence": "medium",
                "user_impact": ("Assistive technology users may encounter unlabeled controls."
                                if category == "accessibility" else "Unencrypted traffic may expose user data."),
                "reproduction_steps": [f"Inspect {observation['path']} and confirm the effective runtime behavior."],
                "recommendation": recommendation, "effort": "s", "acceptance_criteria": [acceptance],
                "related_tests": [],
                "issue": {"status": "proposed", **({"repository": project.config["issue_repository"]}
                    if "issue_repository" in project.config else {})}
            })
    return output


def audit_report(run_id: str, policy: dict, report_findings: list, measures: dict) -> dict:
    threshold, weights = policy_config(policy)
    metrics = []
    for category, weight in sorted(weights.items()):
        row = {"id": category, "weight": weight, "status": "not_measured"}
        if category in measures:
            score, evidence_ids = measures[category]
            row.update(status="measured", score=score, evidence_ids=evidence_ids)
        else:
            row["reason"] = "No comparable measurement was collected for this category."
        metrics.append(row)
    measured = [item for item in metrics if item["status"] == "measured"]
    weight = sum(item["weight"] for item in measured)
    fraction = weight / sum(weights.values())
    score = sum(item["weight"] * item["score"] for item in measured) / weight if weight and fraction >= threshold else None
    return {"schema_version": "1.0", "run_id": run_id, "findings": report_findings, "metrics": metrics,
            "coverage": fraction, "minimum_coverage": threshold, "health_score": score}


def readiness(report: dict, attested_categories: set[str]) -> dict:
    blocking = [item["id"] for item in report["findings"] if item["severity"] in {"critical", "high"}]
    measured = {metric["id"] for metric in report["metrics"] if metric["status"] == "measured"}
    required = {"functional", "accessibility", "security", "device", "regression", "performance"}
    missing = sorted(required - (measured & attested_categories))
    status = "failed" if blocking else ("not_measured" if missing or report["health_score"] is None else "passed")
    return {"status": status, "blocking_findings": blocking, "missing_gates": missing}


def markdown(record: dict, report: dict, gates: dict) -> str:
    def md(value):
        return escape(str(value)).replace("|", "&#124;").replace("\n", " ").replace("`", "&#96;")
    label = "Not Measured" if report["health_score"] is None else f"{report['health_score']:.1f}/100"
    lines = ["# AET audit", "", f"Run {record['id']} · {md(record['project_id'])}",
             f"Commit {record['source']['commit'] or 'unavailable'} · {record['source']['tree_state']}",
             f"Config SHA-256 {record['config_sha256']}", "",
             f"Health {label} · measured weight {report['coverage']:.1%} · readiness {gates['status']}", "",
             "| Category | Status | Score |", "| --- | --- | --- |"]
    for metric in report["metrics"]:
        lines.append(f"| {md(metric['id'])} | {metric['status']} | {metric.get('score', '—')} |")
    if report["findings"]:
        lines.extend(["", "## Findings", ""])
        lines.extend(f"- **{md(item['id'])}** {md(item['description'])} "
                     f"{md(item['recommendation'])} Evidence {md(item['evidence'][0]['path'])}."
                     for item in report["findings"])
    lines.extend(["", "Made with ❤️ Hamid", ""])
    return "\n".join(lines)


def report_html(record: dict, report: dict, gates: dict) -> str:
    label = "Not Measured" if report["health_score"] is None else f"{report['health_score']:.1f} / 100"
    metrics = "".join(
        f'<li data-searchable>{text(metric["id"])} · {text(metric.get("score", "Not Measured"))}'
        f' <small>{text(metric.get("reason", ""))}</small></li>' for metric in report["metrics"]
    )
    rows = "".join(
        f'<details data-searchable><summary>{text(item["description"])}</summary>'
        f'<p>{text(item["recommendation"])}</p><p>{text(item["evidence"][0]["path"])}</p></details>'
        for item in report["findings"]
    ) or "<p>No findings were recorded by the executed checks.</p>"
    body = (
        f'<section><p><strong>{text(record["project_id"])}</strong> · {text(record["id"])}</p>'
        f'<p>Commit {text(record["source"]["commit"] or "unavailable")} · {text(record["source"]["tree_state"])}</p>'
        f'<p>Health <strong>{label}</strong> · Coverage <strong>{report["coverage"]:.1%}</strong> · '
        f'Release readiness <strong>{text(gates["status"].replace("_", " "))}</strong></p></section>'
        '<p><label for="filter">Filter measurements and findings</label> '
        '<input id="filter" data-filter type="search"></p>'
        f'<h2>Measurements</h2><ul>{metrics}</ul><h2>Findings</h2>{rows}'
    )
    return page("Audit report", body)


def attestations(path: Path, identity: dict) -> tuple[dict, dict]:
    bundle = read_json(path)
    if bundle.get("schema_version") != "1.0" or bundle.get("source") != identity:
        raise AetError("Evidence bundle must match the run's exact source identity.")
    measurements = {}
    for item in bundle["measurements"]:
        category, score = item["category"], item["score"]
        if (category not in _CATEGORIES or category in measurements or isinstance(score, bool) or
                not isinstance(score, (int, float)) or not 0 <= score <= 100 or not item["method"].strip()):
            raise AetError("Attested measurement has an invalid category, score or method.")
        proofs = item["evidence"]
        if not proofs:
            raise AetError("Attested measurements require evidence files.")
        for proof in proofs:
            evidence = contained(path.parent.resolve(strict=True), proof["file"])
            if not evidence.is_file():
                raise AetError("Attested evidence file is missing.")
            with evidence.open("rb") as stream:
                data = stream.read(8_000_001)
            if len(data) > 8_000_000 or digest(data) != proof["sha256"]:
                raise AetError("Attested evidence does not match its declared SHA-256.")
        measurements[category] = (score, ["attestations"])
    return measurements, bundle


def run_audit(project: Project, policy: dict | None = None, measurements_path: Path | None = None) -> dict:
    if not project.source.is_dir():
        raise AetError("Registered source directory is unavailable.")
    policy = _DEFAULT_POLICY if policy is None else policy
    policy_config(policy)
    history = project.path("history")
    run_id = uuid4().hex
    staging = Path(mkdtemp(prefix=".run-", dir=history))
    record = {"schema_version": "1.0", "id": run_id, "project_id": project.id, "started_at": now(),
              "state": "running", "source": {"commit": None, "tree_state": "not_git"},
              "config_sha256": digest(encoded({"project": project.config, "audit": policy})),
              "tools": {"python": platform.python_version()}, "artifacts": []}
    write_json(staging / "run.json", record)
    try:
        snapshot = inventory(project.source)
        record["source"] = source_identity(project.source, snapshot)
        xml = inspect_xml(project.source, snapshot)
        registry = device_registry(project)
        validate_registry(registry)
        artifacts = {}
        for kind, data in [("inventory", snapshot), ("xml-observations", xml), ("device-coverage", coverage(registry)),
                           ("audit-policy", policy)]:
            payload = encoded(data)
            path = kind + ".json"
            write_bytes(staging / path, payload)
            artifacts[kind] = {"id": kind, "kind": "snapshot", "path": path, "sha256": digest(payload)}
        results = findings(project, xml, artifacts["xml-observations"])
        measures = {}
        discovery = snapshot["discovery"]
        if discovery["status"] != "inconclusive" and not discovery["warnings"]:
            measures["architecture"] = (
                100 if discovery["status"] == "detected" else 0, ["inventory"]
            )
        buttons = sum(item.get("image_buttons", 0) for item in xml)
        if buttons:
            unlabeled = sum(item.get("without_local_label", 0) for item in xml)
            measures["accessibility"] = (100 * (buttons - unlabeled) / buttons, ["xml-observations"])
        attested = {}
        if measurements_path is not None:
            attested, bundle = attestations(measurements_path, record["source"])
            data = encoded(bundle)
            write_bytes(staging / "attestations.json", data)
            artifacts["attestations"] = {"id": "attestations", "kind": "measurement",
                                         "path": "attestations.json", "sha256": digest(data)}
            measures.update(attested)
            record["config_sha256"] = digest(encoded({"project": project.config, "audit": policy,
                                                     "attestations": digest(data)}))
        report = audit_report(run_id, policy, results, measures)
        gates = readiness(report, set(attested))
        validate_data("audit-report", report)
        record.update(state="partial" if snapshot["warnings"] else "succeeded", finished_at=now(),
                      artifacts=list(artifacts.values()))
        write_json(staging / "audit.json", report)
        write_json(staging / "readiness.json", gates)
        write_bytes(staging / "report.md", markdown(record, report, gates).encode())
        write_bytes(staging / "report.html", report_html(record, report, gates).encode())
        for filename in ("audit.json", "readiness.json", "report.md", "report.html"):
            record["artifacts"].append({"id": filename, "kind": "snapshot", "path": filename,
                                        "sha256": digest((staging / filename).read_bytes())})
        validate_data("run-record", record)
        write_json(staging / "run.json", record)
    except Exception:
        record.update(state="failed", finished_at=now(), error_codes=["audit_failed"])
        write_json(staging / "run.json", record)
        staging.replace(history / run_id)
        raise
    staging.replace(history / run_id)
    return record


def history(project: Project) -> list[dict]:
    result = []
    for directory in project.path("history").iterdir():
        if directory.is_dir() and len(directory.name) == 32 and all(ch in "0123456789abcdef" for ch in directory.name):
            run = project.path(f"history/{directory.name}/run.json")
            if run.is_file():
                result.append(read_json(run))
    return sorted(result, key=lambda item: item["started_at"], reverse=True)


def verify_run(project: Project, run_id: str) -> dict:
    if len(run_id) != 32 or any(ch not in "0123456789abcdef" for ch in run_id):
        raise AetError("Invalid run ID.")
    record = read_json(project.path(f"history/{run_id}/run.json"))
    validate_data("run-record", record)
    if record["id"] != run_id or record["project_id"] != project.id:
        raise AetError("Run manifest does not match its project and directory.")
    if record["state"] not in {"succeeded", "partial"}:
        raise AetError("No completed evidence bundle exists for this run.")
    for artifact in record["artifacts"]:
        path = project.path(f"history/{run_id}/{artifact['path']}")
        with path.open("rb") as stream:
            data = stream.read(8_000_001)
        if len(data) > 8_000_000 or digest(data) != artifact["sha256"]:
            raise AetError(f"Artifact digest failed: {artifact['id']}")
    report = read_json(project.path(f"history/{run_id}/audit.json"))
    validate_data("audit-report", report)
    if report["run_id"] != run_id:
        raise AetError("Audit belongs to a different run.")
    gates = read_json(project.path(f"history/{run_id}/readiness.json"))
    return {"run_id": run_id, "artifacts_verified": len(record["artifacts"]), "readiness": gates}
