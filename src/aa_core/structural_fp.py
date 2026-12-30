"""Structural fingerprints: a closed vocabulary plus a label-free relation graph.

Two views of the same piece, both independent of its surface:

* the four fields of ``schema.FINGERPRINT_FIELDS`` (closed enums), and
* optional ``relations`` triples ``[subject, relation, object]``, compared after
  erasing node names, so two vocabularies with the same wiring look the same.

Neither view measures creativity or quality.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import Counter

from .schema import FINGERPRINT_FIELDS, AAError

UNKNOWN = "unknown"
OTHER = "other"

# value -> lexical cues (accent-free, lower case). Cues only feed ``infer``, which is a guess.
VOCABULARY: dict[str, dict[str, tuple[str, ...]]] = {
    "composition_or_arc": {
        "hero_then_sections": ("hero", "landing"),
        "card_grid": ("cards", "tarjetas", "grid", "grilla", "kpi"),
        "sidebar_dashboard": ("sidebar", "dashboard", "panel lateral", "tablero"),
        "centered_single_object": ("centered", "centrado", "single object"),
        "split_compare": ("side by side", "split", "lado a lado", "comparison"),
        "timeline_sequence": ("timeline", "linea de tiempo", "chronological", "cronologia"),
        "radial_hub": ("radial", "hub", "orbit"),
        "stacked_layers": ("layers", "capas", "stacked"),
        "network_graph": ("graph", "grafo", "nodes", "nodos"),
        "table_ledger": ("table", "tabla", "ledger", "rows", "filas"),
        "full_bleed_field": ("full bleed", "full-bleed", "sangre"),
        "problem_solution_arc": ("problem", "solution", "problema", "solucion"),
        "transformation_arc": ("transformation", "transformacion", "before and after", "antes y despues"),
        "enumeration": ("list", "lista", "steps", "pasos"),
        "cycle_loop": ("loop", "cycle", "ciclo", "bucle"),
        "exchange_dialogue": ("dialogue", "dialogo", "conversation", "conversacion"),
    },
    "root_metaphor_family": {
        "journey": ("journey", "path", "camino", "viaje", "recorrido"),
        "organic_growth": ("grow", "seed", "root", "crecer", "semilla", "raiz", "bloom"),
        "construction": ("build", "foundation", "bridge", "cimiento", "puente", "pillar"),
        "light_vision": ("light", "clarity", "lens", "luz", "claridad", "lente", "beacon"),
        "network": ("connect", "conectar", "conectando", "network", "link"),
        "flow": ("flow", "stream", "river", "flujo", "corriente", "pulse"),
        "machine": ("engine", "gear", "motor", "engranaje", "machine", "maquina"),
        "landscape": ("landscape", "horizon", "mountain", "horizonte", "paisaje"),
        "craft_workshop": ("craft", "workshop", "handmade", "taller", "artesanal", "forge"),
        "instrument": ("gauge", "caliper", "meter", "calibre", "medidor", "balanza"),
        "archive": ("archive", "record", "specimen", "archivo", "registro", "expediente"),
        "play": ("game", "puzzle", "juego"),
        "organism": ("body", "brain", "heart", "cuerpo", "cerebro", "corazon"),
        "map": ("map", "compass", "mapa", "brujula", "atlas"),
        "conflict": ("battle", "fight", "shield", "batalla", "escudo"),
        "literal": (),
    },
    "aesthetic_philosophy": {
        "minimal_reductive": ("minimal", "minimalista", "whitespace"),
        "maximal_dense": ("maximal", "maximalista", "dense", "denso"),
        "artisanal_handmade": ("handmade", "artisanal", "artesanal", "hand-drawn", "kraft"),
        "editorial_typographic": ("editorial", "typographic", "tipografico", "serif", "magazine"),
        "industrial_utilitarian": ("industrial", "utilitarian", "stencil", "signage", "senaletica"),
        "corporate_clean": ("corporate", "corporativo", "saas", "professional"),
        "retro_nostalgic": ("retro", "vintage", "nostalgic", "nostalgia"),
        "natural_organic": ("natural", "earthy", "organico", "botanical"),
        "futurist_tech": ("futuristic", "neon", "holographic", "cyber", "futurista", "glitch"),
        "raw_brutalist": ("brutalist", "brutalismo", "raw"),
        "playful": ("playful", "ludico", "mascot", "mascota"),
        "restrained_luxury": ("luxury", "premium", "lujo", "elegant", "elegante"),
        "documentary_data": ("documentary", "documental", "measured", "data-driven", "chart"),
    },
    "device_or_rhetoric": {
        "before_after": ("before and after", "antes y despues"),
        "triad": ("three", "tres"),
        "negation_reframe": ("not just", "not only", "no solo", "no es solo", "isn't"),
        "question_hook": ("what if", "y si", "ever wondered", "alguna vez"),
        "personification": ("meet your", "conoce a tu", "assistant", "companion"),
        "demonstration": ("demo", "example", "ejemplo", "show", "try it"),
        "juxtaposition": ("juxtapose", "yuxtaponer", "versus", " vs "),
        "series_repetition": ("series", "serie", "repeated", "repetido"),
        "scale_shift": ("oversized", "giant", "tiny", "gigante", "diminuto", "poster scale"),
        "subtraction": ("remove", "without", "quitar", "sin "),
        "data_as_hero": ("big number", "metric", "cifra", "numero grande"),
        "imperative": ("start", "get", "empeza", "descubri", "discover", "unlock"),
        "analogy_transfer": ("like a", "como un", "como una", "analogy", "analogia"),
    },
}

RELATIONS: dict[str, tuple[str, ...]] = {
    "causes": ("produces", "triggers", "genera", "causa", "provoca"),
    "constrains": ("limits", "bounds", "limita", "restringe"),
    "blocks": ("prevents", "stops", "bloquea", "impide"),
    "enables": ("allows", "unlocks", "permite", "habilita"),
    "transforms": ("converts", "turns_into", "transforma", "convierte"),
    "contains": ("holds", "includes", "contiene", "incluye"),
    "precedes": ("before", "then", "precede", "antecede"),
    "depends_on": ("requires", "needs", "requiere", "depende_de"),  # stored as reversed ``enables``
    "feeds_back": ("reinforces", "retroalimenta", "refuerza"),
    "competes_with": ("trades_off", "compite_con"),
    "signals": ("indicates", "measures", "senala", "indica", "mide"),
    "selects": ("filters", "filtra", "selecciona"),
}
_RELATION_ALIASES = {alias: name for name, aliases in RELATIONS.items() for alias in (name, *aliases)}


def fold(text: str) -> str:
    """Lower case without accents."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def canonical(value: str) -> str:
    return re.sub(r"[\s\-]+", "_", fold(value).strip())


