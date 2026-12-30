"""Creative collision: transfer a mechanism between domains by its relations.

A proposal survives only if the source domain carries structure the problem does
not already state (not decoration), no decoy domain carries the same thing
(substitution test) and its limits are declared (rupture test). Surviving means
"worth a human look", not "true" or "good".
"""

from __future__ import annotations

from . import novelty
from . import structural_fp as sfp
from .schema import AAError

MAX_NODES = 8
MIN_MATCHED = 2
MIN_BREAKPOINTS = 2

# Affirmative material: safe to show a generator.
CATALOGUE: dict[str, dict] = {
    "immunology": {"mechanism": "memory of past intruders speeds the next response", "relations": [
        ["exposure", "causes", "memory"], ["memory", "enables", "fast_response"],
        ["fast_response", "blocks", "damage"]]},
    "railway_signalling": {"mechanism": "one occupant per block; entry depends on the exit ahead", "relations": [
        ["occupancy", "signals", "gate"], ["gate", "constrains", "entry"], ["entry", "causes", "occupancy"]]},
    "crop_rotation": {"mechanism": "alternating users of a resource restores what the last one depleted", "relations": [
        ["use", "causes", "depletion"], ["depletion", "constrains", "use"], ["rest", "transforms", "depletion"],
        ["schedule", "selects", "rest"]]},
    "triage": {"mechanism": "scarce attention ordered by urgency and recoverability", "relations": [
        ["assessment", "selects", "queue"], ["capacity", "constrains", "queue"], ["queue", "precedes", "treatment"],
        ["treatment", "depends_on", "capacity"]]},
    "double_entry_bookkeeping": {"mechanism": "every change is recorded twice so mismatch reveals error", "relations": [
        ["event", "causes", "debit"], ["event", "causes", "credit"], ["debit", "signals", "error"],
        ["credit", "signals", "error"]]},
    "scaffolding": {"mechanism": "temporary support removed once the structure holds itself", "relations": [
        ["support", "enables", "structure"], ["structure", "transforms", "load_capacity"],
        ["load_capacity", "blocks", "support"]]},
    "ant_trails": {"mechanism": "use reinforces a route and neglect erases it", "relations": [
        ["use", "feeds_back", "trail"], ["trail", "selects", "route"], ["route", "causes", "use"],
        ["time", "blocks", "trail"]]},
}


def _nodes(edges) -> list[str]:
    return sorted({n for s, _, o in edges for n in (s, o)})


def _checked(relations, label: str) -> list:
    edges = sfp.parse_relations(relations)
    if len(_nodes(edges)) > MAX_NODES:
        raise AAError(f"{label}: at most {MAX_NODES} distinct nodes")
    return edges


def _apply(source, mapping: dict) -> list[tuple]:
    return [(mapping[s], r, mapping[o]) for s, r, o in source]


def _assignments(nodes: list[str], slots: list[str]):
    """Every injective mapping; a node may instead become a new entity."""
    if not nodes:
        yield {}
        return
    head, *rest = nodes
    for index, slot in enumerate(slots):
        for tail in _assignments(rest, slots[:index] + slots[index + 1:]):
            yield {head: slot, **tail}
    for tail in _assignments(rest, slots):
        yield {head: f"new:{head}", **tail}


def best_mapping(source_relations, problem_relations) -> dict:
    """Exhaustive injective node mapping preserving the most relations.

    Ties go to the first mapping in sorted order. Unmatched source nodes are mapped
    to ``new:<name>``, an entity the target would have to introduce.
    """
    source = _checked(source_relations, "source")
    target = _checked(problem_relations, "problem")
    have = set(target)
    best, best_count = {}, -1
    for mapping in _assignments(_nodes(source), _nodes(target)):
        count = sum(edge in have for edge in _apply(source, mapping))
        if count > best_count:
            best, best_count = mapping, count
    return {"mapping": best, "matched": max(best_count, 0)}


def _transfer(source, mapping: dict, problem) -> list[tuple]:
    """Relations the source would add: not already stated, anchored in the problem."""
    have, anchors = set(problem), set(_nodes(problem))
    return sorted(e for e in _apply(source, mapping) if e not in have and (e[0] in anchors or e[2] in anchors))


def _rupture(breakpoints) -> list[str]:
    if not isinstance(breakpoints, list):
        return ["breakpoints must be a list"]
    usable = {sfp.fold(b).strip() for b in breakpoints if isinstance(b, str) and len(b.split()) >= 4}
    if len(usable) < MIN_BREAKPOINTS:
        return [f"declare {MIN_BREAKPOINTS} distinct places where the analogy stops applying (4+ words each)"]
    return []


