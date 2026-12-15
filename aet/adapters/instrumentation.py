"""Run an explicitly selected Android instrumentation test on an authorized device."""

import re
from time import monotonic

from aet.devices import adb_devices
from aet.local_tools import command
from aet.storage import AetError, digest

_COMPONENT = re.compile(r"[a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+/[a-zA-Z0-9_.$]+")
_SELECTOR = re.compile(r"[a-zA-Z0-9_.$]+(?:#[a-zA-Z0-9_]+)?")


def run(serial: str, runner: str, selector: str, scenario_id: str, fixture_digest: str,
        timeout: int) -> dict:
    if not _COMPONENT.fullmatch(runner) or not _SELECTOR.fullmatch(selector):
        raise AetError("Supply a package/runner component and an instrumentation class or class#test.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]*", serial):
        raise AetError("Invalid ADB serial.")
    if not re.fullmatch(r"[a-f0-9]{64}", fixture_digest) or not 1 <= timeout <= 300:
        raise AetError("Supply the exact fixture SHA-256 and a timeout from 1 to 300 seconds.")
    if serial not in {row["serial"] for row in adb_devices() if row["state"] == "device"}:
        raise AetError("Selected ADB serial is unavailable or unauthorized.")
    start = monotonic()
    result = command(["adb", "-s", serial, "shell", "am", "instrument", "-w", "-e", "class",
                      selector, runner], timeout=timeout, check=False)
    output = result.stdout + result.stderr
    status = "not_measured"
    if re.search(r"(?m)^FAILURES!!!", output) or "INSTRUMENTATION_STATUS_CODE: -2" in output:
        status = "failed"
    elif not result.returncode and re.search(r"(?m)^OK \([1-9][0-9]* tests?\)", output):
        status = "passed"
    return {"target": "android-instrumentation", "scenario_id": scenario_id, "fixture_digest": fixture_digest,
            "status": status, "elapsed_seconds": round(monotonic() - start, 3),
            "transcript_sha256": digest(output.encode()),
            **({"reason": "ADB did not report a recognized test completion."} if status == "not_measured" else {})}
