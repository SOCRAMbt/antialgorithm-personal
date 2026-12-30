"""The only module that writes state: OS-level lock, atomic replace, physical delete.

Mutations must run inside `locked()`. Reads take no lock (files are only ever
replaced atomically) and create nothing on disk.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from .paths import state_dir
from .schema import EXIT_IO, AAError

if os.name == "nt":
    import msvcrt

    def _try_lock(fd: int) -> None:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

    def _unlock(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _try_lock(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_UN)


def _io_error(action: str, path: Path, exc: OSError) -> AAError:
    return AAError(f"cannot {action} {path}: {exc.strerror or exc}", EXIT_IO)


def _retry(action):
    """Windows refuses replace/open for a moment while another process holds the file."""
    for attempt in range(100):
        try:
            return action()
        except PermissionError:
            if attempt == 99:
                raise
            time.sleep(0.02)


@contextmanager
def locked(timeout: float = 30.0):
    """Exclusive lock over the state directory. The OS drops it if the holder dies. Not reentrant."""
    root = state_dir()
    path = root / ".lock"
    try:
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    except OSError as exc:
        raise _io_error("open lock", path, exc) from exc
    try:
        deadline = time.monotonic() + timeout
        while True:
            try:
                _try_lock(fd)
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise AAError(f"state is locked by another process: {path}", EXIT_IO) from exc
                time.sleep(0.01)
        try:
            yield
        finally:
            _unlock(fd)
    finally:
        os.close(fd)


def read_bytes(path: Path) -> bytes | None:
    try:
        return _retry(path.read_bytes)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise _io_error("read", path, exc) from exc


def atomic_write(path: Path, data: bytes) -> None:
    tmp = ""
    try:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        _retry(lambda: os.replace(tmp, path))
    except OSError as exc:
        raise _io_error("write", path, exc) from exc
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)


def encode(value) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise AAError(f"value is not storable JSON: {exc}") from exc


def read_json(path: Path, default):
    """Missing file gives `default`; a corrupt one is an error, never silently replaced."""
    data = read_bytes(path)
    if data is None:
        return default
    try:
        value = json.loads(data.decode("utf-8-sig"))
    except (ValueError, RecursionError) as exc:
        raise AAError(f"corrupt file, fix or remove it: {path}", EXIT_IO) from exc
    if not isinstance(value, dict):
        raise AAError(f"corrupt file (not an object): {path}", EXIT_IO)
    return value


def write_json(path: Path, value) -> None:
    atomic_write(path, encode(value) + b"\n")


def read_lines(path: Path) -> list[bytes]:
    data = read_bytes(path) or b""
    return [line.rstrip(b"\r") for line in data.split(b"\n") if line.strip()]


def write_lines(path: Path, lines: list[bytes]) -> None:
    atomic_write(path, b"".join(line + b"\n" for line in lines))


def delete(path: Path) -> bool:
    try:
        _retry(path.unlink)
        return True
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise _io_error("delete", path, exc) from exc


def purge_leftovers() -> int:
    """Delete temp files and backups of state files (call under lock).

    Only names derived from our own files are touched.
    """
    root = state_dir()
    ours = ("ledger", "genome", "preferences")
    found = [p for name in ("ledger.jsonl", "genome.json", "preferences.json") for p in root.glob(name + "?*")]
    found += [p for p in (root / "backups").glob("*") if p.name.startswith(ours)]
    found += (root / "projects").glob("*.json?*")
    return sum(delete(path) for path in found if path.is_file())
