"""Creative decision ledger, explicit preferences and project memory.

The ledger is append-only: an edit adds a record that `supersedes` the old one.
Only `forget` rewrites it, and it removes data physically.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import paths, store
from . import structural_fp
from .schema import EXIT_IO, EXIT_USAGE, FINGERPRINT_FIELDS, AAError

OUTCOMES = ("accepted", "edited", "rejected", "abandoned")
ATTRIBUTIONS = ("context_mismatch", "execution_error", "saturation", "global_dislike")
FIELDS = (
    "id", "ts", "project", "context", "fingerprint", "surface", "summary", "outcome", "attribution",
    "promote_to_global", "supersedes", "edited_at", "source",
)
EDITABLE = ("fingerprint", "surface", "summary", "outcome", "attribution", "context", "promote_to_global")
BUNDLE_FORMAT, BUNDLE_VERSION = "antialgorithm-memory", 1
MAX_RECORD_BYTES = 16_000
MAX_INPUT_BYTES = 20_000_000
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


# --- validation -------------------------------------------------------------

def _text(value, name: str, limit: int) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise AAError(f"{name} must be a string of at most {limit} characters")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise AAError(f"{name} is not valid Unicode") from exc
    return value


def _time(value, name: str = "ts") -> datetime:
    try:
        parsed = datetime.fromisoformat(_text(value, name, 40).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise AAError(f"{name} must be an ISO-8601 date or time, got {value!r}") from exc


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _event_id(value, name: str = "id") -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise AAError(f"invalid event {name}: {value!r}")
    return value


def _normalize(event) -> dict:
    """Full validated record with every field present."""
    if not isinstance(event, dict):
        raise AAError("event must be an object")
    unknown = sorted(str(k) for k in event if k not in FIELDS)
    if unknown:
        raise AAError(f"unknown event fields: {', '.join(unknown)}")
    out = {name: event.get(name) for name in FIELDS}
    out["id"] = _event_id(out["id"]) if out["id"] is not None else uuid.uuid4().hex
    out["ts"] = _time(out["ts"]).isoformat() if out["ts"] is not None else _now()
    if out["project"] is not None:
        out["project"] = paths.project_id(out["project"])
    for name, limit in (("context", 100), ("summary", 2000), ("source", 40)):
        if out[name] is not None:
            _text(out[name], name, limit)
    out["summary"] = out["summary"] or ""
    if out["fingerprint"] is not None:
        fp = out["fingerprint"]
        if not isinstance(fp, dict) or set(fp) != set(FINGERPRINT_FIELDS):
            raise AAError(f"fingerprint needs exactly: {', '.join(FINGERPRINT_FIELDS)}")
        for name in FINGERPRINT_FIELDS:
            if not _text(fp[name], name, 200).strip():
                raise AAError(f"fingerprint field {name} is empty")
    if out["surface"] is not None and not isinstance(out["surface"], (str, dict, list)):
        raise AAError("surface must be a string, object or list")
    if out["outcome"] is not None and out["outcome"] not in OUTCOMES:
        raise AAError(f"outcome must be one of: {', '.join(OUTCOMES)}")
    if out["attribution"] is not None:
        if out["attribution"] not in ATTRIBUTIONS:
            raise AAError(f"attribution must be one of: {', '.join(ATTRIBUTIONS)}")
        if out["outcome"] in (None, "accepted"):
            raise AAError("attribution needs an outcome of edited, rejected or abandoned")
    if out["promote_to_global"] not in (None, True, False):
        raise AAError("promote_to_global must be true or false")
    out["promote_to_global"] = bool(out["promote_to_global"])
    if out["supersedes"] is not None:
        _event_id(out["supersedes"], "supersedes")
    if out["edited_at"] is not None:
        out["edited_at"] = _time(out["edited_at"], "edited_at").isoformat()
    if len(store.encode(out)) > MAX_RECORD_BYTES:
        raise AAError(f"event is larger than {MAX_RECORD_BYTES} bytes")
    return out


def _check_vocabulary(record: dict) -> dict:
    """For new writes only: canonical fingerprint values from the structural_fp vocabulary."""
    if record["fingerprint"] is not None:
        record["fingerprint"] = structural_fp.normalize(record["fingerprint"])
    return record


# --- reading ----------------------------------------------------------------

def _load() -> list[tuple[bytes, dict | None]]:
    """(raw line, record) pairs; record is None for a corrupt line."""
    rows = []
    for line in store.read_lines(paths.ledger_file()):
        try:
            data = json.loads(line.decode("utf-8-sig"))
            record = _normalize(data) if data.get("id") and data.get("ts") else None
        except (ValueError, AttributeError, RecursionError, AAError):
            record = None
        rows.append((line, record))
    return rows


def _live(records: list[dict]) -> list[dict]:
    # A record can only replace one of its own project.
    replaced = {(r["project"], r["supersedes"]) for r in records if r["supersedes"]}
    return [r for r in records if (r["project"], r["id"]) not in replaced]


def events(project: str | None = None, *, include_superseded: bool = False) -> list[dict]:
    """Current events, oldest first. With `project`, only that project's events."""
    records = [record for _, record in _load() if record]
    if not include_superseded:
        records = _live(records)
    if project is not None:
        wanted = paths.project_id(project)
        records = [r for r in records if r["project"] == wanted]
    return sorted(records, key=lambda r: r["ts"])


