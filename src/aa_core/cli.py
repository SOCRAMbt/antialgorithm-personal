"""Unified `aa` command line. Feature modules register their own subcommands."""

from __future__ import annotations

import argparse
import importlib
import json
import sys

from . import __version__
from .schema import EXIT_IO, EXIT_OK, EXIT_USAGE, AAError, envelope

# name_check is registered by text_lint under the shared `lint` parser.
MODULES = (
    "doctor", "problem_frame", "divergence", "seed_engine", "novelty", "creative_collision",
    "signature", "ledger", "genome", "svg_check", "art_direction", "text_lint", "evaluation",
)


def _common() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    common.add_argument("--json", action="store_true", help="print the versioned JSON envelope")
    common.add_argument("--project", metavar="ID", help="project scope for memory")
    common.add_argument("--incognito", action="store_true", help="write nothing to disk")
    return common


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aa", description="antialgorithm Personal Edition")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    common = _common()
    for name in MODULES:
        module = importlib.import_module(f"{__package__}.{name}")
        register = getattr(module, "register", None)
        if register:
            register(subparsers, common)
    return parser


def _human(data) -> str:
    return data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False, default=str)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        args = build_parser().parse_args(argv)
        for flag, default in (("json", False), ("project", None), ("incognito", False)):
            if not hasattr(args, flag):
                setattr(args, flag, default)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else EXIT_USAGE
    command = " ".join(
        str(part) for part in [args.command, *[v for k, v in vars(args).items() if k.endswith("_command")]] if part
    )
    warnings: list = []
    degraded, mode_used, error, code, data = False, "", None, EXIT_OK, None
    try:
        data = args.handler(args)
        if isinstance(data, dict):
            data = dict(data)
            warnings = list(data.pop("warnings", []))
            degraded = bool(data.pop("degraded", False))
            mode_used = str(data.get("mode_used", ""))
    except AAError as exc:
        error, code = str(exc), exc.exit_code
    except OSError as exc:
        error, code = f"I/O error: {exc}", EXIT_IO
    except (ValueError, KeyError, TypeError) as exc:
        error, code = f"invalid input: {exc!r}", EXIT_USAGE
    if args.json:
        result = envelope(command, data, error=error, warnings=warnings, degraded=degraded, mode_used=mode_used)
        print(json.dumps(result, ensure_ascii=False, default=str))
    elif error:
        print(f"error: {error}", file=sys.stderr)
    else:
        print(_human(data))
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
