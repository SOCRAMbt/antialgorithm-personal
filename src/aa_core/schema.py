"""Shared contracts: JSON envelope, errors and exit codes."""

from __future__ import annotations

SCHEMA_VERSION = "2.0"

EXIT_OK, EXIT_VALIDATION, EXIT_USAGE, EXIT_MISSING_EXTRA, EXIT_IO = 0, 1, 2, 3, 4

FINGERPRINT_FIELDS = (
    "composition_or_arc",
    "root_metaphor_family",
    "aesthetic_philosophy",
    "device_or_rhetoric",
)


class AAError(Exception):
    """Expected failure that the CLI turns into an error envelope."""

    def __init__(self, message: str, exit_code: int = EXIT_VALIDATION) -> None:
        super().__init__(message)
        self.exit_code = exit_code


def envelope(command: str, data=None, *, error: str | None = None, warnings=(), degraded=False, mode_used="") -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "ok": error is None,
        "command": command,
        "mode_used": mode_used,
        "degraded": degraded,
        "warnings": list(warnings),
        "data": data if data is not None else {},
        "error": error,
    }