# --- writing ----------------------------------------------------------------

def _append(records: list[dict]) -> None:
    lines = [line for line, _ in _load()]
    store.write_lines(paths.ledger_file(), lines + [store.encode(r) for r in records])


def add(event: dict, *, incognito: bool = False) -> dict:
    """Validate and store one event. Incognito returns it with persisted=False and writes nothing."""
    record = _check_vocabulary(_normalize(event))
    if incognito:
        return {**record, "persisted": False}
    with store.locked():
        existing = {r["id"]: r for _, r in _load() if r}
        if record["id"] in existing:
            raise AAError(f"event id already exists: {record['id']}")
        target = existing.get(record["supersedes"])
        if record["supersedes"] and (not target or target["project"] != record["project"]):
            raise AAError("supersedes must name an event of the same project")
        _append([record])
    return {**record, "persisted": True}


def _find(records: list[dict], event_id: str, project: str | None) -> dict:
    wanted = paths.project_id(project) if project is not None else None
    for record in records:
        if record["id"] == event_id and (wanted is None or record["project"] == wanted):
            return record
    raise AAError(f"no event {event_id!r}" + (f" in project {wanted}" if wanted else ""))


def edit(event_id: str, changes: dict, *, project: str | None = None) -> dict:
    """Append a corrected copy of a current event (same original time, same project)."""
    bad = sorted(set(changes) - set(EDITABLE))
    if bad or not changes:
        raise AAError(f"editable fields are: {', '.join(EDITABLE)}")
    with store.locked():
        old = _find(_live([r for _, r in _load() if r]), event_id, project)
        new = {**old, **changes, "id": uuid.uuid4().hex, "supersedes": old["id"], "edited_at": _now()}
        if new["outcome"] in (None, "accepted") and "attribution" not in changes:
            new["attribution"] = None
        record = _normalize(new)
        if "fingerprint" in changes:
            _check_vocabulary(record)
        _append([record])
        had_genome = store.delete(paths.genome_file())
    _rebuild_if(had_genome)
    return record


def _rebuild_if(needed: bool) -> None:
    if needed:
        from . import genome  # genome reads this module

        genome.rebuild()


def _owner(line: bytes) -> str | None:
    """Best-effort project of an unreadable line."""
    try:
        value = json.loads(line.decode("utf-8-sig"))["project"]
    except (ValueError, KeyError, TypeError, RecursionError):
        found = re.search(rb'"project"\s*:\s*"([^"]*)"', line)
        value = found.group(1).decode("utf-8", errors="replace") if found else None
    return value.lower() if isinstance(value, str) else None


