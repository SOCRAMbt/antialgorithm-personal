"""Novelty radar, repetition/isomorphism detection and meta-cliche detector (verifier only).

Everything here reports signals with their uncertainty. None of it measures
creativity, originality or quality. Generation code must not import this module;
the only output fit to send back to a generator is ``generator_feedback``.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from . import structural_fp as sfp
from .schema import EXIT_IO, FINGERPRINT_FIELDS, AAError

RULES_PATH = Path(__file__).resolve().parents[2] / "data" / "meta_cliche_rules.json"
DISCLAIMER = (
    "Similarity signals over declared structure and wording. Not a measure of creativity, "
    "originality or quality; a distinct result can still be a bad one."
)
MIN_EDGES = 2
MIN_CONTAINED = 3
_STRUCTURAL = ("surface_disguise", "near_duplicate")


# --- candidates -------------------------------------------------------------

def prepare(item, index: int = 0) -> dict:
    """Normalise a candidate or ledger event: id, text, fingerprint, relations."""
    if not isinstance(item, dict):
        raise AAError("each candidate must be an object")
    text = " ".join(str(item.get(k) or "") for k in ("surface", "summary", "text"))
    fp = item.get("fingerprint")
    return {
        "id": str(item.get("id") or f"candidate-{index + 1}"),
        "text": text.strip(),
        "fingerprint": sfp.normalize(fp) if fp else dict.fromkeys(FINGERPRINT_FIELDS, sfp.UNKNOWN),
        "relations": sfp.parse_relations(item.get("relations")),
    }


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"\w+", sfp.fold(text)) if len(t) > 2}


def _jaccard(a: Counter, b: Counter) -> float:
    union = sum((a | b).values())
    return sum((a & b).values()) / union if union else 0.0


def _contained(a: list, b: list) -> bool:
    """True when the smaller relation graph sits whole inside the larger one."""
    from .creative_collision import MAX_NODES, best_mapping

    small, large = sorted((a, b), key=len)
    if len(small) < MIN_CONTAINED or any(len({n for s, _, o in g for n in (s, o)}) > MAX_NODES for g in (small, large)):
        return False
    return best_mapping(small, large)["matched"] == len(small)


def compare(a: dict, b: dict) -> dict:
    """Compare two prepared (or raw) candidates on structure and, separately, on wording."""
    a = a if "text" in a and "relations" in a and "fingerprint" in a else prepare(a)
    b = b if "text" in b and "relations" in b and "fingerprint" in b else prepare(b, 1)
    blank = (sfp.UNKNOWN, sfp.OTHER)
    comparable = [f for f in FINGERPRINT_FIELDS
                  if a["fingerprint"][f] not in blank and b["fingerprint"][f] not in blank]
    shared = [f for f in comparable if a["fingerprint"][f] == b["fingerprint"][f]]

    relation_similarity, isomorphic, contained = None, False, False
    if len(a["relations"]) >= MIN_EDGES and len(b["relations"]) >= MIN_EDGES:
        sig_a, sig_b = sfp.graph_signature(a["relations"]), sfp.graph_signature(b["relations"])
        relation_similarity, isomorphic = round(_jaccard(sig_a, sig_b), 3), sig_a == sig_b
        contained = not isomorphic and _contained(a["relations"], b["relations"])

    words_a, words_b = _tokens(a["text"]), _tokens(b["text"])
    union = words_a | words_b
    surface = round(len(words_a & words_b) / len(union), 3) if union else None

    labels_match = len(comparable) >= 3 and len(shared) >= 3
    same_structure = isomorphic or contained or (labels_match and (relation_similarity is None or relation_similarity >= 0.5))
    uncertainty = []
    if contained:
        uncertainty.append("one relation graph contains the other: added parts may or may not matter")
    if relation_similarity is None:
        uncertainty.append("labels_only: no relation graph on both sides")
    if len(comparable) < 3:
        uncertainty.append(f"only {len(comparable)} comparable fingerprint fields")
    if labels_match and not contained and relation_similarity is not None and relation_similarity < 0.5:
        uncertainty.append("labels match but relation graphs differ: review by hand")
    if isomorphic and len(comparable) >= 3 and not shared:
        uncertainty.append("relation graphs match but no label does: review by hand")

    if same_structure:
        verdict = "near_duplicate" if surface is not None and surface >= 0.6 else "surface_disguise"
    elif len(comparable) < 3 and relation_similarity is None:
        verdict = "insufficient_evidence"
    elif len(shared) >= 2 or (relation_similarity or 0) >= 0.5:
        verdict = "partial_overlap"
    else:
        verdict = "distinct_on_measured_features"
    return {
        "verdict": verdict,
        "shared_fields": shared,
        "comparable_fields": len(comparable),
        "relation_similarity": relation_similarity,
        "isomorphic_relations": isomorphic,
        "contained_relations": contained,
        "ambiguous": labels_match and not same_structure,
        "surface_overlap": surface,
        "uncertainty": uncertainty,
    }


def clusters(candidates: list[dict]) -> list[list[str]]:
    """Group candidates that share a structure (connected components)."""
    items = [prepare(c, i) for i, c in enumerate(candidates)]
    parent = list(range(len(items)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if compare(items[i], items[j])["verdict"] in _STRUCTURAL:
                parent[find(j)] = find(i)
    groups: dict[int, list[str]] = {}
    for i, item in enumerate(items):
        groups.setdefault(find(i), []).append(item["id"])
    return list(groups.values())


# --- meta-cliche detector (verifier only) -----------------------------------

def load_rules(path: Path | str | None = None) -> list[dict]:
    path = Path(path) if path else RULES_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise AAError(f"meta-cliche rules unavailable: {exc}", EXIT_IO) from exc
    except ValueError as exc:
        raise AAError(f"meta-cliche rules are not valid JSON: {exc}") from exc
    rules = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rules, list):
        raise AAError("meta-cliche rules must be an object with a 'rules' list")
    return rules


def detect_cliches(candidate: dict, rules: list[dict] | None = None, domain: str | None = None) -> list[dict]:
    """Rules that match a candidate. Every condition a rule declares must hold."""
    rules = load_rules() if rules is None else rules
    item = prepare(candidate)
    folded = sfp.fold(item["text"])
    guess = sfp.infer(item["text"])
    findings = []
    for rule in rules:
        if rule.get("domains") and domain and domain not in rule["domains"]:
            continue
        wanted = rule.get("fingerprint") or {}
        groups = rule.get("term_groups") or []
        if not wanted and not groups:
            continue
        basis = []
        if wanted:
            declared = all(item["fingerprint"].get(f) in values for f, values in wanted.items())
            inferred = all(guess.get(f) in values for f, values in wanted.items())
            if not (declared or inferred):
                continue
            basis.append("declared_structure" if declared else "guessed_from_wording")
        matched = []
        for group in groups:
            hits = [t for t in group if sfp.contains_term(folded, t)]
            if not hits:
                break
            matched.extend(hits)
        if groups:
            if len(matched) < len(groups) or len(matched) < rule.get("min_terms", 1):
                continue
            basis.append("wording")
        findings.append({
            "rule": rule["id"],
            "level": rule["level"],
            "basis": basis,
            "evidence": matched,
            "change_axes": rule.get("change_axes") or list(wanted) or ["composition_or_arc"],
        })
    return findings


def habits(history: list[dict], min_events: int = 5, share: float = 0.4) -> dict:
    """Fingerprint values the tool itself keeps returning to."""
    counts = {f: Counter() for f in FINGERPRINT_FIELDS}
    for item in history:
        for field in FINGERPRINT_FIELDS:
            value = item["fingerprint"][field]
            if value not in (sfp.UNKNOWN, sfp.OTHER):
                counts[field][value] += 1
    out = {}
    for field, counter in counts.items():
        total = sum(counter.values())
        if total >= min_events:
            out[field] = {v: round(n / total, 2) for v, n in counter.items() if n / total >= share}
    return {f: v for f, v in out.items() if v}


def _history_items(history) -> tuple[list[dict], int]:
    items, skipped = [], 0
    for index, event in enumerate(history or []):
        try:
            item = prepare(event, index)
        except AAError:
            skipped += 1
            continue
        items.append(item)
    return items, skipped


def radar(candidates: list[dict], history: list[dict] | None = None, *, default: dict | None = None,
          rules: list[dict] | None = None, domain: str | None = None, conventional_ok: bool = False) -> dict:
    """Signals per candidate against the category default, the batch, history and tool habits."""
    if not candidates:
        raise AAError("no candidates to check")
    rules = load_rules() if rules is None else rules
    items = [prepare(c, i) for i, c in enumerate(candidates)]
    if len({i["id"] for i in items}) != len(items):
        raise AAError("candidate ids must be unique")
    past, skipped = _history_items(history)
    own_habits = habits(past)
    default_item = prepare(default) if default else None

    reports = []
    for index, (item, raw) in enumerate(zip(items, candidates)):
        uncertainty = []
        guess = sfp.infer(item["text"])
        disagreements = [f for f in FINGERPRINT_FIELDS
                         if sfp.UNKNOWN not in (guess[f], item["fingerprint"][f]) and guess[f] != item["fingerprint"][f]]
        if disagreements:
            uncertainty.append("declared values disagree with wording: " + ", ".join(disagreements))
        unlabelled = [f for f in FINGERPRINT_FIELDS if item["fingerprint"][f] in (sfp.UNKNOWN, sfp.OTHER)]
        if unlabelled:
            uncertainty.append("unclassified fields: " + ", ".join(unlabelled))
        if not item["relations"]:
            uncertainty.append("no relation graph: isomorphism not testable")
        if len(past) < 5:
            uncertainty.append(f"history has {len(past)} usable events: repetition evidence is weak")

        def repeats(others):
            found = []
            for other in others:
                result = compare(item, other)
                if result["verdict"] in _STRUCTURAL:
                    found.append({"against": other["id"], **result})
            return found

        versus_default = compare(item, default_item) if default_item else None
        batch = repeats(items[:index] + items[index + 1:])
        seen = repeats(past)
        ambiguous = [o["id"] for o in past + items[:index] + items[index + 1:] if compare(item, o)["ambiguous"]]
        used = {f: item["fingerprint"][f] for f, v in own_habits.items() if item["fingerprint"][f] in v}
        cliches = detect_cliches(raw, rules, domain)

        flags = []
        if versus_default and versus_default["verdict"] in _STRUCTURAL:
            flags.append("matches_category_default")
        if batch:
            flags.append("repeats_within_batch")
        if seen:
            flags.append("repeats_history")
        if ambiguous:
            flags.append("ambiguous_match")
            uncertainty.append("same labels, different relations as: " + ", ".join(ambiguous[:5]))
        if len(used) >= 2:
            flags.append("follows_tool_habits")
        if cliches:
            flags.append("meta_cliche")
        reports.append({
            "id": item["id"], "flags": flags, "cliches": cliches, "batch_repeats": batch,
            "history_repeats": seen, "habit_fields": used, "versus_default": versus_default,
            "uncertainty": uncertainty,
            "recommendation": ("keep: conventional answer was requested" if conventional_ok
                               else "review" if flags else "no_signal"),
        })
    groups = clusters([{**raw, "id": i["id"]} for raw, i in zip(candidates, items)])
    return {
        "candidates": reports,
        "structural_groups": groups,
        "distinct_structures": len(groups),
        "tool_habits": own_habits,
        "history_events_used": len(past),
        "history_events_skipped": skipped,
        "disclaimer": DISCLAIMER,
    }


def generator_feedback(report: dict) -> list[dict]:
    """The only verifier output safe for a generator: which axes to vary.

    No matched words, rule ids, values or names of rejected solutions, so nothing
    negative is planted in the next generation prompt.
    """
    feedback = []
    for entry in report["candidates"]:
        if entry["recommendation"] != "review":
            continue
        axes = {a for c in entry["cliches"] for a in c["change_axes"]}
        axes.update(entry["habit_fields"])
        for match in entry["batch_repeats"] + entry["history_repeats"]:
            axes.update(match["shared_fields"])
        ordered = [f for f in FINGERPRINT_FIELDS if f in axes] or ["composition_or_arc"]
        feedback.append({"id": entry["id"], "vary": ordered,
                         "also": "rewire how the parts act on each other, starting from the brief"})
    return feedback


# --- CLI --------------------------------------------------------------------

def read_json(path: str):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise AAError(f"cannot read {path}: {exc}", EXIT_IO) from exc
    except ValueError as exc:
        raise AAError(f"{path} is not valid JSON: {exc}") from exc


def ledger_events(project: str | None) -> tuple[list[dict], list[str]]:
    """History from the ledger, imported lazily; returns (events, warnings)."""
    try:
        from . import ledger
        return ledger.events(project), []
    except ImportError as exc:
        return [], [f"ledger unavailable, history not checked: {exc}"]


def _cmd_check(args) -> dict:
    payload = read_json(args.candidates_json)
    if isinstance(payload, list):
        payload = {"candidates": payload}
    if not isinstance(payload, dict) or not isinstance(payload.get("candidates"), list):
        raise AAError("expected a list of candidates or an object with 'candidates'")
    warnings: list[str] = []
    if args.history_json:
        history = read_json(args.history_json)
        if not isinstance(history, list):
            raise AAError("history file must hold a list of events")
    else:
        history, warnings = ledger_events(args.project)
    report = radar(payload["candidates"], history, default=payload.get("default"),
                   domain=payload.get("domain"), conventional_ok=args.conventional_ok)
    report["generator_feedback"] = generator_feedback(report)
    if warnings:
        report["warnings"], report["degraded"] = warnings, True
    return report


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("novelty", parents=[common], help="structural repetition and cliche signals")
    sub = parser.add_subparsers(dest="novelty_command", required=True)
    check = sub.add_parser("check", parents=[common], help="verify candidates (not for use while generating)")
    check.add_argument("--candidates-json", required=True, metavar="FILE")
    check.add_argument("--history-json", metavar="FILE", help="events to compare against instead of the ledger")
    check.add_argument("--conventional-ok", action="store_true", help="the conventional answer is wanted")
    check.set_defaults(handler=_cmd_check)
