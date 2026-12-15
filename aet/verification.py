"""Deterministic fixtures and comparisons with explicit evidence scope."""

from pathlib import Path
import random

from PIL import Image, ImageChops

from aet.schema import validate_data
from aet.storage import AetError, digest, encoded

_MAX_PIXELS = 8_000_000


def fixture(scenario: dict, seed: int) -> dict:
    validate_data("scenario", scenario)
    rng = random.Random(seed)
    content = {
        "scenario_id": scenario["id"], "seed": seed, "given": scenario["given"],
        "steps": scenario["steps"], "assertions": scenario["assertions"],
        "synthetic_ids": [f"fixture-{rng.getrandbits(64):016x}" for _ in scenario["steps"]],
    }
    return {"schema_version": "1.0", "digest": digest(encoded(content)), **content}


def image_measurement(baseline: Path, current: Path, tolerance: float, threshold: int = 0,
                      diff_path: Path | None = None) -> dict:
    if not 0 <= tolerance <= 1 or not 0 <= threshold <= 255:
        raise AetError("Tolerance must be in [0, 1], and channel threshold in [0, 255].")
    with Image.open(baseline, formats=["PNG"]) as base, Image.open(current, formats=["PNG"]) as target:
        if base.size != target.size:
            return {"status": "not_measured", "reason": "Capture dimensions differ.",
                    "baseline_size": base.size, "current_size": target.size}
        width, height = base.size
        if width * height > _MAX_PIXELS:
            raise AetError("PNG dimensions exceed the comparison limit.")
        difference = ImageChops.difference(base.convert("RGBA"), target.convert("RGBA"))
        channels = difference.split()
        maximum = channels[0]
        for channel in channels[1:]:
            maximum = ImageChops.lighter(maximum, channel)
        mask = maximum.point(lambda value: 255 if value > threshold else 0)
        changed = mask.histogram()[255]
        if diff_path:
            with diff_path.open("xb") as file:
                mask.save(file, format="PNG")
    fraction = changed / (width * height)
    return {"status": "passed" if fraction <= tolerance else "failed", "pixels": width * height,
            "changed_pixels": changed, "changed_fraction": fraction, "tolerance": tolerance,
            "channel_threshold": threshold}


def comparable_results(first: list[dict], second: list[dict]) -> dict:
    def indexed(results):
        index = {}
        for result in results:
            key = (result["scenario_id"], result["fixture_digest"])
            if key in index or result["status"] not in {"passed", "failed", "not_measured"}:
                raise AetError("Each target needs one recognized result per scenario and fixture.")
            index[key] = result
        return index
    left, right = indexed(first), indexed(second)
    comparisons = []
    for key in sorted(left.keys() | right.keys()):
        left_status = left.get(key, {}).get("status", "not_measured")
        right_status = right.get(key, {}).get("status", "not_measured")
        status = "not_measured"
        if "not_measured" not in (left_status, right_status):
            status = "passed" if left_status == right_status == "passed" else "failed"
        comparisons.append({"scenario_id": key[0], "fixture_digest": key[1],
                            "first": left_status, "second": right_status, "status": status})
    return {"comparisons": comparisons, "measured": sum(row["status"] != "not_measured" for row in comparisons)}


def import_benchmarks(path: Path, observations: list[dict]) -> dict:
    ids = set()
    for item in observations:
        validate_data("benchmark-observation", item)
        if item["id"] in ids:
            raise AetError(f"Duplicate benchmark ID: {item['id']}")
        if item["kind"] == "verified_fact" and not any(
            source["status"] == "verified" and source["type"] != "synthetic" for source in item["sources"]
        ):
            raise AetError("A verified benchmark claim needs verified, non-synthetic provenance.")
        ids.add(item["id"])
    result = {"schema_version": "1.0", "observations": sorted(observations, key=lambda item: item["id"])}
    with path.open("xb") as output:
        output.write(encoded(result))
    return result