def forget(*, project: str | None = None, event_id: str | None = None, before: str | None = None,
           everything: bool = False) -> dict:
    """Physically delete memory, derived files and leftover temp/backup copies.

    Selectors combine with AND. `project` alone also removes its preferences and project memory.
    `event_id` removes the whole edit chain. Unreadable lines (corrupt or written by a newer
    version) are kept unless `everything` or their whole project is forgotten.
    """
    wanted = paths.project_id(project) if project is not None else None
    cutoff = _time(before, "before") if before is not None else None
    if not everything and wanted is None and event_id is None and cutoff is None:
        raise AAError("choose what to forget: --project, --event, --before or --all", EXIT_USAGE)
    whole_project = wanted is not None and event_id is None and cutoff is None
    with store.locked():
        rows = _load()
        records = [r for _, r in rows if r]
        chain: set[str] = set()
        if event_id is not None and not everything:
            start = _find(records, event_id, wanted)
            chain = {start["id"]}
            size = 0
            while size != len(chain):
                size = len(chain)
                for r in (r for r in records if r["project"] == start["project"]):
                    if r["id"] in chain and r["supersedes"]:
                        chain.add(r["supersedes"])
                    if r["supersedes"] in chain:
                        chain.add(r["id"])

        def doomed(r: dict) -> bool:
            return everything or (
                (wanted is None or r["project"] == wanted)
                and (event_id is None or (r["id"] in chain and r["project"] == start["project"]))
                and (cutoff is None or _time(r["ts"]) < cutoff)
            )

        kept, removed, corrupt_removed, corrupt_kept = [], 0, 0, 0
        for line, r in rows:
            if r:
                if doomed(r):
                    removed += 1
                    continue
            elif everything or (whole_project and _owner(line) == wanted):
                corrupt_removed += 1
                continue
            else:
                corrupt_kept += 1
            kept.append(line)
        had_genome = store.delete(paths.genome_file())
        leftovers = store.purge_leftovers()
        if everything:
            store.delete(paths.ledger_file())
            store.delete(paths.preferences_file())
            for path in paths.projects_dir().glob("*.json"):
                store.delete(path)
        else:
            if paths.ledger_file().exists():
                store.write_lines(paths.ledger_file(), kept)
            if whole_project:
                store.delete(paths.project_file(wanted))
    _rebuild_if(had_genome and not everything)
    return {"events_removed": removed, "corrupt_lines_removed": corrupt_removed,
            "corrupt_lines_kept": corrupt_kept, "leftover_files_removed": leftovers}


# --- preferences and project memory ----------------------------------------

def _rule_value(value):
    if isinstance(value, str):
        return _text(value, "value", 500)
    if isinstance(value, (bool, int, float)):
        store.encode(value)
        return value
    raise AAError("preference value must be a string, number or boolean")


def _rules(data: dict) -> dict:
    rules = data.get("preferences", {})
    if not isinstance(rules, dict):
        raise AAError("corrupt preferences: not an object", EXIT_IO)
    return rules


def _scope_file(project: str | None) -> Path:
    return paths.project_file(project) if project is not None else paths.preferences_file()


def preferences(project: str | None = None) -> dict:
    """Explicit rules only, never inferred, never decayed. Project rules override global ones."""
    rules = dict(_rules(store.read_json(paths.preferences_file(), {})))
    if project is not None:
        rules.update(_rules(store.read_json(paths.project_file(project), {})))
    return rules


def set_preference(key: str, value, *, project: str | None = None) -> None:
    """Set one explicit rule; `value=None` removes it."""
    if not _text(key, "key", 100).strip():
        raise AAError("preference key is empty")
    if value is not None:
        value = _rule_value(value)
    path = _scope_file(project)
    with store.locked():
        data = store.read_json(path, {})
        rules = _rules(data)
        if value is None:
            rules.pop(key, None)
        else:
            rules[key] = value
        store.write_json(path, {**data, "version": 1, "preferences": rules})


