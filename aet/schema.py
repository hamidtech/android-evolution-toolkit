"""Offline validation of AET contracts."""

from datetime import datetime
import json
from pathlib import Path
import re

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource

from aet.storage import read_json

_SCHEMAS = Path(__file__).with_name("schemas")
_FORMATS = FormatChecker(["regex"])
_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})")


@_FORMATS.checks("date-time", raises=ValueError)
def check_timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return True
    if not _TIMESTAMP.fullmatch(value):
        return False
    datetime.fromisoformat(value)
    return True


def validate_data(contract: str, payload: object) -> None:
    schemas = {
        path.name.removesuffix(".schema.json"): json.loads(path.read_text(encoding="utf-8"))
        for path in _SCHEMAS.glob("*.schema.json")
    }
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in schemas.values()
    )
    validator = Draft202012Validator(schemas[contract], registry=registry, format_checker=_FORMATS)
    validator.validate(payload)


def contracts() -> list[str]:
    return sorted(path.name.removesuffix(".schema.json") for path in _SCHEMAS.glob("*.schema.json"))


def validate(contract: str, file: Path) -> None:
    validate_data(contract, read_json(file))
