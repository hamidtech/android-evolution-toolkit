import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def cli(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "aet", *map(str, arguments)],
        capture_output=True, text=True, cwd=ROOT, timeout=15,
    )


class FoundationTests(unittest.TestCase):
    def test_schema_definitions(self):
        schemas = list((ROOT / "aet" / "schemas").glob("*.schema.json"))
        self.assertEqual(len(schemas), 10)
        for path in schemas:
            with self.subTest(path=path.name):
                Draft202012Validator.check_schema(json.loads(path.read_text()))

    def test_read_only_android_discovery(self):
        with TemporaryDirectory() as temp:
            project = Path(temp)
            files = {
                "settings.gradle.kts": "throw RuntimeException()",
                "app/src/main/AndroidManifest.xml": "fixture",
                "app/src/main/java/Example.java": "fixture",
                "app/src/main/kotlin/Example.kt": "fixture",
                "app/src/main/res/layout-land/example.xml": "fixture",
                "app/build/src/main/java/Ignored.java": "fixture",
            }
            for relative, contents in files.items():
                path = project / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(contents)
            result = cli("discover", project)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "detected")
            observations = report["observations"]
            self.assertEqual(
                {item["capability"] for item in observations},
                {"gradle", "android_manifest", "java", "kotlin", "xml_views"},
            )
            self.assertFalse(any("Ignored" in item["path"] for item in observations))
            self.assertEqual(files, {p.relative_to(project).as_posix(): p.read_text()
                                     for p in project.rglob("*") if p.is_file()})
            output = project / "discovery.json"
            output.write_text(result.stdout)
            validated = cli("validate", "discovery", output)
            self.assertEqual(validated.returncode, 0, validated.stderr)

    def test_symlink_does_not_produce_android_evidence(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            project = root / "project"
            project.mkdir()
            outside = root / "outside"
            manifest = outside / "src/main/AndroidManifest.xml"
            manifest.parent.mkdir(parents=True)
            manifest.touch()
            (project / "settings.gradle").touch()
            try:
                (project / "linked").symlink_to(outside, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are unavailable")
            result = cli("discover", project)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], "not_detected")

    def test_device_validation_resolves_local_reference_and_rejects_unverified_baseline(self):
        example = ROOT / "examples" / "device-profile.json"
        self.assertEqual(cli("validate", "device-profile", example).returncode, 0)
        profile = json.loads(example.read_text())
        with TemporaryDirectory() as temp:
            registry = Path(temp) / "registry.json"
            registry.write_text(json.dumps({"schema_version": "1.0", "profiles": [profile]}))
            valid = cli("validate", "device-registry", registry)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            profile["baseline_status"] = "approved"
            profile["approval_reference"] = "review-placeholder"
            registry.write_text(json.dumps({"schema_version": "1.0", "profiles": [profile]}))
            invalid = cli("validate", "device-registry", registry)
            self.assertEqual(invalid.returncode, 1)
            self.assertIn("invalid artifact", invalid.stderr)

    def test_device_profile_rejects_invalid_observation_date(self):
        profile = json.loads((ROOT / "examples" / "device-profile.json").read_text())
        profile["sources"][0]["observed_at"] = "2026-02-31T00:00:00Z"
        with TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            path.write_text(json.dumps(profile))
            result = cli("validate", "device-profile", path)
            self.assertEqual(result.returncode, 1)
            self.assertIn("observed_at", result.stderr)

    def test_project_example_and_invalid_path(self):
        result = cli("validate", "project", ROOT / "examples" / "project.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(cli("discover", ROOT / "missing-project").returncode, 1)
