"""Creative signature evolution: what antialgorithm itself keeps producing.

Read-only analysis of ledger events. It never edits rules or preferences.
"""

from __future__ import annotations

from collections import Counter

from . import novelty
from . import structural_fp as sfp
from .schema import FINGERPRINT_FIELDS, AAError

MIN_EVENTS = 5
MIN_DRIFT_EVENTS = 10
_BLANK = (sfp.UNKNOWN, sfp.OTHER)


def _distribution(fps: list[dict], field: str) -> dict[str, float]:
    counts = Counter(fp[field] for fp in fps if fp[field] not in _BLANK)
    total = sum(counts.values())
    return {v: n / total for v, n in counts.most_common()} if total else {}


def _variation(a: dict, b: dict) -> float:
    """Total variation distance between two distributions (0 identical, 1 disjoint)."""
    return round(sum(abs(a.get(k, 0) - b.get(k, 0)) for k in set(a) | set(b)) / 2, 3)


def analyze(events: list[dict], project: str | None = None, window: int | None = None,
            dominant_share: float = 0.4) -> dict:
    if not isinstance(events, list):
        raise AAError("events must be a list")
    if window is not None and window < 1:
        raise AAError("window must be a positive integer")
    rows, skipped = [], 0
    for event in events:
        if not isinstance(event, dict):
            skipped += 1
            continue
        if project is not None and event.get("project") != project:
            continue
        try:
            if not event.get("fingerprint"):
                raise AAError("no fingerprint")
            rows.append((str(event.get("ts") or ""), sfp.normalize(event["fingerprint"])))
        except AAError:
            skipped += 1
    rows.sort(key=lambda row: row[0])
    if window:
        rows = rows[-window:]
    fps = [fp for _, fp in rows]
    enough = len(fps) >= MIN_EVENTS

    distributions = {f: _distribution(fps, f) for f in FINGERPRINT_FIELDS}
    dominant = {
        f: {v: round(s, 2) for v, s in d.items() if s >= dominant_share}
        for f, d in distributions.items()
    } if enough else {}
    combos = Counter(tuple(fp[f] for f in FINGERPRINT_FIELDS) for fp in fps
                     if sum(fp[f] not in _BLANK for f in FINGERPRINT_FIELDS) >= 3)
    repeated = [{"fingerprint": dict(zip(FINGERPRINT_FIELDS, c)), "count": n}
                for c, n in combos.most_common() if n >= 2]
    unexplored = {f: [v for v in sfp.VOCABULARY[f] if v not in distributions[f]] for f in FINGERPRINT_FIELDS}

    drift = None
    if len(fps) >= MIN_DRIFT_EVENTS:
        half = len(fps) // 2
        drift = {f: _variation(_distribution(fps[:half], f), _distribution(fps[half:], f))
                 for f in FINGERPRINT_FIELDS}

    uncertainty = []
    if not enough:
        uncertainty.append(f"{len(fps)} events: below {MIN_EVENTS}, no habit is called dominant")
    if drift is None:
        uncertainty.append(f"drift needs {MIN_DRIFT_EVENTS} events")
    else:
        uncertainty.append("drift compares two halves; small samples move it by chance")
    if skipped:
        uncertainty.append(f"{skipped} events had no usable fingerprint and were left out")
    return {
        "events_used": len(fps),
        "events_skipped": skipped,
        "distribution": {f: {v: round(s, 2) for v, s in d.items()} for f, d in distributions.items()},
        "dominant": {f: v for f, v in dominant.items() if v},
        "repeated_signatures": repeated,
        "unexplored": unexplored,
        "drift": drift,
        "uncertainty": uncertainty,
        "note": "Describes habits, not quality. Unexplored values are options to consider, not obligations.",
    }


def _cmd_signature(args) -> dict:
    warnings: list[str] = []
    if args.events_json:
        events = novelty.read_json(args.events_json)
    else:
        events, warnings = novelty.ledger_events(args.project)
    report = analyze(events, project=args.project, window=args.window)
    if warnings:
        report["warnings"], report["degraded"] = warnings, True
    return report


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("signature", parents=[common], help="habits of past outputs")
    parser.add_argument("--events-json", metavar="FILE", help="analyse this list instead of the ledger")
    parser.add_argument("--window", type=int, metavar="N", help="only the latest N events")
    parser.set_defaults(handler=_cmd_signature)
