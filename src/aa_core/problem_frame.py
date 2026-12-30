"""Creative problem frame, assumption triage and contradictions. Deterministic, stdlib only."""

from __future__ import annotations

import json
from pathlib import Path

from .schema import EXIT_IO, AAError

TEXT_FIELDS = ("objective", "audience", "context", "domain")
LIST_FIELDS = ("components", "hard_constraints", "soft_constraints", "assumptions",
               "contradictions", "open_axes", "success_criteria")

# kind -> what to do with the assumption. Only unproven or inherited choices get challenged.
ASSUMPTION_ACTIONS = {
    "explicit": "keep",
    "real_constraint": "keep",
    "demonstrable_need": "keep",
    "category_convention": "question",
    "inherited": "question",
    "unverified": "verify",
}


def read_json(path: str):
    """Read a UTF-8 (BOM tolerated) JSON file supplied by the user or the model."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise AAError(f"cannot read {path}: {exc}", EXIT_IO) from exc
    except ValueError as exc:
        raise AAError(f"{path} is not valid UTF-8 JSON: {exc}") from exc


def normalize(raw) -> dict:
    """Turn partial input into a complete frame. Only `objective` is required."""
    if isinstance(raw, str):
        raw = {"objective": raw}
    if not isinstance(raw, dict):
        raise AAError("problem frame must be a JSON object or an objective string")
    frame = {}
    for field in TEXT_FIELDS:
        value = raw.get(field) or ""
        if not isinstance(value, str):
            raise AAError(f"{field} must be a string")
        frame[field] = value.strip()
    if not frame["objective"]:
        raise AAError("objective is required")
    for field in LIST_FIELDS:
        value = raw.get(field) or []
        if isinstance(value, (str, dict)):
            value = [value]
        if not isinstance(value, list):
            raise AAError(f"{field} must be a list")
        frame[field] = [v.strip() if isinstance(v, str) else v for v in value
                        if (v.strip() if isinstance(v, str) else v)]
    return frame


def triage_assumptions(items) -> list[dict]:
    """Label each assumption keep / question / verify. Plain strings count as unverified."""
    if not isinstance(items, list):
        raise AAError("assumptions must be a list")
    result = []
    for item in items:
        if isinstance(item, str):
            item = {"text": item, "kind": "unverified"}
        if not isinstance(item, dict) or not str(item.get("text", "")).strip():
            raise AAError("each assumption needs a non-empty `text`")
        kind = item.get("kind") or "unverified"
        if kind not in ASSUMPTION_ACTIONS:
            raise AAError(f"unknown assumption kind {kind!r}; use one of {sorted(ASSUMPTION_ACTIONS)}")
        result.append({**item, "kind": kind, "action": ASSUMPTION_ACTIONS[kind]})
    return result


def check_contradictions(items) -> tuple[list[dict], list[str]]:
    """A real contradiction improves one thing at the cost of a different thing."""
    good, errors = [], []
    for index, item in enumerate(items):
        improve = worsens = ""
        if isinstance(item, dict):
            improve = str(item.get("improve") or "").strip()
            worsens = str(item.get("worsens") or "").strip()
        if not improve or not worsens or improve.casefold() == worsens.casefold():
            errors.append(f"contradiction {index}: needs two different sides `improve` and `worsens`")
        else:
            good.append({"improve": improve, "worsens": worsens})
    return good, errors


def assumption_prompt(frame: dict) -> str:
    return (
        "Read this problem frame and list the assumptions that shape the obvious solution.\n"
        f"Frame: {json.dumps(frame, ensure_ascii=False)}\n"
        'Reply with JSON: {"assumptions": [{"text": str, "kind": str, "evidence": str}], '
        '"contradictions": [{"improve": str, "worsens": str}]}\n'
        f"`kind` is one of: {', '.join(ASSUMPTION_ACTIONS)}.\n"
        "Use real_constraint or demonstrable_need when the brief gives evidence, and quote it in `evidence`.\n"
        "A contradiction is a concrete trade-off found in this brief."
    )


def add_frame_args(parser) -> None:
    parser.add_argument("--context-json", metavar="FILE", help="problem frame as JSON")
    parser.add_argument("--objective", help="objective text (overrides the file)")


def load_frame(args) -> dict:
    raw = read_json(args.context_json) if args.context_json else {}
    if args.objective:
        raw = {**raw, "objective": args.objective} if isinstance(raw, dict) else raw
    return normalize(raw)


def _run_frame(args) -> dict:
    frame = load_frame(args)
    if args.response_json:
        response = read_json(args.response_json)
        if not isinstance(response, dict):
            raise AAError("assumption response must be a JSON object")
        frame["assumptions"] = frame["assumptions"] + list(response.get("assumptions") or [])
        frame["contradictions"] = frame["contradictions"] + list(response.get("contradictions") or [])
    triaged = triage_assumptions(frame["assumptions"])
    _, errors = check_contradictions(frame["contradictions"])
    return {
        "frame": frame,
        "triage": triaged,
        "missing": [f for f in (*TEXT_FIELDS, *LIST_FIELDS) if not frame[f]],
        "assumption_prompt": assumption_prompt(frame),
        "warnings": errors,
    }


def register(subparsers, common) -> None:
    parser = subparsers.add_parser("frame", parents=[common], help="build a problem frame")
    add_frame_args(parser)
    parser.add_argument("--response-json", metavar="FILE", help="model reply to the assumption prompt")
    parser.set_defaults(handler=_run_frame)
