"""Creative genome: affinities derived from the ledger. Rebuildable, never a source of truth."""

from __future__ import annotations

import math
import random
from datetime import datetime, timedelta, timezone

from . import ledger, paths, store
from .schema import EXIT_USAGE, FINGERPRINT_FIELDS, AAError

HALF_LIFE_DAYS = (90.0, 180.0)  # circumstantial, stable
CLOSED_PROJECT_HALF_LIFE_DAYS = 14.0
EPSILON = 0.25
COOLDOWN_DAYS = 21
STABLE_COUNT, STABLE_SPAN_DAYS = 3, 30
PROJECTS_FOR_GLOBAL = 3


def _number(value, name: str, low: float, high: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise AAError(f"{name} must be a number") from exc
    if not (math.isfinite(number) and low <= number <= high):
        raise AAError(f"{name} must be between {low} and {high}")
    return number


def _half_lives(override) -> tuple[float, float]:
    rules = ledger.preferences()
    pair = override or (
        rules.get("genome.half_life_circumstantial_days", HALF_LIFE_DAYS[0]),
        rules.get("genome.half_life_stable_days", HALF_LIFE_DAYS[1]),
    )
    return tuple(_number(v, "half life", 0.01, 36500) for v in pair)


def _signal(event: dict):
    """(sign, counts globally) or None when the event is not evidence about taste.

    sign 0 means saturation: a cooldown, not a dislike.
    """
    outcome, why = event["outcome"], event["attribution"]
    if outcome is None or why == "execution_error":
        return None
    if why == "saturation":
        return 0.0, True
    if why == "global_dislike":
        return -1.0, True
    if outcome == "accepted":
        return 1.0, True
    if outcome == "edited":
        return 0.5, why != "context_mismatch"
    if why == "context_mismatch":
        return -1.0, False
    if outcome == "rejected":
        return -1.0, not (event["context"] or event["project"])
    return None  # abandoned without a reason


def _affinity(field, value, items, project, now, half_lives, closed) -> dict | None:
    signed = [(e, s) for e, s in items if s[0] != 0]
    times = [ledger._time(e["ts"]) for e, _ in signed]
    stable = len(signed) >= STABLE_COUNT and (max(times) - min(times)).days >= STABLE_SPAN_DAYS
    half_life = half_lives[1] if stable else half_lives[0]
    total = weighted = mass = 0.0
    contexts: dict[str, list[float]] = {}
    for (event, (sign, is_global)), when in zip(signed, times):
        weight = 0.5 ** (max(0.0, (now - when).total_seconds() / 86400) / half_life)
        if event["project"] in closed:
            age = max(0.0, (now - closed[event["project"]]).total_seconds() / 86400)
            weight *= 0.5 ** (age / CLOSED_PROJECT_HALF_LIFE_DAYS)
        mass += weight
        if is_global:
            total += weight
            weighted += sign * weight
        # Another project's context labels never show up, even when its evidence counts.
        if event["project"] in (None, project) or event["promote_to_global"]:
            bucket = contexts.setdefault(event["context"] or "general", [0.0, 0.0])
            bucket[0] += weight
            bucket[1] += sign * weight
    until = max((ledger._time(e["ts"]) + timedelta(days=COOLDOWN_DAYS) for e, s in items if s[0] == 0),
                default=None)
    until = until if until and until > now else None
    if not signed and not until:
        return None
    scores = {name: round(s / (w + 1), 4) for name, (w, s) in contexts.items() if w}
    return {
        "field": field,
        "value": value,
        "score": round(weighted / (total + 1), 4),
        "confidence": round(mass / (mass + 2), 4),
        "positive_contexts": {k: v for k, v in scores.items() if v > 0},
        "negative_contexts": {k: v for k, v in scores.items() if v < 0},
        "evidence_count": len(signed),
        "evidence_projects": len({e["project"] for e, _ in signed if e["project"]}),
        "half_life_days": half_life,
        "stability": "stable" if stable else "circumstantial",
        "cooldown_until": until.isoformat() if until else None,
    }


def build(project: str | None = None, *, now: datetime | None = None, half_life=None) -> dict:
    """Derive affinities in memory. Writes nothing.

    Global view: global events, promoted events, explicit global dislikes, and values seen in
    at least three projects. A project view adds only that project's own events.
    """
    project = paths.project_id(project) if project is not None else None
    now = now or datetime.now(timezone.utc)
    half_lives = _half_lives(half_life)
    groups: dict[tuple[str, str], list] = {}
    for event in ledger.events():
        signal = _signal(event)
        if event["fingerprint"] and signal:
            for field in FINGERPRINT_FIELDS:
                groups.setdefault((field, event["fingerprint"][field]), []).append((event, signal))
    closed = {}
    if project is not None:
        stamp = ledger.project_data(project).get("closed_at")
        if stamp:
            closed[project] = ledger._time(stamp, "closed_at")
    affinities = []
    for (field, value), items in sorted(groups.items()):
        widespread = len({e["project"] for e, s in items if e["project"] and s[0] != 0}) >= PROJECTS_FOR_GLOBAL
        visible = [
            (e, s) for e, s in items
            if widespread or e["project"] in (None, project) or e["promote_to_global"]
            or e["attribution"] == "global_dislike"
        ]
        if visible:
            entry = _affinity(field, value, visible, project, now, half_lives, closed)
            if entry:
                affinities.append(entry)
    return {"built_at": now.isoformat(), "project": project, "affinities": affinities}


def rebuild(*, half_life=None) -> dict:
    """Write genome.json: the global view plus one isolated view per project."""
    now = datetime.now(timezone.utc)
    with store.locked():
        snapshot = {
            "version": 1,
            "built_at": now.isoformat(),
            "global": build(now=now, half_life=half_life)["affinities"],
            "projects": {
                pid: build(pid, now=now, half_life=half_life)["affinities"] for pid in ledger.project_ids()
            },
        }
        store.write_json(paths.genome_file(), snapshot)
    return snapshot


def _find(view: dict, field: str, value: str) -> dict | None:
    return next((a for a in view["affinities"] if a["field"] == field and a["value"] == value), None)


def score(view: dict, field: str, value: str, context: str | None = None) -> float:
    """Contextual score when there is evidence for that context, else the global one, else 0."""
    entry = _find(view, field, value)
    if not entry:
        return 0.0
    for bucket in ("positive_contexts", "negative_contexts"):
        if context in entry[bucket]:
            return entry[bucket][context]
    return entry["score"]


def _listed(rules: dict, key: str) -> list[str]:
    return [item.strip() for item in str(rules.get(key, "")).split(",") if item.strip()]


def suggest(field: str, values: list[str], *, project: str | None = None, context: str | None = None,
            n: int = 3, epsilon: float | None = None, seed: int | None = None,
            now: datetime | None = None) -> dict:
    """Pick up to n values: liked ones, plus ceil(epsilon*n) slots outside known taste.

    Explicit avoid.<field> / prefer.<field> preferences beat anything derived.
    """
    if field not in FINGERPRINT_FIELDS:
        raise AAError(f"field must be one of: {', '.join(FINGERPRINT_FIELDS)}")
    rules = ledger.preferences(project)
    epsilon = _number(rules.get("genome.epsilon", EPSILON) if epsilon is None else epsilon, "epsilon", 0, 1)
    if not isinstance(n, int) or not 1 <= n <= 100:
        raise AAError("n must be between 1 and 100")
    view = build(project, now=now)
    avoid, prefer = set(_listed(rules, f"avoid.{field}")), _listed(rules, f"prefer.{field}")
    liked, unknown = [], []
    for value in dict.fromkeys(values):
        if value in avoid:
            continue
        entry = _find(view, field, value)
        if value in prefer:
            liked.append((math.inf, value))
        elif entry and entry["cooldown_until"]:
            continue
        elif (rank := score(view, field, value, context)) > 0:
            liked.append((rank * entry["confidence"], value))
        elif rank == 0:
            unknown.append(value)
    random.Random(seed).shuffle(unknown)
    explore = min(math.ceil(epsilon * n), len(unknown))
    picks = [{"value": v, "mode": "exploit"}
             for _, v in sorted(liked, key=lambda x: (-x[0], x[1]))[: n - explore]]
    picks += [{"value": v, "mode": "exploration"} for v in unknown[:explore]]
    picks += [{"value": v, "mode": "neutral"} for v in unknown[explore : explore + n - len(picks)]]
    result = {"field": field, "epsilon": epsilon, "suggestions": picks}
    if epsilon and not explore:
        result["warnings"] = ["no unexplored values left; no exploration slot"]
    return result


# --- CLI --------------------------------------------------------------------

def _cmd_build(args) -> dict:
    if args.incognito:
        return {**build(args.project, half_life=args.half_life), "persisted": False,
                "warnings": ["incognito: genome.json was not written"]}
    snapshot = rebuild(half_life=args.half_life)
    affinities = snapshot["projects"].get(paths.project_id(args.project), snapshot["global"]) \
        if args.project is not None else snapshot["global"]
    return {"built_at": snapshot["built_at"], "affinities": affinities, "persisted": True,
            "path": str(paths.genome_file())}


def _cmd_inspect(args) -> dict:
    return build(args.project)


def _cmd_suggest(args) -> dict:
    if not args.values:
        raise AAError("give --values a,b,c", EXIT_USAGE)
    values = [v.strip() for v in args.values.split(",") if v.strip()]
    return suggest(args.field, values, project=args.project, context=args.context, n=args.n,
                   epsilon=args.epsilon, seed=args.seed)


def register(subparsers, common) -> None:
    group = subparsers.add_parser("genome", help="derived creative preferences").add_subparsers(
        dest="genome_command", required=True)
    build_parser = group.add_parser("build", parents=[common], help="recompute genome.json")
    build_parser.add_argument("--half-life", nargs=2, type=float, metavar=("CIRCUMSTANTIAL", "STABLE"))
    build_parser.set_defaults(handler=_cmd_build)
    group.add_parser("inspect", parents=[common], help="show affinities").set_defaults(handler=_cmd_inspect)
    suggest_parser = group.add_parser("suggest", parents=[common], help="preference-aware picks")
    suggest_parser.add_argument("--field", required=True, choices=FINGERPRINT_FIELDS)
    suggest_parser.add_argument("--values", required=True, help="comma-separated candidates")
    suggest_parser.add_argument("--context")
    suggest_parser.add_argument("--n", type=int, default=3)
    suggest_parser.add_argument("--epsilon", type=float)
    suggest_parser.add_argument("--seed", type=int)
    suggest_parser.set_defaults(handler=_cmd_suggest)
