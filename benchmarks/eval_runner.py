"""Run the benchmark from a checkout: `python benchmarks/eval_runner.py <plan|generate|...>`.

Same as `aa bench ...`, but loads only the evaluation module.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aa_core import cli  # noqa: E402

if __name__ == "__main__":
    cli.MODULES = ("evaluation",)
    sys.exit(cli.main(["bench", *sys.argv[1:]]))
