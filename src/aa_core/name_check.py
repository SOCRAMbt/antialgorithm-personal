"""Name review: saturated "promptonym" names plus sound/spelling collisions.

Findings are review signals, not a verdict and not a trademark search.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from .schema import EXIT_IO, EXIT_USAGE, AAError

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "promptonyms"
MAX_NAMES = 2000


def normalize(name: str) -> str:
    decomposed = unicodedata.normalize("NFKD", name.casefold())
    return "".join(c for c in decomposed if c.isalnum())


def phonetic_key(name: str) -> str:
    """Coarse shared Spanish/English sound key for Latin-script names."""
    key = normalize(name)
    for pattern, replacement in (
        (r"ph", "f"), (r"sh|ch", "X"), (r"ll", "y"), (r"ck|qu(?=[ei])|q", "k"),
        (r"c(?=[eiy])|z", "s"), (r"c", "k"), (r"g(?=[ei])", "j"), (r"x", "ks"),
        (r"v", "b"), (r"w", "u"), (r"h", ""), (r"(?<=[^aeiou])y(?![aeiou])|y$", "i"), (r"(.)\1+", r"\1"),
    ):
        key = re.sub(pattern, replacement, key)
    return key


def edit_distance(a: str, b: str) -> int:
    """Damerau-Levenshtein (adjacent transpositions count as one edit)."""
    previous2: list[int] = []
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            cost = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb))
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                cost = min(cost, previous2[j - 2] + 1)
            current.append(cost)
        previous2, previous = previous, current
    return previous[-1]


def load_data(data_dir: Path | None = None) -> list[dict]:
    lists = []
    for path in sorted(Path(data_dir or DATA_DIR).glob("*.json")):
        try:
            lists.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            raise AAError(f"cannot read name data {path.name}: {exc}", EXIT_IO) from exc
    return lists


def _words(name: str) -> list[str]:
    spaced = re.sub(r"(?<=[a-zá-ú])(?=[A-ZÁ-Ú])", " ", name)
    return [w for w in (normalize(part) for part in re.split(r"[\W_]+", spaced)) if w]


def _promptonyms(name: str, lists: list[dict]) -> list[dict]:
    words, whole = _words(name), normalize(name)
    found: dict[str, str] = {}
    for data in lists:
        names = {normalize(n) for n in data.get("names", [])}
        affixes = set(data.get("affixes", []))
        for full in data.get("full_names", []):
            if normalize(full) == whole:
                found[full] = "full name"
        for word in [*words, whole]:
            if word in names:
                found[word] = "name"
            for stem in map(normalize, data.get("stems", [])):
                if word.startswith(stem) and word[len(stem):] in affixes:
                    found[stem] = "stem + generic affix"
        # "Nova Tech" / "NovaTech": the stem is its own word next to a generic affix.
        if len(words) > 1 and affixes.intersection(words):
            for stem in map(normalize, data.get("stems", [])):
                if stem in words:
                    found[stem] = "stem + generic affix"
    return [
        {"rule": "promptonym", "severity": "review", "against": term, "source": "data",
         "message": f"matches a saturated {kind} in the curated list"}
        for term, kind in found.items()
    ]


def _collision(name: str, other: str) -> tuple[str, str] | None:
    a, b = normalize(name), normalize(other)
    if a == b:
        return "duplicate", "same name once case, accents and punctuation are ignored"
    key_a, key_b = phonetic_key(name), phonetic_key(other)
    if key_a == key_b:
        return "sound_alike", "likely pronounced the same (Spanish/English heuristic)"
    shortest = min(len(a), len(b))
    limit = 2 if shortest >= 8 else 1 if shortest >= 4 else 0
    if limit and edit_distance(a, b) <= limit:
        return "spelling_near", f"within {limit} edit(s) of each other"
    if shortest >= 6 and edit_distance(key_a, key_b) <= 1:
        return "sound_near", "sound keys differ by one symbol"
    return None


def check_names(candidates, history=(), data_dir: Path | None = None) -> dict:
    """Review candidate names against each other, `history` and the curated lists."""
    names = [str(n).strip() for n in candidates if normalize(str(n))]
    past = [str(n).strip() for n in history if normalize(str(n))]
    if not names:
        raise AAError("no candidate names with letters or digits", EXIT_USAGE)
    if len(names) > MAX_NAMES or len(past) > 10 * MAX_NAMES:
        raise AAError("too many names", EXIT_USAGE)
    lists = load_data(data_dir)
    results = []
    for index, name in enumerate(names):
        findings = _promptonyms(name, lists)
        others = [(o, "batch") for i, o in enumerate(names) if i != index]
        others += [(o, "history") for o in past]
        for other, source in others:
            hit = _collision(name, other)
            if hit:
                findings.append({"rule": hit[0], "severity": "review", "against": other,
                                 "source": source, "message": hit[1]})
        results.append({"name": name, "position": index + 1, "phonetic_key": phonetic_key(name),
                        "findings": findings})
    result = {
        "candidates": results,
        "history_size": len(past),
        "data_versions": {d.get("language", "?"): d.get("version", "?") for d in lists},
        "note": "Review signals only; not a quality, availability or trademark verdict.",
    }
    if not lists:
        result["degraded"] = True
        result["warnings"] = ["no promptonym data found; only collisions were checked"]
    return result


def _handle(args) -> dict:
    history = args.history.split(",") if args.history else []
    if args.history_file:
        try:
            history += Path(args.history_file).read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeError) as exc:
            raise AAError(f"cannot read history file: {exc}", EXIT_IO) from exc
    return check_names(args.candidates.split(","), history)


def register_lint(lint_subparsers, common) -> None:
    parser = lint_subparsers.add_parser("name", parents=[common], help="review candidate names")
    parser.add_argument("--candidates", required=True, help='comma separated, e.g. "Alpha,Beta"')
    parser.add_argument("--history", help="comma separated earlier names")
    parser.add_argument("--history-file", help="UTF-8 file, one earlier name per line")
    parser.set_defaults(handler=_handle)
