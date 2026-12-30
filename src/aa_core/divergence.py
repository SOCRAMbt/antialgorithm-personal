"""Divergence (TSCF), adaptive exploration controller and counterfactual testing.

No model is called here: prompts are built, and the model's JSON reply is validated.
"""

from __future__ import annotations

import json
import re

from .problem_frame import (add_frame_args, check_contradictions, load_frame, read_json,
                            triage_assumptions)
from .schema import EXIT_USAGE, AAError
from .seed_engine import DIMENSIONS, frame_tokens, tokens

MODES = ("bypass_conventional", "fast", "deep")
HYPOTHESES = {"bypass_conventional": (0, 0), "fast": (4, 6), "deep": (6, 9)}
TAIL_P = 0.12
COSMETIC_OVERLAP = 0.6
_STANDARD = re.compile(r"\b(standard|conventional|as usual|boilerplate|est[aá]ndar|convencional|"
                       r"cl[aá]sico|lo de siempre)\b", re.I)
_NEGATED = re.compile(r"\b(no|not|non|sin|nada)\W+(?:\w+\W+)?$", re.I)


def asks_for_standard(text: str) -> bool:
    return any(not _NEGATED.search(text[:m.start()]) for m in _STANDARD.finditer(text))


def choose_mode(frame: dict, *, force: str = "auto", risk: str = "normal", standard: bool = False) -> dict:
    """Pick bypass_conventional, fast or deep from explicit signals, and say why."""
    if force != "auto":
        if force not in MODES:
            raise AAError(f"mode must be auto or one of {MODES}", EXIT_USAGE)
        return {"mode": force, "reasons": ["requested explicitly"]}
    contradictions, _ = check_contradictions(frame["contradictions"])
    if standard or asks_for_standard(f"{frame['objective']} {frame['context']}"):
        return {"mode": "bypass_conventional", "reasons": ["the request asks for the standard solution"]}
    if risk == "high" and not contradictions and not frame["open_axes"]:
        return {"mode": "bypass_conventional",
                "reasons": ["high risk with no open trade-off: the proven convention wins"]}
    reasons = []
    if len(frame["components"]) >= 5:
        reasons.append("5 or more components")
    if len(contradictions) >= 2:
        reasons.append("2 or more contradictions")
    if len(frame["open_axes"]) >= 3:
        reasons.append("3 or more open axes")
    if reasons:
        return {"mode": "deep", "reasons": reasons}
    return {"mode": "fast", "reasons": ["small problem: one pass is enough"]}


def build_prompt(frame: dict, mode: str) -> dict:
    brief = json.dumps(frame, ensure_ascii=False)
    if mode == "bypass_conventional":
        return {"mode": mode, "prompt": (
            f"Brief: {brief}\nDeliver the clean conventional solution, done well. "
            "State in two sentences which facts of the brief make convention the best choice.")}
    low, high = HYPOTHESES[mode]
    steps = [
        f"Brief: {brief}",
        "1. State the default solution and the 2 or 3 assumptions that hold it up.",
        f"2. State {'2 real contradictions' if mode == 'deep' else 'the main real contradiction'} "
        "as improve X / worsens Y.",
        f"3. Sample {low} to {high} hypotheses from the low-probability tail (estimated_p below {TAIL_P}). "
        "Give each its own mechanism, inverting a different assumption, with a causal link to an element "
        "of the brief, named in the brief's words. estimated_p is a rough sampling aid.",
    ]
    if mode == "deep":
        steps.append("4. Spread the hypotheses over at least 3 structural dimensions, then merge the two "
                     "strongest into one extra hypothesis, at most twice.")
    steps.append(
        'Reply with JSON: {"default": {"solution": str, "assumptions": [str]}, '
        '"contradictions": [{"improve": str, "worsens": str}], "hypotheses": [{"id": str, '
        '"mechanism": str, "causal_link": str, "inverted_assumption": str, "changed_dimension": str, '
        '"estimated_p": float, "advantage": str, "loses": str}]}\n'
        f"changed_dimension is one of: {', '.join(DIMENSIONS)}.")
    return {"mode": mode, "prompt": "\n".join(steps), "expected_hypotheses": [low, high]}


