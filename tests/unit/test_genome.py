import argparse
from datetime import datetime, timedelta, timezone

import pytest

from aa_core import genome, ledger
from aa_core.schema import AAError

NOW = datetime(2026, 12, 30, tzinfo=timezone.utc)


def fp(aesthetic):
    return {
        "composition_or_arc": "card_grid",
        "root_metaphor_family": "machine",
        "aesthetic_philosophy": aesthetic,
        "device_or_rhetoric": "juxtaposition",
    }


def add(aesthetic="raw_brutalist", outcome="accepted", days=0, **extra):
    return ledger.add({
        "fingerprint": fp(aesthetic), "outcome": outcome,
        "ts": (NOW - timedelta(days=days)).isoformat(), **extra,
    })


def find(view, value, field="aesthetic_philosophy"):
    return next((a for a in view["affinities"] if a["field"] == field and a["value"] == value), None)


def test_contextual_positive_and_negative_do_not_average_out():
    add(context="editorial")
    add(outcome="rejected", attribution="context_mismatch", context="fintech")
    view = genome.build(now=NOW)
    assert genome.score(view, "aesthetic_philosophy", "raw_brutalist", "editorial") > 0
    assert genome.score(view, "aesthetic_philosophy", "raw_brutalist", "fintech") < 0
    assert genome.score(view, "aesthetic_philosophy", "raw_brutalist") > 0  # mismatch is not global dislike


def test_no_evidence_no_preference():
    add(outcome=None)
    add(outcome="abandoned")
    add(outcome="rejected", attribution="execution_error")
    assert genome.build(now=NOW)["affinities"] == []


def test_global_dislike_lowers_affinity_and_saturation_sets_cooldown():
    add(outcome="rejected", attribution="global_dislike")
    add("editorial_typographic", outcome="rejected", attribution="saturation", days=1)
    view = genome.build(now=NOW)
    assert find(view, "raw_brutalist")["score"] < 0
    assert find(view, "editorial_typographic")["score"] == 0 and find(view, "editorial_typographic")["cooldown_until"]
    later = genome.build(now=NOW + timedelta(days=30))
    assert find(later, "editorial_typographic") is None


def test_half_life_is_configurable_and_old_evidence_loses_confidence():
    add(days=90)
    default = find(genome.build(now=NOW), "raw_brutalist")
    fast = find(genome.build(now=NOW, half_life=(10, 20)), "raw_brutalist")
    assert default["confidence"] > fast["confidence"]
    assert default["confidence"] == pytest.approx(0.5 / 2.5)
    assert default["half_life_days"] == 90


def test_repeated_old_evidence_is_stable():
    for days in (100, 50, 1):
        add(days=days)
    assert find(genome.build(now=NOW), "raw_brutalist")["half_life_days"] == 180


def test_project_memory_stays_in_project_until_three_projects_or_promotion():
    add(project="a")
    add(project="b")
    assert find(genome.build(now=NOW), "raw_brutalist") is None
    assert find(genome.build("a", now=NOW), "raw_brutalist")["evidence_count"] == 1
    add(project="c")
    assert find(genome.build(now=NOW), "raw_brutalist")["evidence_projects"] == 3
    add("editorial_typographic", project="a", promote_to_global=True)
    assert find(genome.build(now=NOW), "editorial_typographic")


def test_closed_project_decays_fast():
    add(project="a")
    before = find(genome.build("a", now=NOW), "raw_brutalist")["confidence"]
    ledger.close_project("a", when=NOW - timedelta(days=28))
    assert find(genome.build("a", now=NOW), "raw_brutalist")["confidence"] < before / 2


def test_suggest_reserves_exploration_and_honours_avoid_rule():
    for _ in range(3):
        add("raw_brutalist")
    ledger.set_preference("avoid.aesthetic_philosophy", "restrained_luxury")
    values = ["raw_brutalist", "editorial_typographic", "restrained_luxury", "natural_organic"]
    picks = genome.suggest("aesthetic_philosophy", values, n=3, epsilon=0.25, seed=1, now=NOW)["suggestions"]
    assert picks[0] == {"value": "raw_brutalist", "mode": "exploit"}
    assert sum(p["mode"] == "exploration" for p in picks) >= 1
    assert "restrained_luxury" not in [p["value"] for p in picks]
    none = genome.suggest("aesthetic_philosophy", values, n=2, epsilon=0, seed=1, now=NOW)["suggestions"]
    assert all(p["mode"] != "exploration" for p in none)


@pytest.mark.parametrize("kwargs", [{"epsilon": 2}, {"epsilon": float("nan")}, {"n": 0}])
def test_suggest_rejects_bad_parameters(kwargs):
    with pytest.raises(AAError):
        genome.suggest("aesthetic_philosophy", ["a"], **kwargs)


def test_cli_build_writes_file_but_not_under_incognito(isolated_state):
    add()
    parser = argparse.ArgumentParser()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    common.add_argument("--project")
    common.add_argument("--incognito", action="store_true")
    genome.register(parser.add_subparsers(), common)
    args = parser.parse_args(["genome", "build", "--incognito"])
    assert args.handler(args)["persisted"] is False
    assert not (isolated_state / "genome.json").exists()
    args = parser.parse_args(["genome", "build"])
    assert args.handler(args)["persisted"] is True
    assert (isolated_state / "genome.json").exists()
    args = parser.parse_args(["genome", "inspect"])
    assert args.handler(args)["affinities"]
