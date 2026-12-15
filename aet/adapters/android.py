"""Conventional Android layout discovery using names and metadata only."""

import os
from pathlib import Path
import stat

from aet.contracts import Discovery, Observation

_EXCLUDED = {".git", ".gradle", ".idea", ".aet", ".venv", "build", "node_modules"}
_GRADLE_FILES = {"settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts"}
_MAX_DEPTH = 16
_MAX_ENTRIES = 50_000
_MAX_OBSERVATIONS = 100


class NativeAndroidAdapter:
    def discover(self, root: Path) -> Discovery:
        observations: list[Observation] = []
        warnings: set[str] = set()
        gradle = False
        manifest = False
        remaining = _MAX_ENTRIES

        def observe(capability: str, path: Path, confidence: str) -> None:
            if len(observations) < _MAX_OBSERVATIONS:
                observations.append(Observation(capability, path.as_posix(), confidence))
            else:
                warnings.add("Observation limit reached.")

        pending = [Path(".")]
        while pending and remaining:
            directory = pending.pop()
            try:
                with os.scandir(root / directory) as entries:
                    batch = []
                    for entry in entries:
                        if not remaining:
                            warnings.add("Entry limit reached.")
                            break
                        remaining -= 1
                        batch.append(entry)
            except OSError:
                warnings.add("A directory could not be read.")
                continue

            children = []
            for entry in sorted(batch, key=lambda item: item.name):
                relative = directory / entry.name
                try:
                    if entry.is_symlink():
                        continue
                    if os.name == "nt":
                        attributes = entry.stat(follow_symlinks=False).st_file_attributes
                        if attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                            continue
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name in _EXCLUDED:
                            continue
                        if len(relative.parts) > _MAX_DEPTH:
                            warnings.add("Directory depth limit reached.")
                        else:
                            children.append(relative)
                    elif entry.is_file(follow_symlinks=False):
                        parts = relative.parts
                        if entry.name in _GRADLE_FILES:
                            if not gradle:
                                observe("gradle", relative, "high")
                            gradle = True
                        if len(parts) >= 3 and parts[-3] == "src" and entry.name == "AndroidManifest.xml":
                            if not manifest:
                                observe("android_manifest", relative, "high")
                            manifest = True
                        if len(parts) >= 4 and "src" in parts[:-3]:
                            if relative.suffix == ".kt" and {"java", "kotlin"}.intersection(parts[:-1]):
                                observe("kotlin", relative, "medium")
                            if relative.suffix == ".java" and "java" in parts[:-1]:
                                observe("java", relative, "medium")
                            if relative.suffix == ".xml" and parts[-3] == "res" and (
                                parts[-2] == "layout" or parts[-2].startswith("layout-")
                            ):
                                observe("xml_views", relative, "high")
                except OSError:
                    warnings.add("An entry could not be inspected.")
            pending.extend(reversed(children))

        if not remaining:
            warnings.add("Entry limit reached.")
        if gradle and manifest:
            status = "detected"
        elif warnings:
            status = "inconclusive"
        else:
            status = "not_detected"
        return Discovery("native-android", status, tuple(observations), tuple(sorted(warnings)))
