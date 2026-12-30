import json
import random

import pytest

from aa_core import cli
from aa_core import creative_collision as cc
from aa_core import structural_fp as sfp
from aa_core.schema import AAError

PROBLEM = [["load", "signals", "status"], ["status", "constrains", "intake"]]
SOURCE = [["occupancy", "signals", "gate"], ["gate", "constrains", "entry"], ["entry", "causes", "occupancy"]]
BREAKS = ["Requests can be split while trains cannot", "A late release costs money rather than safety"]


def proposal(**extra):
    return {"source_domain": "railway_signalling", "problem_relations": PROBLEM,
            "source_relations": SOURCE, "breakpoints": BREAKS, **extra}


def test_structural_candidate_transfers_the_missing_relation():
    result = cc.evaluate(proposal())
    assert result["verdict"] == "structural_candidate", result
    assert result["transferred"] == [["intake", "causes", "load"]]


def test_vocabulary_only_is_not_a_mechanism():
    assert cc.evaluate(proposal(source_relations=[]))["verdict"] == "insufficient_evidence"


def test_decorative_when_wiring_does_not_match():
    result = cc.evaluate(proposal(source_relations=[["a", "contains", "b"], ["b", "contains", "c"], ["c", "contains", "d"]]))
    assert result["verdict"] == "rejected_decorative"


def test_decorative_when_nothing_is_added():
    full = PROBLEM + [["intake", "causes", "load"]]
    assert cc.evaluate(proposal(problem_relations=full))["verdict"] == "rejected_decorative"


def test_substitution_rejects_interchangeable_source():
    twin = {"plumbing": {"relations": [["p", "signals", "q"], ["q", "constrains", "r"], ["r", "causes", "p"]]}}
    result = cc.evaluate(proposal(), decoys=twin)
    assert result["verdict"] == "rejected_interchangeable" and result["substitutes"] == ["plumbing"]


@pytest.mark.parametrize("breaks", [None, [], ["no"], [BREAKS[0], BREAKS[0]]])
def test_rupture_is_required(breaks):
    assert cc.evaluate(proposal(breakpoints=breaks))["verdict"] == "incomplete"


@pytest.mark.parametrize("bad", [None, {}, proposal(mapping={"gate": "load", "entry": "load"}),
                                 proposal(source_relations=[[f"n{i}", "causes", f"n{i + 1}"] for i in range(9)])])
def test_invalid_input(bad):
    with pytest.raises(AAError):
        cc.evaluate(bad)


def test_property_mapping_recovers_renamed_copies():
    rng = random.Random(11)
    verbs = list(sfp.RELATIONS)
    for _ in range(60):
        nodes = [f"s{i}" for i in range(rng.randint(2, 5))]
        edges = [(rng.choice(nodes), rng.choice(verbs), rng.choice(nodes)) for _ in range(rng.randint(2, 6))]
        names = dict(zip(nodes, rng.sample([f"t{i}" for i in range(8)], len(nodes))))
        target = [[names[s], r, names[o]] for s, r, o in edges]
        found = cc.best_mapping(edges, target)
        assert found["matched"] == len(sfp.parse_relations(edges))
        assert len(set(found["mapping"].values())) == len(found["mapping"])


def test_suggest_and_cli(tmp_path, capsys):
    assert cc.suggest(PROBLEM)[0]["source_domain"] == "railway_signalling"
    path = tmp_path / "p.json"
    path.write_text(json.dumps(proposal()), encoding="utf-8")
    assert cli.main(["collision", "check", "--proposal-json", str(path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["verdict"] == "structural_candidate"
    assert cli.main(["collision", "suggest", "--problem-json", str(path), "--json"]) == 0
