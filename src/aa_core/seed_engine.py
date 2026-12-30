"""Seed Engine 2.0: structural operators bound to the frame, diverse selection, fertility kill switch.

Selection is greedy max-distance over (dimension, family, target). Those are the only defined
features of a seed, so no Sobol or DPP machinery is used.
"""

from __future__ import annotations

import hashlib
import random
import re
import unicodedata
from pathlib import Path

from .problem_frame import add_frame_args, check_contradictions, load_frame, read_json
from .schema import EXIT_IO, EXIT_USAGE, AAError

CATALOG = Path(__file__).resolve().parents[2] / "data" / "operators.json"
DIMENSIONS = ("topology", "sequence", "time", "agency", "information", "resource", "boundary", "feedback")
MODES = ("visual", "text", "idea", "auto")
RICH_COMPONENTS = 3
_WEIGHTS = {"dimension": 3, "family": 2, "target": 1}
_STOPWORDS = frozenset("that this with from have into para como esta este desde sobre than then them they "
                       "their your will more less".split())


def load_catalog(path: Path | str = CATALOG) -> dict:
    catalog = read_json(str(path))
    try:
        for op in catalog["operators"]:
            if op["dimension"] not in DIMENSIONS or not op["id"] or not op["move"] or not op["family"]:
                raise AAError(f"invalid operator {op.get('id')!r} in {path}", EXIT_IO)
        if not catalog["operators"] or not catalog["perturbations"]:
            raise AAError(f"empty operator catalog {path}", EXIT_IO)
    except (KeyError, TypeError) as exc:
        raise AAError(f"malformed operator catalog {path}: {exc!r}", EXIT_IO) from exc
    return catalog


def tokens(text: str) -> set[str]:
    """Accent-free words of 4+ letters with a plural `s` dropped."""
    plain = unicodedata.normalize("NFKD", str(text).casefold()).encode("ascii", "ignore").decode()
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]{4,}", plain) if w not in _STOPWORDS}


def frame_tokens(frame: dict) -> set[str]:
    parts = [frame[k] for k in ("objective", "audience", "context", "domain")]
    for key in ("components", "hard_constraints", "soft_constraints", "success_criteria", "open_axes"):
        parts += [str(v) for v in frame[key]]
    for item in frame["assumptions"] + frame["contradictions"]:
        parts += [str(v) for v in item.values()] if isinstance(item, dict) else [str(item)]
    return tokens(" ".join(parts))


def richness(frame: dict) -> str:
    return "rich" if len(frame["components"]) >= RICH_COMPONENTS else "thin"


def _bind(op: dict, frame: dict, contradictions: list[dict], rng: random.Random) -> dict | None:
    """Fill the operator template with real frame entities, or None when they are missing."""
    components = [str(c) for c in frame["components"]]
    needs = op.get("needs", 0)
    if len(components) < needs or (op.get("needs_contradiction") and not contradictions):
        return None
    picked = rng.sample(components, needs) if needs else []
    values = {"objective": frame["objective"]}
    if picked:
        values["component"] = picked[0]
    if len(picked) > 1:
        values["other"] = picked[1]
    if op.get("needs_contradiction"):
        values.update(rng.choice(contradictions))
    move = op["move"].format(**values)
    target = picked[0] if picked else values.get("improve", "objective")
    return {
        "id": hashlib.sha1(f"{op['id']}|{move}".encode("utf-8")).hexdigest()[:10],
        "operator": op["id"],
        "family": op["family"],
        "dimension": op["dimension"],
        "target": target,
        "move": move,
    }


def _distance(a: dict, b: dict) -> int:
    return sum(weight for key, weight in _WEIGHTS.items() if a[key] != b[key])


def _rank(candidates: list[dict]) -> list[dict]:
    """Greedy diversity order. Prefix-stable, so excluding dead seeds keeps the live ones."""
    ranked, pool = [], list(candidates)
    while pool:
        best = max(pool, key=lambda c: (min((_distance(c, r) for r in ranked), default=0),
                                        sum(_distance(c, r) for r in ranked)))
        ranked.append(best)
        pool.remove(best)
    return ranked


