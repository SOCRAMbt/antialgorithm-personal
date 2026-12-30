import json
import random
import re
from pathlib import Path

import pytest

from aa_core import cli, novelty
from aa_core import structural_fp as sfp
from aa_core.schema import FINGERPRINT_FIELDS, AAError

FP = {"composition_or_arc": "sidebar_dashboard", "root_metaphor_family": "flow",
      "aesthetic_philosophy": "corporate_clean", "device_or_rhetoric": "data_as_hero"}
RING = [["cash", "signals", "runway"], ["runway", "constrains", "spending"], ["spending", "causes", "cash"]]


def rename(edges, names):
    return [[names[s], r, names[o]] for s, r, o in edges]


def test_validate():
    assert sfp.validate(FP) == []
    assert sfp.validate({**FP, "composition_or_arc": "blue"})
    assert sfp.validate({"composition_or_arc": "card_grid"})
    assert sfp.validate({**FP, "surface": "x"})
    assert sfp.validate("x")
    assert sfp.normalize({"composition_or_arc": "Card Grid"})["composition_or_arc"] == "card_grid"


def test_property_graph_signature_ignores_names_and_order():
    rng = random.Random(7)
    verbs = list(sfp.RELATIONS)
    for _ in range(200):
        nodes = [f"n{i}" for i in range(rng.randint(2, 6))]
        edges = [[rng.choice(nodes), rng.choice(verbs), rng.choice(nodes)] for _ in range(rng.randint(2, 8))]
        fresh = [f"z{i}" for i in range(len(nodes))]
        rng.shuffle(fresh)
        other = rename(edges, dict(zip(nodes, fresh)))
        rng.shuffle(other)
        assert sfp.graph_signature(edges) == sfp.graph_signature(other)


def test_direction_and_verb_change_signature():
    a = [["a", "causes", "b"], ["b", "causes", "c"]]
    assert sfp.graph_signature(a) != sfp.graph_signature([["a", "causes", "b"], ["c", "causes", "b"]])
    assert sfp.graph_signature(a) != sfp.graph_signature([["a", "blocks", "b"], ["b", "causes", "c"]])


@pytest.mark.parametrize("bad", ["x", [["a", "causes"]], [["a", "sparkles", "b"]], [[1, "causes", "b"]]])
def test_bad_relations(bad):
    with pytest.raises(AAError):
        sfp.parse_relations(bad)


def test_disguise_detected_across_vocabulary_and_aesthetics():
    a = {"surface": "neon river of money", "relations": RING}
    b = {"surface": "quiet granary ledger", "relations": rename(RING, {"cash": "grain", "runway": "winter", "spending": "bread"})}
    result = novelty.compare(a, b)
    assert result["verdict"] == "surface_disguise" and result["isomorphic_relations"]


def test_labels_only_is_flagged_and_little_data_is_insufficient():
    result = novelty.compare({"fingerprint": FP, "surface": "alpha"}, {"fingerprint": FP, "surface": "omega"})
    assert result["verdict"] == "surface_disguise"
    assert any("labels_only" in u for u in result["uncertainty"])
    assert novelty.compare({"surface": "a"}, {"surface": "b"})["verdict"] == "insufficient_evidence"


def test_property_compare_is_symmetric():
    rng = random.Random(3)

    def make():
        return {"surface": " ".join(rng.sample(["mapa", "river", "card", "seed", "tabla"], 3)),
                "fingerprint": {f: rng.choice(sfp.vocabulary(f)[:3]) for f in FINGERPRINT_FIELDS}}
    for _ in range(100):
        a, b = make(), make()
        assert novelty.compare(a, b)["verdict"] == novelty.compare(b, a)["verdict"]


def test_cliches_match_words_and_structure_not_substrings():
    rules = novelty.load_rules()
    hit = novelty.detect_cliches({"surface": "Logo con espiga dorada sobre verde"}, rules)
    assert "MC-001" in [h["rule"] for h in hit]
    assert novelty.detect_cliches({"surface": "Conectando el campo con el futuro"}, rules)
    assert novelty.detect_cliches({"surface": "overflowing inbox, novation clause"}, rules, "naming") == []
    structural = novelty.detect_cliches({"surface": "x", "fingerprint": FP}, rules, "ui")
    assert [h["rule"] for h in structural] == ["MC-004"]