def _overlap(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def _problems(hyp, anchors: set[str]) -> list[str]:
    if not isinstance(hyp, dict):
        return ["not an object"]
    problems = [f"missing {key}" for key in ("id", "mechanism", "causal_link", "inverted_assumption")
                if not str(hyp.get(key) or "").strip()]
    if hyp.get("changed_dimension") not in DIMENSIONS:
        problems.append("changes surface only or names an unknown dimension")
    p = hyp.get("estimated_p")
    if isinstance(p, bool) or not isinstance(p, (int, float)) or not 0 <= p <= 1:
        problems.append("estimated_p must be a number from 0 to 1")
    if not tokens(hyp.get("causal_link", "")) & anchors:
        problems.append("causal link names nothing from the brief")
    return problems


def validate_response(frame: dict, response, mode: str = "fast") -> dict:
    """Check structure and grounding. Passing says nothing about originality or usefulness."""
    if not isinstance(response, dict) or not isinstance(response.get("hypotheses"), list):
        raise AAError("response must be a JSON object with a `hypotheses` list")
    anchors = frame_tokens(frame)
    accepted, rejected, warnings, seen = [], [], [], []
    default = response.get("default")
    if not isinstance(default, dict) or not default.get("solution") or not default.get("assumptions"):
        warnings.append("default solution and its assumptions are missing")
    for index, hyp in enumerate(response["hypotheses"]):
        problems = _problems(hyp, anchors)
        if not problems:
            words = tokens(f"{hyp['mechanism']} {hyp['causal_link']}")
            key = (hyp["changed_dimension"], frozenset(tokens(hyp["inverted_assumption"]) or
                                                       {hyp["inverted_assumption"]}))
            for other_id, other_words, other_key in seen:
                if key == other_key or _overlap(words, other_words) >= COSMETIC_OVERLAP:
                    problems = [f"cosmetic variant of {other_id}"]
                    break
        if problems:
            rejected.append({"index": index, "problems": problems})
            continue
        seen.append((hyp["id"], words, key))
        clean = {k: v for k, v in hyp.items() if k != "estimated_p"}
        clean["verbalized_p_uncalibrated"] = hyp["estimated_p"]
        if hyp["estimated_p"] >= TAIL_P:
            warnings.append(f"{hyp['id']}: sampled outside the tail")
        accepted.append(clean)
    low = HYPOTHESES[mode][0]
    if len(accepted) < low:
        warnings.append(f"{len(accepted)} distinct hypotheses, {low} expected: ask for replacements")
    return {"valid": len(accepted) >= low, "accepted": accepted, "rejected": rejected,
            "dimensions": sorted({h["changed_dimension"] for h in accepted}), "warnings": warnings}


def counterfactual(frame: dict, decision: str, alternative: str) -> dict:
    decision, alternative = decision.strip(), alternative.strip()
    if not decision or not alternative or decision.casefold() == alternative.casefold():
        raise AAError("counterfactual needs a decision and a different alternative")
    questions = [
        f"What changes if the design follows '{alternative}' instead of '{decision}'?",
        f"Which assumption sustains '{decision}'?",
        "Which advantage would be lost?",
        "Which new possibility would appear?",
    ]
    prompt = "\n".join([
        f"Brief: {json.dumps(frame, ensure_ascii=False)}",
        "Compare the two architectures by cause and effect.", *questions,
        'Reply with JSON: {"causal_difference": str, "sustaining_assumption": str, '
        '"lost_advantage": str, "new_possibility": str, "changed_dimension": str}',
        f"changed_dimension is one of: {', '.join(DIMENSIONS)}, or surface when only the look differs.",
    ])
    return {"decision": decision, "alternative": alternative, "questions": questions, "prompt": prompt}


def check_counterfactual(response) -> dict:
    if not isinstance(response, dict):
        raise AAError("counterfactual response must be a JSON object")
    errors = [f"missing {k}" for k in ("causal_difference", "sustaining_assumption",
                                       "lost_advantage", "new_possibility")
              if not str(response.get(k) or "").strip()]
    if response.get("changed_dimension") not in DIMENSIONS:
        errors.append("superficial alternative: no structural dimension changes")
    return {"valid": not errors, "errors": errors, "answer": response}


def _run_diverge(args) -> dict:
    frame = load_frame(args)
    triage_assumptions(frame["assumptions"])
    choice = choose_mode(frame, force=args.mode, risk=args.risk, standard=args.standard)
    if args.response_json:
        report = validate_response(frame, read_json(args.response_json), choice["mode"])
        return {**report, "mode_used": choice["mode"]}
    built = build_prompt(frame, choice["mode"])
    return {**built, "mode_used": choice["mode"], "reasons": choice["reasons"]}


def _run_counterfactual(args) -> dict:
    result = counterfactual(load_frame(args), args.decision, args.alternative)
    if args.response_json:
        return check_counterfactual(read_json(args.response_json))
    return result


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("diverge", parents=[common], help="divergent hypotheses scaffold")
    add_frame_args(parser)
    parser.add_argument("--mode", choices=("auto", *MODES), default="auto")
    parser.add_argument("--risk", choices=("normal", "high"), default="normal")
    parser.add_argument("--standard", action="store_true", help="the user wants the conventional solution")
    parser.add_argument("--response-json", metavar="FILE", help="model reply to validate")
    parser.set_defaults(handler=_run_diverge)

    parser = subparsers.add_parser("counterfactual", parents=[common], help="compare two decisions")
    add_frame_args(parser)
    parser.add_argument("--decision", required=True)
    parser.add_argument("--alternative", required=True)
    parser.add_argument("--response-json", metavar="FILE", help="model reply to validate")
    parser.set_defaults(handler=_run_counterfactual)
