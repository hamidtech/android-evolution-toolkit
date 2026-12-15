"""Command-line entry points for the foundation."""

import argparse
from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import re
import sys

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError
from referencing import Registry, Resource

from aet.adapters.android import NativeAndroidAdapter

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


def reject_non_json_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def validate(contract: str, file: Path) -> None:
    schemas = {
        path.name.removesuffix(".schema.json"): json.loads(path.read_text(encoding="utf-8"))
        for path in _SCHEMAS.glob("*.schema.json")
    }
    registry = Registry().with_resources(
        (schema["$id"], Resource.from_contents(schema)) for schema in schemas.values()
    )
    with file.open(encoding="utf-8") as stream:
        payload = json.load(stream, parse_constant=reject_non_json_constant)
    validator = Draft202012Validator(schemas[contract], registry=registry, format_checker=_FORMATS)
    validator.validate(payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aet")
    commands = parser.add_subparsers(dest="command", required=True)
    discover = commands.add_parser("discover", help="inspect an existing Android checkout")
    discover.add_argument("root", type=Path)
    validate_command = commands.add_parser("validate", help="validate a JSON artifact offline")
    validate_command.add_argument(
        "contract",
        choices=sorted(path.name.removesuffix(".schema.json") for path in _SCHEMAS.glob("*.schema.json")),
    )
    validate_command.add_argument("file", type=Path)
    arguments = parser.parse_args(argv)

    try:
        if arguments.command == "discover":
            root = arguments.root.resolve(strict=True)
            if not root.is_dir():
                parser.error("project root must be a directory")
            print(json.dumps(asdict(NativeAndroidAdapter().discover(root)), indent=2))
        else:
            validate(arguments.contract, arguments.file)
            print(json.dumps({"contract": arguments.contract, "valid": True}))
    except ValidationError as error:
        field = ".".join(str(part) for part in error.absolute_path) or "<root>"
        print(f"aet: invalid artifact at {field} ({error.validator})", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError):
        print("aet: could not read the supplied path as the requested input", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