def test_rules_file_is_well_formed():
    rules = novelty.load_rules()
    assert len({r["id"] for r in rules}) == len(rules)
    for rule in rules:
        assert re.fullmatch(r"MC-\d{3}", rule["id"])
        assert rule["level"] in {"primary", "secondary", "structural", "tool_habit"}
        assert set(rule["change_axes"]) <= set(FINGERPRINT_FIELDS)
        for field, values in rule.get("fingerprint", {}).items():
            assert set(values) <= set(sfp.vocabulary(field))


def test_missing_rules_is_an_error(tmp_path):
    with pytest.raises(AAError):
        novelty.load_rules(tmp_path / "nope.json")


def test_radar_history_batch_habits_and_no_score():
    event = {"id": "e", "surface": "old", "fingerprint": FP}
    history = [{**event, "id": f"e{i}"} for i in range(5)] + [{"fingerprint": {"composition_or_arc": "??"}}]
    report = novelty.radar([{"id": "c1", "surface": "new words", "fingerprint": FP},
                            {"id": "c2", "surface": "other words", "fingerprint": FP}], history, default=event)
    flags = report["candidates"][0]["flags"]
    assert {"matches_category_default", "repeats_within_batch", "repeats_history", "follows_tool_habits"} <= set(flags)
    assert report["distinct_structures"] == 1 and report["history_events_skipped"] == 1
    assert not any("score" in k or "creativ" in k for k in report)


def test_conventional_answer_is_not_pushed_away():
    report = novelty.radar([{"surface": "x", "fingerprint": FP}], default={"fingerprint": FP}, conventional_ok=True)
    assert novelty.generator_feedback(report) == []


def test_generator_feedback_never_leaks_rule_terms():
    rules = novelty.load_rules()
    terms = {sfp.fold(t) for r in rules for g in r.get("term_groups", []) for t in g}
    surface = " ".join(sorted(terms))
    report = novelty.radar([{"id": "c1", "surface": surface, "fingerprint": FP}], rules=rules)
    feedback = novelty.generator_feedback(report)
    assert feedback and set(feedback[0]["vary"]) <= set(FINGERPRINT_FIELDS)
    text = sfp.fold(json.dumps(feedback))
    assert not [t for t in terms if sfp.contains_term(text, t)]
    assert "MC-" not in json.dumps(feedback)


def test_generation_modules_never_touch_the_verifier():
    core = Path(novelty.__file__).parent
    for name in ("problem_frame", "divergence", "seed_engine"):
        path = core / f"{name}.py"
        if path.exists():
            source = path.read_text(encoding="utf-8")
            assert "meta_cliche" not in source
            assert not re.search(r"(import|from)[^\n]*\bnovelty\b", source)
    operators = core.parents[1] / "data" / "operators.json"
    if operators.exists():
        assert "meta_cliche" not in operators.read_text(encoding="utf-8")


def test_cli_check(tmp_path, capsys):
    candidates = tmp_path / "c.json"
    candidates.write_text(json.dumps([{"surface": "a", "fingerprint": FP}]), encoding="utf-8")
    history = tmp_path / "h.json"
    history.write_text("[]", encoding="utf-8")
    assert cli.main(["novelty", "check", "--candidates-json", str(candidates), "--history-json", str(history), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["disclaimer"]
    assert cli.main(["novelty", "check", "--candidates-json", str(tmp_path / "no.json"), "--json"]) == 4


def test_padding_the_graph_does_not_evade():
    result = novelty.compare({"surface": "a", "relations": RING},
                             {"surface": "b", "relations": RING + [["cash", "contains", "tax"]]})
    assert result["verdict"] == "surface_disguise" and result["contained_relations"]


def test_inverse_verb_is_the_same_edge():
    assert sfp.parse_relations([["b", "depends_on", "a"]]) == sfp.parse_relations([["a", "enables", "b"]])


def test_verb_swap_is_surfaced_as_ambiguous_not_hidden():
    swapped = RING[:2] + [["spending", "enables", "cash"]]
    report = novelty.radar([{"id": "c", "surface": "b", "fingerprint": FP, "relations": swapped}],
                           [{"id": "old", "surface": "a", "fingerprint": FP, "relations": RING}])
    assert "ambiguous_match" in report["candidates"][0]["flags"]
