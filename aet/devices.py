"""JSON device registry and read-only ADB observations."""

import math
from pathlib import Path
import re

from aet.local_tools import command
from aet.schema import validate_data
from aet.storage import AetError, Project, now, read_json, write_json


def profiles(path: Path) -> dict:
    return read_json(path) if path.exists() else {"schema_version": "1.0", "profiles": []}


def validate_registry(registry: dict) -> None:
    validate_data("device-registry", registry)
    ids = set()
    for profile in registry["profiles"]:
        if profile["id"] in ids:
            raise AetError(f"Duplicate device ID: {profile['id']}")
        ids.add(profile["id"])
        modes = set()
        for display in profile["displays"]:
            mode = (display["orientation"], display["posture"])
            if mode in modes:
                raise AetError(f"Duplicate display mode in {profile['id']}.")
            modes.add(mode)
            pixels, dp = display["resolution_px"], display["dimensions_dp"]
            ratio = display["aspect_ratio"]
            if not math.isclose(pixels["width"] / pixels["height"], ratio["width"] / ratio["height"],
                                rel_tol=0.002):
                raise AetError(f"Aspect ratio disagrees with display size in {profile['id']}.")
            for axis in ("width", "height"):
                if abs(dp[axis] - pixels[axis] * 160 / display["density_dpi"]) > 1:
                    raise AetError(f"Logical density disagrees with dp in {profile['id']}.")
        if profile["baseline_status"] == "approved":
            if profile["kind"] == "physical" and any(profile[key] is None for key in ("ram_mib", "android_api", "oem_skin")):
                raise AetError(f"Approved physical profile requires verified device metadata: {profile['id']}.")
            if not any(item["status"] == "verified" and item["type"] != "synthetic" for item in profile["sources"]):
                raise AetError("Approved profiles require verified, non-synthetic evidence.")


def device_registry(project: Project) -> dict:
    return profiles(project.path("device-matrix/registry.json"))


def import_devices(project: Project, file: Path) -> dict:
    new = read_json(file)
    if "profiles" not in new:
        new = {"schema_version": "1.0", "profiles": [new]}
    validate_registry(new)
    path = project.path("device-matrix/registry.json")
    lock = project.path("device-matrix/.import.lock")
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise AetError("Device registry import is already locked.") from error
    try:
        existing = {item["id"]: item for item in profiles(path)["profiles"]}
        for item in new["profiles"]:
            if item["id"] in existing and item != existing[item["id"]]:
                raise AetError(f"Device ID already holds different data: {item['id']}")
            existing[item["id"]] = item
        registry = {"schema_version": "1.0", "profiles": [existing[key] for key in sorted(existing)]}
        validate_registry(registry)
        write_json(path, registry)
        return registry
    finally:
        lock.rmdir()


def coverage(registry: dict) -> dict:
    matrix = {}
    for item in registry["profiles"]:
        for display in item["displays"]:
            dimensions = (item["form_factor"], display["orientation"], display["posture"])
            for config in item["configurations"]:
                key = (*dimensions, config["font_scale"], tuple(sorted(config["accessibility"])))
                matrix.setdefault(key, []).append(item["id"])
    targets = {("phone", "portrait", "flat"), ("phone", "landscape", "flat"),
               ("tablet", "portrait", "flat"), ("tablet", "landscape", "flat"),
               ("foldable", "portrait", "folded"), ("foldable", "portrait", "unfolded"),
               ("foldable", "landscape", "unfolded")}
    return {"configured": [
        {"form_factor": form, "orientation": orientation, "posture": posture, "font_scale": scale,
         "accessibility": accessibility, "profiles": sorted(ids)}
        for (form, orientation, posture, scale, accessibility), ids in sorted(matrix.items())
    ], "uncovered_reference_dimensions": [list(key) for key in sorted(targets - {key[:3] for key in matrix})],
        "approved_profiles": [p["id"] for p in registry["profiles"] if p["baseline_status"] == "approved"],
        "execution": "not_measured"}


def adb_devices() -> list[dict]:
    output = command(["adb", "devices"]).stdout
    return [{"serial": serial, "state": state}
            for serial, state in re.findall(r"(?m)^([^\s]+)\t([^\s]+)", output)]


def adb_profile(serial: str, profile_id: str, form: str, orientation: str, posture: str) -> dict:
    if serial not in {item["serial"] for item in adb_devices() if item["state"] == "device"}:
        raise AetError("Select an attached, authorized ADB serial.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]*", serial):
        raise AetError("Invalid ADB serial.")
    def query(*args):
        return command(["adb", "-s", serial, "shell", *args]).stdout.strip()

    sizes = re.findall(r"(?:Physical|Override) size: (\d+)x(\d+)", query("wm", "size"))
    densities = re.findall(r"(?:Physical|Override) density: (\d+)", query("wm", "density"))
    if not sizes or not densities or int(densities[-1]) <= 0:
        raise AetError("ADB did not report usable display geometry.")
    width, height = map(int, sizes[-1])
    if orientation == "landscape" and height > width or orientation == "portrait" and width > height:
        width, height = height, width
    dpi = int(densities[-1])
    api = query("getprop", "ro.build.version.sdk")
    ram = re.search(r"MemTotal:\s*(\d+)", query("cat", "/proc/meminfo"))
    font = query("settings", "get", "system", "font_scale")
    base = math.gcd(width, height)
    if not base:
        raise AetError("ADB returned zero display geometry.")
    profile = {
        "schema_version": "1.0", "id": profile_id, "kind": "physical", "form_factor": form,
        "manufacturer": query("getprop", "ro.product.manufacturer") or "Unknown",
        "model": query("getprop", "ro.product.model") or "Unknown",
        "android_api": int(api) if api.isdigit() else None, "ram_mib": int(ram[1]) // 1024 if ram else None,
        "oem_skin": None, "baseline_status": "candidate",
        "displays": [{"orientation": orientation, "posture": posture,
                      "resolution_px": {"width": width, "height": height}, "density_dpi": dpi,
                      "dimensions_dp": {"width": round(width * 160 / dpi, 2), "height": round(height * 160 / dpi, 2)},
                      "aspect_ratio": {"width": width // base, "height": height // base}, "cutout": {"status": "unknown"}}],
        "configurations": [{"font_scale": float(font) if font not in ("null", "") else 1.0, "accessibility": []}],
        "sources": [{"type": "adb", "reference": "Local ADB snapshot; display orientation and posture supplied by operator",
                     "status": "unverified", "observed_at": now()}],
    }
    validate_registry({"schema_version": "1.0", "profiles": [profile]})
    return profile