def project_data(project: str) -> dict:
    return store.read_json(paths.project_file(project), {})


def close_project(project: str, *, when: datetime | None = None) -> str:
    """Mark a project closed; its memory then decays quickly."""
    path = paths.project_file(project)
    stamp = (when or datetime.now(timezone.utc)).isoformat()
    with store.locked():
        store.write_json(path, {**store.read_json(path, {}), "version": 1, "closed_at": stamp})
    return stamp


def project_ids() -> list[str]:
    files = sorted(p.stem for p in paths.projects_dir().glob("*.json"))
    return sorted({*files, *(r["project"] for r in events() if r["project"])})


def overview(project: str | None = None) -> dict:
    rows = _load()
    live = _live([r for _, r in rows if r])
    ids = [paths.project_id(project)] if project is not None else project_ids()
    result = {
        "state_dir": str(paths.state_dir()),
        "events": sum(1 for r in live if project is None or r["project"] == ids[0]),
        "preferences": preferences(project),
        "projects": {},
    }
    if project is None:
        result["corrupt_lines"] = sum(1 for _, r in rows if not r)
    for pid in ids:
        data = project_data(pid)
        result["projects"][pid] = {
            "events": sum(1 for r in live if r["project"] == pid),
            "preferences": _rules(data),
            "closed_at": data.get("closed_at"),
        }
    return result


# --- export / import --------------------------------------------------------

def export_bundle(project: str | None = None) -> dict:
    ids = [paths.project_id(project)] if project is not None else project_ids()
    projects = {pid: project_data(pid) for pid in ids}
    return {
        "format": BUNDLE_FORMAT,
        "version": BUNDLE_VERSION,
        "exported_at": _now(),
        "preferences": preferences() if project is None else {},
        "projects": {pid: data for pid, data in projects.items() if data},
        "events": events(project, include_superseded=True),
    }


def _check_rules(rules) -> dict:
    if not isinstance(rules, dict):
        raise AAError("bundle preferences must be an object")
    return {_text(k, "key", 100): _rule_value(v) for k, v in rules.items()}


def import_bundle(bundle, *, project: str | None = None) -> dict:
    """Merge a bundle. Everything is validated before anything is written; existing data wins."""
    if not isinstance(bundle, dict) or bundle.get("format") != BUNDLE_FORMAT \
            or bundle.get("version") != BUNDLE_VERSION:
        raise AAError(f"not an {BUNDLE_FORMAT} v{BUNDLE_VERSION} bundle")
    raw_events, raw_projects = bundle.get("events", []), bundle.get("projects", {})
    if not isinstance(raw_events, list) or not isinstance(raw_projects, dict):
        raise AAError("bundle events must be a list and projects an object")
    records = [_check_vocabulary(_normalize(e)) for e in raw_events]
    rules = _check_rules(bundle.get("preferences", {}))
    projects = {}
    for pid, data in raw_projects.items():
        if not isinstance(data, dict):
            raise AAError("bundle project entry must be an object")
        entry = {"preferences": _check_rules(data.get("preferences", {}))}
        if data.get("closed_at") is not None:
            entry["closed_at"] = _time(data["closed_at"], "closed_at").isoformat()
        projects[paths.project_id(pid)] = entry
    if project is not None:
        wanted = paths.project_id(project)
        records = [r for r in records if r["project"] == wanted]
        projects = {k: v for k, v in projects.items() if k == wanted}
        rules = {}
    with store.locked():
        owners = {r["id"]: r["project"] for _, r in _load() if r}
        fresh = []
        for record in records:
            if record["id"] not in owners:
                owners[record["id"]] = record["project"]
                fresh.append(record)
        for record in fresh:
            target = record["supersedes"]
            if target and (target not in owners or owners[target] != record["project"]):
                raise AAError("supersedes must name an event of the same project")
        updates = []
        for path, new in [(paths.preferences_file(), {"preferences": rules})] + [
            (paths.project_file(pid), data) for pid, data in projects.items()
        ]:
            current = store.read_json(path, {})
            merged = {**new, **current, "version": 1, "preferences": {**new["preferences"], **_rules(current)}}
            if new["preferences"] or "closed_at" in new:
                updates.append((path, merged))
        if fresh:
            _append(fresh)
        for path, merged in updates:
            store.write_json(path, merged)
    return {"events_added": len(fresh), "events_skipped": len(records) - len(fresh)}


