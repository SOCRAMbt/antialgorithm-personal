import json

import pytest

from aa_core import cli, seed_engine as se
from aa_core.problem_frame import normalize
from aa_core.schema import AAError

RICH = normalize({"objective": "reduce abandoned invoices for freelancers",
                  "components": ["invoice", "reminder", "client", "payment link"],
                  "contradictions": [{"improve": "firm reminders", "worsens": "client goodwill"}]})
THIN = normalize({"objective": "name a file comparison tool"})


@pytest.mark.parametrize("rng_seed", range(25))
def test_properties_hold_for_any_rng_seed(rng_seed):
    for frame in (RICH, THIN):
        run = se.generate(frame, k=3, rng_seed=rng_seed)
        assert run == se.generate(frame, k=3, rng_seed=rng_seed)
        ids = [s["id"] for s in run["seeds"]]
        assert len(set(ids)) == 3
        assert len({s["dimension"] for s in run["seeds"]}) == 3
        assert all("{" not in s["move"] for s in run["seeds"])


def test_rich_is_closed_world_and_thin_gets_perturbation():
    rich = se.generate(RICH, rng_seed=1)
    assert rich["richness"] == "rich" and rich["perturbation"] is None
    assert all(s["family"] != "oblique" for s in rich["seeds"])
    thin = se.generate(THIN, rng_seed=1)
    assert thin["richness"] == "thin" and thin["perturbation"]


def test_missing_rng_seed_is_reported_and_replayable():
    run = se.generate(RICH)
    assert se.generate(RICH, rng_seed=run["rng_seed"]) == run


def _answer(seed, **over):
    base = {"seed_id": seed["id"], "causal_anchor": "the invoice reaches the client later",
            "changed_dimension": seed["dimension"], "structural_change": "payment moves before delivery",
            "feasible": True, "violated_constraints": []}
    return {**base, **over}


def test_kill_switch_drops_infertile_and_replaces():
    run = se.generate(RICH, rng_seed=7)
    a, b, c = run["seeds"]
    answers = [_answer(a), _answer(b, changed_dimension="surface"), _answer(c, causal_anchor="vibes")]
    verdict = se.fertility(RICH, run, answers)
    assert [s["id"] for s in verdict["alive"]] == [a["id"]]
    assert {d["seed_id"] for d in verdict["dead"]} == {b["id"], c["id"]}
    nxt = se.generate(RICH, rng_seed=7, exclude=verdict["exclude"])
    assert nxt["seeds"][0]["id"] == a["id"]
    assert not {b["id"], c["id"]} & {s["id"] for s in nxt["seeds"]}


def test_unanswered_infeasible_and_constraint_breaking_seeds_die():
    run = se.generate(RICH, rng_seed=3)
    a, b, _ = run["seeds"]
    verdict = se.fertility(RICH, run, [_answer(a, feasible="yes"), _answer(b, violated_constraints=["budget"])])
    assert not verdict["alive"] and len(verdict["dead"]) == 3
    assert verdict["all_infertile"]


def test_bad_k_and_bad_catalog(tmp_path):
    with pytest.raises(AAError):
        se.generate(RICH, k=0)
    bad = tmp_path / "ops.json"
    bad.write_text("{}", encoding="utf-8")
    with pytest.raises(AAError):
        se.load_catalog(bad)


def test_cli_seed_roundtrip(tmp_path, capsys, isolated_state, monkeypatch):
    # only this agent's modules: the others are built in parallel
    monkeypatch.setattr(cli, "MODULES", ("problem_frame", "divergence", "seed_engine"))
    frame = tmp_path / "frame.json"
    frame.write_text(json.dumps(RICH), encoding="utf-8-sig")
    base = ["seed", "--context-json", str(frame), "--rng-seed", "5", "--json"]
    assert cli.main(base) == 0
    data = json.loads(capsys.readouterr().out)["data"]
    answers = tmp_path / "a.json"
    answers.write_text(json.dumps({"responses": [_answer(s) for s in data["seeds"]]}), encoding="utf-8")
    assert cli.main(base + ["--fertility-json", str(answers)]) == 0
    assert len(json.loads(capsys.readouterr().out)["data"]["alive"]) == 3
    assert not isolated_state.exists()
    assert cli.main(["seed", "--context-json", str(frame), "--fertility-json", str(answers), "--json"]) == 1
