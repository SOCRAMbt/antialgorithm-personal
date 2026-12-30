"""Report what this environment can really do, so nothing is claimed that did not run."""

from __future__ import annotations

import importlib.util
import shutil
import sys


def report() -> dict:
    extras = {name: importlib.util.find_spec(name) is not None for name in ("resvg_py", "PIL", "cairosvg", "numpy")}
    rsvg = shutil.which("rsvg-convert") is not None
    raster = (rsvg or extras["resvg_py"] or extras["cairosvg"]) and extras["PIL"]
    python_ok = sys.version_info >= (3, 10)
    return {
        "python": ".".join(map(str, sys.version_info[:3])),
        "python_supported": python_ok,
        "extras": extras,
        "rsvg_convert": rsvg,
        # Level 0 is the prompt-only skill; this code running at all means at least level 1.
        "level": 2 if raster else 1,
        "degraded": not (python_ok and raster),
        "warnings": [] if raster else ["no SVG rasterizer with Pillow: visual checks are static only"],
    }


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("doctor", parents=[common], help="report real capabilities")
    parser.set_defaults(handler=lambda args: report())