def import_v1(source, *, project: str | None = None) -> dict:
    """Import antialgorithm v1 history.jsonl (read only). No outcome is inferred."""
    path = Path(source).expanduser()
    try:
        if path.stat().st_size > MAX_INPUT_BYTES:
            raise AAError("history file is too large")
        data = path.read_bytes()
    except OSError as exc:
        raise AAError(f"cannot read {path}: {exc.strerror or exc}", EXIT_IO) from exc
    text = data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    records, skipped, repeats = [], 0, {}
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
            if row["type"] == "seed" and isinstance(row["seed"], dict):
                summary = f"v1 seed ({row.get('kind', 'unknown')})"[:2000]
                surface = {"kind": row.get("kind"), "seed": row["seed"]}
            elif row["type"] == "move" and isinstance(row["move"], str):
                summary, surface = row["move"][:2000], None
            else:
                raise ValueError("unknown row")
            repeats[line] = repeats.get(line, 0) + 1
            digest = hashlib.sha256(f"{project}\n{repeats[line]}\n{line}".encode("utf-8")).hexdigest()
            records.append(_normalize({
                "id": f"v1-{digest[:32]}", "ts": row["date"], "project": project,
                "summary": summary, "surface": surface, "source": "antialgorithm-v1",
            }))
        except (ValueError, KeyError, TypeError, RecursionError, AAError):
            skipped += 1
    with store.locked():
        seen = {r["id"] for _, r in _load() if r}
        fresh = [r for r in records if r["id"] not in seen]
        if fresh:
            _append(fresh)
    return {"events_added": len(fresh), "events_skipped": len(records) - len(fresh), "skipped_lines": skipped}


# --- CLI --------------------------------------------------------------------

def _read_input(path: str):
    file = Path(path).expanduser()
    try:
        if file.stat().st_size > MAX_INPUT_BYTES:
            raise AAError("input file is too large")
        return json.loads(file.read_bytes().decode("utf-8-sig"))
    except OSError as exc:
        raise AAError(f"cannot read {file}: {exc.strerror or exc}", EXIT_IO) from exc
    except (ValueError, RecursionError) as exc:
        raise AAError(f"not valid UTF-8 JSON: {file}") from exc


def _writable(args) -> None:
    if args.incognito:
        raise AAError("incognito writes nothing; run this command without --incognito", EXIT_USAGE)


def _event_args(args) -> dict:
    values = {
        "outcome": args.outcome, "attribution": args.attribution, "summary": args.summary,
        "surface": args.surface, "context": args.context, "promote_to_global": args.promote or None,
        "fingerprint": _read_input(args.fp_json) if args.fp_json else None,
    }
    return {k: v for k, v in values.items() if v is not None}


def _cmd_add(args) -> dict:
    record = add({**_event_args(args), "project": args.project}, incognito=args.incognito)
    result = {"event": record}
    if args.incognito:
        result["warnings"] = ["incognito: event was not saved"]
    return result


def _cmd_inspect(args) -> dict:
    found = events(args.project, include_superseded=args.all)
    return {"count": len(found), "events": found}


def _cmd_overview(args) -> dict:
    return overview(args.project)


def _cmd_edit(args) -> dict:
    _writable(args)
    return {"event": edit(args.event, _event_args(args), project=args.project)}


