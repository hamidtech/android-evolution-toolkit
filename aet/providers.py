"""Optional, explicit transfer of a curated prompt to a configured chat provider."""

import json
import os
import re
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from aet.storage import AetError, digest, encoded


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_review(config: dict, prompt: bytes, *, send: bool) -> dict:
    url = urlsplit(config["endpoint"])
    if (url.scheme != "https" or not url.hostname or url.username or url.password or
            url.query or url.fragment or url.port not in (None, 443)):
        raise AetError("Provider endpoint requires a direct HTTPS URL on port 443.")
    if url.hostname != config["allowed_host"]:
        raise AetError("Provider endpoint differs from the configured allowed host.")
    if not 0 < len(prompt) <= 16_384:
        raise AetError("Supply a curated UTF-8 prompt within the 16 KiB limit.")
    budget = config["max_output_tokens"]
    if type(budget) is not int or not 1 <= budget <= 2048:
        raise AetError("Set max_output_tokens between 1 and 2048.")
    key_name = config["key_env"]
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,80}", key_name):
        raise AetError("Invalid credential environment variable name.")
    details = {"host": url.hostname, "model": config["model"], "prompt_sha256": digest(prompt),
               "prompt_bytes": len(prompt), "max_output_tokens": budget}
    if not send:
        return {"state": "planned", **details}
    key = os.environ.get(key_name)
    if not key:
        raise AetError("Configured provider credential is unavailable.")
    body = encoded({"model": config["model"], "max_tokens": budget,
                    "messages": [{"role": "user", "content": prompt.decode("utf-8")}]})
    request = Request(config["endpoint"], data=body, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"
    }, method="POST")
    started = monotonic()
    try:
        with build_opener(NoRedirect()).open(request, timeout=20) as result:
            raw = result.read(262_145)
    except (HTTPError, URLError, TimeoutError) as error:
        raise AetError("Provider request failed or exceeded its deadline.") from error
    if len(raw) > 262_144:
        raise AetError("Provider response exceeds the accepted size.")
    response = json.loads(raw)
    content = response["choices"][0]["message"]["content"]
    if not isinstance(content, str):
        raise AetError("Provider returned an unsupported response.")
    usage = {key: value for key, value in (response.get("usage") or {}).items()
             if key in {"prompt_tokens", "completion_tokens", "total_tokens"} and
             type(value) is int and value >= 0}
    return {"state": "succeeded", **details, "elapsed_seconds": round(monotonic() - started, 3),
            "review": content, "usage": usage or None, "cost": None}