def vocabulary(field: str) -> tuple[str, ...]:
    return (*VOCABULARY[field], OTHER, UNKNOWN)


def contains_term(folded_text: str, term: str) -> bool:
    term = fold(term).strip()
    return bool(term) and re.search(rf"(?<!\w){re.escape(term)}(?!\w)", folded_text) is not None


def validate(fp) -> list[str]:
    """Problems with a fingerprint; an empty list means it is valid."""
    if not isinstance(fp, dict):
        return ["fingerprint must be an object"]
    problems = [f"missing field: {f}" for f in FINGERPRINT_FIELDS if f not in fp]
    problems += [f"unexpected field: {k}" for k in fp if k not in FINGERPRINT_FIELDS]
    for field in FINGERPRINT_FIELDS:
        if field not in fp:
            continue
        value = fp[field]
        if not isinstance(value, str) or value not in vocabulary(field):
            problems.append(f"{field}: {value!r} is not in the vocabulary")
    return problems


def normalize(fp: dict) -> dict:
    """Canonical spelling for every field; missing fields become ``unknown``. Raises on bad values."""
    if not isinstance(fp, dict):
        raise AAError("fingerprint must be an object")
    out = {}
    for field in FINGERPRINT_FIELDS:
        value = fp.get(field, UNKNOWN)
        out[field] = canonical(value) if isinstance(value, str) and value.strip() else value
    out.update({k: v for k, v in fp.items() if k not in FINGERPRINT_FIELDS})
    problems = validate(out)
    if problems:
        raise AAError("invalid fingerprint: " + "; ".join(problems))
    return out


def infer(text: str) -> dict:
    """Lexical guess of a fingerprint. Low reliability; only for cross-checking declared values."""
    folded = fold(text or "")
    result = {}
    for field in FINGERPRINT_FIELDS:
        hits = Counter()
        for value, cues in VOCABULARY[field].items():
            hits[value] = sum(contains_term(folded, cue) for cue in cues)
        ranked = hits.most_common(2)
        clear = ranked and ranked[0][1] > 0 and (len(ranked) == 1 or ranked[0][1] > ranked[1][1])
        result[field] = ranked[0][0] if clear else UNKNOWN
    return result


# --- relation graph ---------------------------------------------------------

def parse_relations(relations) -> list[tuple[str, str, str]]:
    """Validate and canonicalise ``[[subject, relation, object], ...]``; duplicates collapse."""
    if relations is None:
        return []
    if not isinstance(relations, (list, tuple)):
        raise AAError("relations must be a list of [subject, relation, object]")
    edges = []
    for item in relations:
        if not (isinstance(item, (list, tuple)) and len(item) == 3 and all(isinstance(p, str) and p.strip() for p in item)):
            raise AAError(f"bad relation triple: {item!r}")
        subject, relation, obj = (canonical(p) for p in item)
        if relation not in _RELATION_ALIASES:
            raise AAError(f"unknown relation {item[1]!r}; use one of: {', '.join(RELATIONS)}")
        verb = _RELATION_ALIASES[relation]
        if verb == "depends_on":  # "a depends on b" and "b enables a" are one edge
            subject, verb, obj = obj, "enables", subject
        edges.append((subject, verb, obj))
    return sorted(set(edges))


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def graph_signature(relations, rounds: int = 3) -> Counter:
    """Weisfeiler-Lehman labels of the relation graph with node names erased.

    Equal signatures mean "very probably the same wiring"; WL cannot separate every
    non-isomorphic graph.
    """
    edges = parse_relations(relations)
    nodes = {n for s, _, o in edges for n in (s, o)}
    labels = {n: "node" for n in nodes}
    signature: Counter = Counter()
    for step in range(rounds):
        labels = {
            n: _hash(labels[n] + "|" + "|".join(sorted(
                [f">{r}:{labels[o]}" for s, r, o in edges if s == n]
                + [f"<{r}:{labels[s]}" for s, r, o in edges if o == n]
            )))
            for n in nodes
        }
        signature.update(f"{step}:{label}" for label in labels.values())
    signature.update(f"edge:{r}" for _, r, _ in edges)
    return signature
