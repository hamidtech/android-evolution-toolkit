"""Bounded local subprocess calls. Callers construct fixed argument arrays."""

import os
from pathlib import Path
import subprocess

from aet.storage import AetError


def command(arguments: list[str], *, cwd: Path | None = None, timeout: int = 25,
            check: bool = True, env: dict | None = None) -> subprocess.CompletedProcess:
    try:
        result = subprocess.run(arguments, cwd=cwd, timeout=timeout, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8", errors="replace", env=env)
    except FileNotFoundError as error:
        raise AetError(f"Required tool is unavailable: {arguments[0]}") from error
    except subprocess.TimeoutExpired as error:
        raise AetError(f"Tool exceeded its deadline: {arguments[0]}") from error
    if check and result.returncode:
        raise AetError(f"{arguments[0]} exited with status {result.returncode}.")
    if len(result.stdout) > 8_000_000:
        raise AetError(f"{arguments[0]} output exceeded the result limit.")
    return result


def git(root: Path, *arguments: str, check: bool = True):
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS="1")
    return command(["git", "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
                    "-c", "diff.external=", "-C", str(root), *arguments],
                   cwd=root, env=environment, check=check)
