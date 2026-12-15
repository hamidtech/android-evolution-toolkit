from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from PIL import Image

from aet import audit, dashboard, devices, github, jobs, providers, trace, twin, verification
from aet.inventory import inventory
from aet.local_tools import git
from aet.storage import AetError, Registry, digest, read_json, write_json

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = self.root / "android"
        self.source.mkdir()
        self.workspace = self.root / "states" / "demo"
        self.registry = Registry(self.root / "states")
        (self.source / "settings.gradle.kts").touch()
        app = self.source / "app/src/main"
        (app / "kotlin").mkdir(parents=True)
        (app / "res/layout").mkdir(parents=True)
        (app / "kotlin/Main.kt").write_text("import androidx.compose.runtime.Composable\n")
        (app / "AndroidManifest.xml").write_text(
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
            '<application android:usesCleartextTraffic="true"/></manifest>')
        (app / "res/layout/main.xml").write_text(
            '<ImageButton xmlns:android="http://schemas.android.com/apk/res/android"/>')
        self.project = self.registry.register("demo", self.source, self.workspace, "example/android")

    def test_projects_and_read_only_audit(self):
        self.assertEqual(self.registry.open("demo"), self.project)
        self.assertEqual(self.registry.register("demo", self.source, self.workspace, "example/android"), self.project)
        with self.assertRaises(AetError):
            self.registry.register("overlap", self.source, self.root / "states/overlap", None)
        other = self.root / "second"
        other.mkdir()
        second = self.registry.register("second", other, self.root / "states/second", None)
        self.assertNotEqual(second.workspace, self.project.workspace)
        snapshot = inventory(self.source)
        self.assertIn("compose", snapshot["capabilities"])
        run = audit.run_audit(self.project)
        directory = self.workspace / "history" / run["id"]
        report = read_json(directory / "audit.json")
        self.assertEqual({result["category"] for result in report["findings"]}, {"security", "accessibility"})
        self.assertIsNone(report["health_score"])
        self.assertEqual(audit.verify_run(self.project, run["id"])["readiness"]["status"], "not_measured")
        self.assertIn("Made with ❤️ Hamid", (directory / "report.html").read_text(encoding="utf-8"))
        self.assertEqual(inventory(self.source), snapshot)
        self.assertEqual(audit.history(second), [])
        (directory / "report.md").write_text("modified")
        with self.assertRaises(AetError):
            audit.verify_run(self.project, run["id"])

    def test_attested_gate_and_mismatched_digest(self):
        preliminary = audit.run_audit(self.project)
        proof = self.root / "proof.json"
        proof.write_text("{}")
        attested = self.root / "attested.json"
        bundle = {"schema_version": "1.0", "source": preliminary["source"], "measurements": [
            {"category": category, "score": 100, "method": "synthetic example",
             "evidence": [{"file": "proof.json", "sha256": digest(proof.read_bytes())}]}
            for category in ("functional", "accessibility", "security", "device", "regression", "performance")
        ]}
        write_json(attested, bundle)
        report = audit.run_audit(self.project, read_json(EXAMPLES / "audit-policy.json"), attested)
        self.assertEqual(audit.verify_run(self.project, report["id"])["readiness"]["status"], "passed")
        proof.write_text("changed")
        with self.assertRaises(AetError):
            audit.run_audit(self.project, measurements_path=attested)
        self.assertEqual(audit.history(self.project)[0]["state"], "failed")

    def test_dashboard_loopback_routing(self):
        run = audit.run_audit(self.project)
        with dashboard.server(self.registry, 0) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                http = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                http.request("GET", f"/projects/demo/runs/{run['id']}")
                response = http.getresponse()
                self.assertEqual(response.status, 200)
                self.assertIn("Audit report", response.read().decode())
                http.request("GET", "/api/v1/projects")
                self.assertEqual(json.loads(http.getresponse().read()), {"projects": ["demo"]})
                http.request("GET", "/", headers={"Host": "unrelated.example"})
                self.assertEqual(http.getresponse().status, 403)
                http.close()
            finally:
                server.shutdown()
                thread.join(timeout=3)

    def test_device_import_is_idempotent(self):
        first = devices.import_devices(self.project, EXAMPLES / "device-profile.json")
        second = devices.import_devices(self.project, EXAMPLES / "device-profile.json")
        self.assertEqual(first, second)
        self.assertEqual(len(devices.coverage(first)["configured"]), 2)
        self.assertEqual(devices.coverage(first)["execution"], "not_measured")

    def test_twin_fixture_visual_and_parity(self):
        spec = read_json(EXAMPLES / "twin.json")
        scenario = read_json(EXAMPLES / "scenario.json")
        data = verification.fixture(scenario, 12)
        self.assertEqual(data, verification.fixture(scenario, 12))
        result = twin.execute(spec, scenario, data["digest"])
        self.assertEqual(result["status"], "passed")
        self.assertEqual(twin.handoff(spec)["tokens"]["radius_dp"], 12)
        spec["title"] = "<script>bad()</script>"
        self.assertIn("&lt;script&gt;", twin.render(spec))
        left, right, diff = [self.root / f"{name}.png" for name in ("left", "right", "diff")]
        Image.new("RGB", (2, 2), "black").save(left)
        current = Image.new("RGB", (2, 2), "black")
        current.putpixel((0, 0), (255, 0, 0))
        current.save(right)
        visual = verification.image_measurement(left, right, 0.1, diff_path=diff)
        self.assertEqual(visual["changed_fraction"], 0.25)
        self.assertEqual(visual["status"], "failed")
        self.assertEqual(verification.comparable_results([result], [])["measured"], 0)

    def test_trace_impact_with_cycle_and_unknown(self):
        graph = {"schema_version": "1.0", "nodes": [
            {"id": name, "kind": kind, "reference": f"docs/{name}"}
            for name, kind in [("req", "requirement"), ("cmp", "component"), ("test", "test")]
        ], "edges": [
            {"from": "req", "to": "cmp", "type": "lineage"},
            {"from": "cmp", "to": "test", "type": "lineage"},
            {"from": "test", "to": "cmp", "type": "affects"},
        ]}
        result = trace.impact(graph, ["cmp", "unmapped"])
        self.assertEqual(result["tests"], ["test"])
        self.assertEqual(result["unknown"], ["unmapped"])
        self.assertIn({"node": graph["nodes"][0], "reason_path": ["cmp", "req"]}, result["origins"])

    def test_worktree_commit_preserves_source(self):
        git(self.source, "init", "-b", "main")
        git(self.source, "config", "user.name", "Synthetic author")
        git(self.source, "config", "user.email", "fixture@example.com")
        git(self.source, "add", ".")
        git(self.source, "commit", "-m", "Synthetic Android fixture")
        original = git(self.source, "rev-parse", "HEAD").stdout.strip()
        destination = self.workspace / "worktrees" / "work"
        with patch("aet.github.issue", return_value={"number": 22, "state": "open"}):
            github.worktree(self.project, 22, original, destination)
            (destination / "settings.gradle.kts").write_text("// change")
            result = github.commit(self.project, 22, destination, ["settings.gradle.kts"], "Add fixture")
        self.assertNotEqual(result["commit"], original)
        self.assertEqual(git(self.source, "rev-parse", "HEAD").stdout.strip(), original)
        self.assertEqual((self.source / "settings.gradle.kts").read_text(), "")

    def test_allowlisted_roles_and_dependency_cycle(self):
        plan = read_json(EXAMPLES / "plan.json")
        result = jobs.execute(self.registry, plan)
        self.assertEqual(result["state"], "succeeded")
        self.assertIn("run_id", result["jobs"]["audit-demo"]["result"])
        self.assertEqual(read_json(self.registry.root / "plans" / (result["id"] + ".json")), result)
        plan["jobs"][0]["depends_on"] = ["audit-demo"]
        with self.assertRaises(AetError):
            jobs.execute(self.registry, plan)

    def test_provider_preview_uses_no_network(self):
        with patch("aet.providers.build_opener") as network:
            result = providers.request_review(read_json(EXAMPLES / "provider.json"), b"synthetic", send=False)
        self.assertEqual(result["state"], "planned")
        network.assert_not_called()
