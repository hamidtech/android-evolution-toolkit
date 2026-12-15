"""Command-line entry points for Android Evolution Toolkit."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from jsonschema.exceptions import ValidationError

from aet.adapters.android import NativeAndroidAdapter

from aet.operations import add_commands, local, registered
from aet.schema import contracts, validate
from aet.storage import AetError

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aet")
    parser.add_argument("--home", type=Path, help="override the local registry directory")
    commands = parser.add_subparsers(dest="command", required=True)
    discover = commands.add_parser("discover", help="inspect an existing Android checkout")
    discover.add_argument("root", type=Path)
    validate_command = commands.add_parser("validate", help="validate a JSON artifact offline")
    validate_command.add_argument(
        "contract",
        choices=contracts(),
    )
    validate_command.add_argument("file", type=Path)
    add_commands(commands)
    arguments = parser.parse_args(argv)

    try:
        if arguments.command == "discover":
            root = arguments.root.resolve(strict=True)
            if not root.is_dir():
                parser.error("project root must be a directory")
            print(json.dumps(asdict(NativeAndroidAdapter().discover(root)), indent=2))
        elif arguments.command == "validate":
            validate(arguments.contract, arguments.file)
            print(json.dumps({"contract": arguments.contract, "valid": True}))
        else:
            result = local(arguments)
            if result is None:
                result = registered(arguments)
            if result is not None:
                print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except ValidationError as error:
        field = ".".join(str(part) for part in error.absolute_path) or "<root>"
        print(f"aet: invalid artifact at {field} ({error.validator})", file=sys.stderr)
        return 1
    except AetError as error:
        print(f"aet: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, IndexError):
        print("aet: could not read the supplied path as the requested input", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
