#!/usr/bin/env python3
"""Run the `aa` CLI from a checkout or copied skill folder, without installing."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from aa_core.cli import main  # noqa: E402

sys.exit(main())