def evaluate(proposal: dict, decoys: dict[str, dict] | None = None) -> dict:
    """Run mapping, contribution, substitution and rupture tests on a proposal.

    Proposal keys: source_domain, problem_relations, source_relations, breakpoints,
    and optionally mapping {source_node: problem_node}.
    """
    if not isinstance(proposal, dict):
        raise AAError("proposal must be an object")
    domain = str(proposal.get("source_domain") or "").strip()
    if not domain:
        raise AAError("proposal needs source_domain")
    problem = _checked(proposal.get("problem_relations"), "problem")
    source = _checked(proposal.get("source_relations"), "source")
    if len(problem) < MIN_MATCHED or len(source) <= MIN_MATCHED:
        verdict, reasons = "insufficient_evidence", [
            f"need {MIN_MATCHED}+ problem relations and {MIN_MATCHED + 1}+ source relations; "
            "a shared word or image is not a mechanism"]
        return {"verdict": verdict, "reasons": reasons, "source_domain": domain}

    declared = proposal.get("mapping")
    if declared:
        if not isinstance(declared, dict):
            raise AAError("mapping must be an object")
        mapping = {sfp.canonical(k): sfp.canonical(str(v)) for k, v in declared.items()}
        if len(set(mapping.values())) != len(mapping):
            raise AAError("mapping must be one-to-one")
        mapping = {n: mapping.get(n, f"new:{n}") for n in _nodes(source)}
    else:
        mapping = best_mapping(source, problem)["mapping"]

    preserved = [e for e in _apply(source, mapping) if e in set(problem)]
    transferred = _transfer(source, mapping, problem)
    chained = any(a != b and set((a[0], a[2])) & set((b[0], b[2])) for a in preserved for b in preserved)

    reasons, interchangeable = [], []
    pool = CATALOGUE if decoys is None else decoys
    for name, decoy in sorted(pool.items()):
        if sfp.canonical(name) == sfp.canonical(domain):
            continue
        other = _checked(decoy["relations"], name)
        found = best_mapping(other, problem)
        if found["matched"] < len(preserved):
            continue
        # Compare by shape of the contribution, ignoring the names of introduced entities.
        theirs = _transfer(other, found["mapping"], problem)
        if transferred and _shape(theirs) == _shape(transferred):
            interchangeable.append(name)

    reasons += _rupture(proposal.get("breakpoints"))
    if len(preserved) < MIN_MATCHED or not chained:
        verdict = "rejected_decorative"
        reasons.append(f"preserves {len(preserved)} relations; need {MIN_MATCHED}+ linked ones")
    elif not transferred:
        verdict = "rejected_decorative"
        reasons.append("adds no relation the problem did not already state")
    elif interchangeable:
        verdict = "rejected_interchangeable"
        reasons.append("another domain contributes the same thing: " + ", ".join(interchangeable))
    elif reasons:
        verdict = "incomplete"
    else:
        verdict = "structural_candidate"
    return {
        "verdict": verdict,
        "source_domain": domain,
        "mapping": mapping,
        "preserved": [list(e) for e in preserved],
        "transferred": [list(e) for e in transferred],
        "substitutes": interchangeable,
        "decoys_tried": len(pool),
        "reasons": reasons,
        "uncertainty": [
            "relations are as declared by the author; their truth is not checked",
            "the substitution test only knows the domains in its decoy pool",
            "breakpoints are checked for presence, not correctness",
        ],
    }


def _shape(edges: list[tuple]) -> list[tuple]:
    return sorted(tuple("new" if p.startswith("new:") else p for p in e) for e in edges)


def suggest(problem_relations, limit: int = 3, catalogue: dict[str, dict] | None = None) -> list[dict]:
    """Catalogue mechanisms whose wiring overlaps the problem and adds something."""
    problem = _checked(problem_relations, "problem")
    if len(problem) < MIN_MATCHED:
        raise AAError(f"describe the problem with {MIN_MATCHED}+ relations")
    out = []
    for name, entry in sorted((CATALOGUE if catalogue is None else catalogue).items()):
        source = _checked(entry["relations"], name)
        found = best_mapping(source, problem)
        transferred = _transfer(source, found["mapping"], problem)
        if found["matched"] >= MIN_MATCHED and transferred:
            out.append({"source_domain": name, "mechanism": entry.get("mechanism", ""),
                        "matched": found["matched"], "mapping": found["mapping"],
                        "would_add": [list(e) for e in transferred]})
    out.sort(key=lambda x: (-x["matched"], x["source_domain"]))
    return out[:limit]


def _cmd_check(args) -> dict:
    return evaluate(novelty.read_json(args.proposal_json))


def _cmd_suggest(args) -> dict:
    payload = novelty.read_json(args.problem_json)
    if isinstance(payload, dict):
        payload = payload.get("problem_relations")
    return {"suggestions": suggest(payload, args.limit)}


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("collision", parents=[common], help="cross-domain structural transfer")
    sub = parser.add_subparsers(dest="collision_command", required=True)
    check = sub.add_parser("check", parents=[common], help="substitution and rupture tests")
    check.add_argument("--proposal-json", required=True, metavar="FILE")
    check.set_defaults(handler=_cmd_check)
    find = sub.add_parser("suggest", parents=[common], help="candidate source domains")
    find.add_argument("--problem-json", required=True, metavar="FILE")
    find.add_argument("--limit", type=int, default=3)
    find.set_defaults(handler=_cmd_suggest)