def _cmd_forget(args) -> dict:
    _writable(args)
    result = forget(project=args.project, event_id=args.event, before=args.before, everything=args.all)
    if result["corrupt_lines_kept"]:
        result["warnings"] = [f"{result['corrupt_lines_kept']} unreadable lines were kept; forget --all removes them"]
    return result


def _cmd_prefer(args) -> dict:
    if args.value is None and not args.unset:
        if args.key is not None:
            raise AAError("give --value or --unset", EXIT_USAGE)
        return {"preferences": preferences(args.project)}
    _writable(args)
    if args.key is None:
        raise AAError("give --key", EXIT_USAGE)
    set_preference(args.key, None if args.unset else args.value, project=args.project)
    return {"preferences": preferences(args.project)}


def _cmd_export(args) -> dict:
    bundle = export_bundle(args.project)
    if not args.out:
        return bundle
    _writable(args)
    target = Path(args.out).expanduser()
    if target.exists() and not args.force:
        raise AAError(f"{target} exists; use --force to overwrite", EXIT_IO)
    store.atomic_write(target.absolute(), store.encode(bundle) + b"\n")
    return {"written": str(target.absolute()), "events": len(bundle["events"])}


def _cmd_import(args) -> dict:
    _writable(args)
    return import_bundle(_read_input(args.file), project=args.project)


def _cmd_import_v1(args) -> dict:
    _writable(args)
    result = import_v1(args.file, project=args.project)
    if result["skipped_lines"]:
        result["warnings"] = [f"{result['skipped_lines']} unreadable lines were skipped"]
    return result


def _cmd_close(args) -> dict:
    _writable(args)
    if args.project is None:
        raise AAError("give --project", EXIT_USAGE)
    return {"closed_at": close_project(args.project)}


def register(subparsers, common) -> None:
    def leaf(group, name, handler, help_text):
        parser = group.add_parser(name, parents=[common], help=help_text)
        parser.set_defaults(handler=handler)
        return parser

    def event_options(parser):
        parser.add_argument("--fp-json", metavar="FILE", help="structural fingerprint as JSON")
        parser.add_argument("--outcome", choices=OUTCOMES)
        parser.add_argument("--attribution", choices=ATTRIBUTIONS)
        parser.add_argument("--summary")
        parser.add_argument("--surface")
        parser.add_argument("--context", help="domain such as editorial or fintech")
        parser.add_argument("--promote", action="store_true", help="count this project event globally")

    for command in ("ledger", "memory"):
        group = subparsers.add_parser(command, help=f"creative {command}").add_subparsers(
            dest=f"{command}_command", required=True)
        if command == "ledger":
            event_options(leaf(group, "add", _cmd_add, "record a decision"))
            leaf(group, "inspect", _cmd_inspect, "list events").add_argument(
                "--all", action="store_true", help="include superseded records")
        else:
            leaf(group, "inspect", _cmd_overview, "what is stored, and where")
            edit_parser = leaf(group, "edit", _cmd_edit, "correct an event")
            edit_parser.add_argument("--event", required=True)
            event_options(edit_parser)
            prefer = leaf(group, "prefer", _cmd_prefer, "explicit preferences")
            prefer.add_argument("--key")
            value = prefer.add_mutually_exclusive_group()
            value.add_argument("--value")
            value.add_argument("--unset", action="store_true")
            leaf(group, "import-v1", _cmd_import_v1, "import v1 history.jsonl").add_argument("file")
            leaf(group, "close-project", _cmd_close, "start fast decay for a finished project")
        forget_parser = leaf(group, "forget", _cmd_forget, "physically delete memory")
        forget_parser.add_argument("--event")
        forget_parser.add_argument("--before", metavar="DATE")
        forget_parser.add_argument("--all", action="store_true")
        export = leaf(group, "export", _cmd_export, "portable JSON bundle")
        export.add_argument("--out", metavar="FILE")
        export.add_argument("--force", action="store_true")
        leaf(group, "import", _cmd_import, "merge a bundle").add_argument("file")