def generate(frame: dict, k: int = 3, rng_seed: int | None = None, mode: str = "auto",
             exclude=(), catalog: dict | None = None) -> dict:
    if not 1 <= k <= 8:
        raise AAError("k must be between 1 and 8", EXIT_USAGE)
    if mode not in MODES:
        raise AAError(f"mode must be one of {MODES}", EXIT_USAGE)
    catalog = catalog or load_catalog()
    if rng_seed is None:
        rng_seed = random.SystemRandom().randrange(2**31)
    rng = random.Random(rng_seed)
    kind = richness(frame)
    contradictions, _ = check_contradictions(frame["contradictions"])

    perturbation = None
    if kind == "thin":  # soft outside nudge, only when the brief gives little to work with
        pool = [p["text"] for p in catalog["perturbations"] if mode == "auto" or mode in p["modes"]]
        perturbation = rng.choice(pool)

    candidates = [c for op in catalog["operators"]
                  if not (kind == "rich" and op["family"] == "oblique")
                  if (c := _bind(op, frame, contradictions, rng))]
    rng.shuffle(candidates)
    excluded = set(exclude)
    seeds = [s for s in _rank(candidates) if s["id"] not in excluded][:k]
    result = {
        "rng_seed": rng_seed, "mode_used": mode, "richness": kind, "perturbation": perturbation,
        "seeds": seeds, "prompt": fertility_prompt(frame, seeds, perturbation),
    }
    if len(seeds) < k:
        result["warnings"] = [f"operator pool exhausted: {len(seeds)} of {k} seeds available"]
    return result


def fertility_prompt(frame: dict, seeds: list[dict], perturbation: str | None) -> str:
    lines = [f"Objective: {frame['objective']}", "Develop each seed into one concrete mechanism."]
    if perturbation:
        lines.append(f"Loose outside nudge, use it where it helps: {perturbation}")
    lines += [f"- {s['id']} [{s['dimension']}]: {s['move']}" for s in seeds]
    lines += [
        "For each seed answer the three fertility questions as JSON:",
        '{"responses": [{"seed_id": str, "causal_anchor": str, "changed_dimension": str, '
        '"structural_change": str, "feasible": bool, "violated_constraints": [str]}]}',
        "1. causal_anchor: the element of the brief this acts on, and how, using the brief's own words.",
        f"2. changed_dimension ({', '.join(DIMENSIONS)}, or surface) and structural_change: what now works differently.",
        "3. feasible: true when it can be built within the hard constraints; list any it breaks.",
        "Answer honestly: a seed that fails a question gets replaced, which is a good outcome.",
    ]
    return "\n".join(lines)


def _why_dead(answer: dict | None, anchors: set[str]) -> list[str]:
    if answer is None:
        return ["no answer"]
    reasons = []
    if not tokens(answer.get("causal_anchor", "")) & anchors:
        reasons.append("causal anchor names nothing from the frame")
    if answer.get("changed_dimension") not in DIMENSIONS or not str(answer.get("structural_change") or "").strip():
        reasons.append("no structural change")
    if answer.get("feasible") is not True:
        reasons.append("not feasible")
    if answer.get("violated_constraints"):
        reasons.append("breaks a hard constraint")
    return reasons


def fertility(frame: dict, run: dict, responses, previously_excluded=()) -> dict:
    """Kill seeds that fail any of the three questions."""
    if not isinstance(responses, list) or not all(isinstance(r, dict) for r in responses):
        raise AAError("`responses` must be a list of objects")
    answers = {str(r.get("seed_id")): r for r in responses}
    anchors = frame_tokens(frame)
    alive, dead = [], []
    for seed in run["seeds"]:
        reasons = _why_dead(answers.get(seed["id"]), anchors)
        (dead.append({"seed_id": seed["id"], "reasons": reasons}) if reasons else alive.append(seed))
    return {
        "rng_seed": run["rng_seed"], "alive": alive, "dead": dead,
        "exclude": sorted(set(previously_excluded) | {d["seed_id"] for d in dead}),
        "all_infertile": bool(run["seeds"]) and not alive,
    }


def _run_seed(args) -> dict:
    frame = load_frame(args)
    exclude = [x.strip() for x in (args.exclude or "").split(",") if x.strip()]
    if args.fertility_json and args.rng_seed is None:
        raise AAError("--fertility-json needs the --rng-seed of the run being judged")
    run = generate(frame, args.k, args.rng_seed, args.mode, exclude)
    if not args.fertility_json:
        return run
    payload = read_json(args.fertility_json)
    responses = payload.get("responses") if isinstance(payload, dict) else payload
    verdict = fertility(frame, run, responses, exclude)
    verdict["mode_used"] = args.mode
    if verdict["dead"]:
        replacement = generate(frame, args.k, args.rng_seed, args.mode, verdict["exclude"])
        verdict["next_run"] = replacement
    if verdict["all_infertile"]:
        verdict["warnings"] = ["every seed was infertile: rerun once with `exclude`, "
                               "then prefer a clean conventional solution"]
    return verdict


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("seed", parents=[common], help="structured exploration seeds")
    add_frame_args(parser)
    parser.add_argument("--mode", choices=MODES, default="auto")
    parser.add_argument("--k", type=int, default=3, help="number of seeds (1-8)")
    parser.add_argument("--rng-seed", type=int, help="reproduce a run")
    parser.add_argument("--exclude", metavar="IDS", help="comma separated dead seed ids")
    parser.add_argument("--fertility-json", metavar="FILE", help="model answers to the fertility questions")
    parser.set_defaults(handler=_run_seed)
