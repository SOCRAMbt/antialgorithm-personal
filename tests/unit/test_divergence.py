import json
import re

import pytest

from aa_core import cli, divergence as dv, problem_frame as pf
from aa_core.schema import AAError

FRAME = pf.normalize({"objective": "reduce abandoned invoices for freelancers",
                      "components": ["invoice", "reminder", "client"]})


def hyp(i, **over):
    base = [("escrow", "client deposits payment before work starts", "invoice disappears into escrow release", "time"),
            ("peer", "other freelancers co-sign a public reliability record", "client reputation drives invoice speed", "agency"),
            ("split", "bill each milestone as a tiny separate charge", "smaller invoice lowers client approval friction", "boundary"),
            ("auto", "bank debit mandate collects on acceptance", "removes the reminder step for the client", "sequence")][i]
    out = {"id": base[0], "mechanism": base[1], "causal_link": base[2], "changed_dimension": base[3],
           "inverted_assumption": f"assumption number {i}", "estimated_p": 0.08}
    return {**out, **over}


def response(*hyps, mode="fast"):
    return {"default": {"solution": "email reminders", "assumptions": ["client forgets", "invoice comes after work"]},
            "hypotheses": list(hyps)}


def test_frame_accepts_objective_only_and_rejects_empty():
    frame = pf.normalize("sell more bread")
    assert frame["objective"] == "sell more bread" and frame["components"] == []
    assert pf.normalize(frame) == frame
    for bad in ({}, {"objective": "  "}, 3, {"objective": "x", "components": 4}):
        with pytest.raises(AAError):
            pf.normalize(bad)


def test_assumption_triage_spares_real_constraints():
    out = pf.triage_assumptions([
        {"text": "invoices are sent by email", "kind": "category_convention"},
        {"text": "tax id is mandatory", "kind": "real_constraint"},
        {"text": "clients forget", "kind": "unverified"},
        {"text": "users need receipts", "kind": "demonstrable_need"},
        "monthly billing"])
    assert [a["action"] for a in out] == ["question", "keep", "verify", "keep", "verify"]
    with pytest.raises(AAError):
        pf.triage_assumptions([{"text": "x", "kind": "vibe"}])


def test_contradictions_need_two_distinct_sides():
    good, errors = pf.check_contradictions([{"improve": "speed", "worsens": "trust"},
                                            {"improve": "speed", "worsens": "Speed"}, {"improve": "a"}])
    assert len(good) == 1 and len(errors) == 2


@pytest.mark.parametrize("objective,kw,mode", [
    ("make a standard login form", {}, "bypass_conventional"),
    ("quiero un formulario estándar", {}, "bypass_conventional"),
    ("something not standard for onboarding", {}, "fast"),
    ("dosage entry screen", {"risk": "high"}, "bypass_conventional"),
    ("name a tool", {}, "fast"),
    ("name a tool", {"force": "deep"}, "deep"),
])
def test_controller(objective, kw, mode):
    assert dv.choose_mode(pf.normalize(objective), **kw)["mode"] == mode


@pytest.mark.parametrize("mode", ["bypass_conventional", "fast", "deep"])
def test_generation_prompt_is_affirmative(mode):
    prompt = dv.build_prompt(FRAME, mode)["prompt"]
    assert not re.search(r"\b(not|never|avoid|don't|cliche|cliché)\b", prompt, re.I)


def test_valid_response_accepted_and_p_labelled_uncalibrated():
    report = dv.validate_response(FRAME, response(hyp(0), hyp(1), hyp(2), hyp(3)), "fast")
    assert report["valid"] and len(report["accepted"]) == 4
    assert all("estimated_p" not in h and h["verbalized_p_uncalibrated"] == 0.08 for h in report["accepted"])


def test_cosmetic_surface_ungrounded_and_malformed_are_rejected():
    report = dv.validate_response(FRAME, response(
        hyp(0),
        hyp(0, id="copy", inverted_assumption="something else"),
        hyp(1, changed_dimension="surface"),
        hyp(2, causal_link="it feels fresh"),
        hyp(3, estimated_p=True),
        "junk"), "fast")
    assert [h["id"] for h in report["accepted"]] == ["escrow"]
    assert len(report["rejected"]) == 5 and not report["valid"]


def test_validate_rejects_non_object():
    with pytest.raises(AAError):
        dv.validate_response(FRAME, [], "fast")


def test_counterfactual():
    scaffold = dv.counterfactual(FRAME, "navigate by process", "navigate by user goal")
    assert len(scaffold["questions"]) == 4
    answer = {"causal_difference": "entry point follows intent", "sustaining_assumption": "users know the steps",
              "lost_advantage": "audit order", "new_possibility": "skip irrelevant steps",
              "changed_dimension": "topology"}
    assert dv.check_counterfactual(answer)["valid"]
    assert not dv.check_counterfactual({**answer, "changed_dimension": "surface"})["valid"]
    assert not dv.check_counterfactual({**answer, "lost_advantage": ""})["valid"]
    with pytest.raises(AAError):
        dv.counterfactual(FRAME, "same", "Same")


def test_cli_frame_diverge_counterfactual(tmp_path, capsys, isolated_state, monkeypatch):
    # only this agent's modules: the others are built in parallel
    monkeypatch.setattr(cli, "MODULES", ("problem_frame", "divergence", "seed_engine"))
    def run(argv):
        code = cli.main(argv + ["--json"])
        return code, json.loads(capsys.readouterr().out)

    code, out = run(["frame", "--objective", "reduce abandoned invoices"])
    assert code == 0 and out["data"]["assumption_prompt"]
    code, out = run(["diverge", "--objective", "reduce abandoned invoices for freelancers"])
    assert code == 0 and out["mode_used"] == "fast"
    good = tmp_path / "r.json"
    good.write_text(json.dumps(response(hyp(0), hyp(1), hyp(2), hyp(3))), encoding="utf-8")
    ctx = tmp_path / "f.json"
    ctx.write_text(json.dumps(FRAME), encoding="utf-8")
    code, out = run(["diverge", "--context-json", str(ctx), "--response-json", str(good)])
    assert code == 0 and out["data"]["valid"]
    good.write_text("{nope", encoding="utf-8")
    assert run(["diverge", "--objective", "x", "--response-json", str(good)])[0] == 1
    code, out = run(["counterfactual", "--objective", "docs", "--decision", "by process", "--alternative", "by goal"])
    assert code == 0 and out["data"]["prompt"]
    assert run(["frame"])[0] == 1
    assert not isolated_state.exists()
