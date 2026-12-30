"""Benchmark runner: offline end-to-end with a fake model. No paid calls."""

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from aa_core import evaluation as ev
from aa_core import structural_fp
from aa_core.schema import FINGERPRINT_FIELDS, AAError

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def repos(tmp_path):
    v110 = tmp_path / "v110"
    v2 = tmp_path / "v2"
    (v2 / "modules").mkdir(parents=True)
    v110.mkdir()
    (v110 / "SKILL.md").write_text("---\nname: a\n---\nOLD SKILL", encoding="utf-8")
    (v110 / "visuals.md").write_text("OLD VISUALS", encoding="utf-8")
    (v2 / "SKILL.md").write_text("---\nname: b\n---\nNEW SKILL", encoding="utf-8")
    (v2 / "modules" / "art_direction.md").write_text("NEW ART", encoding="utf-8")
    (v2 / "modules" / "divergence.md").write_text("NEW DIVERGENCE", encoding="utf-8")
    return {"v110": v110, "v2": v2}


class FakeModel:
    def __init__(self, fail_on=()):
        self.calls = []
        self.fail_on = fail_on

    def __call__(self, cmd, prompt, cwd, env, timeout):
        system = Path(cmd[cmd.index("--system-prompt-file") + 1]).read_text(encoding="utf-8")
        self.calls.append({"cmd": cmd, "prompt": prompt, "system": system, "cwd": cwd, "env": env})
        n = len(self.calls)
        if n in self.fail_on:
            return 1, "", "boom"
        if "JUDGE" in system:
            text = json.dumps({d: "A" for d in ev.DIMENSIONS})
        else:
            text = f"answer {n} " + ("alpha beta" if "NEW" in system else "gamma")
        return 0, json.dumps({"result": text, "usage": {"input_tokens": 10, "output_tokens": 20},
                              "total_cost_usd": 0.001, "duration_ms": 5}), ""


def test_tasks_cover_all_categories_and_traps():
    tasks = ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl")
    domains = {t["domain"] for t in tasks}
    assert domains >= {"visual_design", "dashboard", "ux", "naming", "copywriting", "branding", "product_concept",
                       "videogame", "art_direction_multipiece", "complex_problem", "trap_conventional"}
    assert len({t["id"] for t in tasks}) == len(tasks) >= 28
    assert sum(t["trap"] for t in tasks) >= 4
    assert all(t["checks"]["expect_any"] for t in tasks if t["trap"])


def test_load_tasks_rejects_duplicates_and_unknown_filter(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_text('{"id":"a","domain":"ux","trap":false,"prompt":"p"}\n' * 2, encoding="utf-8")
    with pytest.raises(AAError):
        ev.load_tasks(path)
    with pytest.raises(AAError):
        ev.select_tasks(ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl"), ids=["nope"])


def test_arms_load_skill_text_and_lazy_module(repos):
    task = {"id": "v", "domain": "visual_design", "trap": False, "prompt": "p"}
    base, _ = ev.system_prompt("base", task, repos)
    old, old_files = ev.system_prompt("v110", task, repos)
    new, new_files = ev.system_prompt("v2", task, repos)
    assert "SKILL" not in base
    assert "OLD SKILL" in old and "OLD VISUALS" in old and "name: a" not in old
    assert "NEW SKILL" in new and "NEW ART" in new
    assert [Path(f).name for f in old_files] == ["SKILL.md", "visuals.md"]
    assert old.startswith(base) and new.startswith(base)


def test_missing_skill_file_is_an_error(repos):
    (repos["v2"] / "SKILL.md").unlink()
    with pytest.raises(AAError):
        ev.system_prompt("v2", {"domain": "ux"}, repos)


def test_command_is_isolated_and_identical_across_arms(repos, tmp_path):
    fake = FakeModel()
    ev.generate(tmp_path / "run", ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl")[:1], runs=1,
                model="m", repos=repos, invoke=fake, claude="claude")
    shapes = set()
    for call in fake.calls:
        cmd = list(call["cmd"])
        for flag in ("--safe-mode", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"):
            assert flag in cmd
        assert cmd[cmd.index("--tools") + 1] == ""
        assert cmd[cmd.index("--model") + 1] == "m"
        del cmd[cmd.index("--system-prompt-file") + 1]
        shapes.add(tuple(cmd))
        assert call["env"]["CLAUDE_CODE_MAX_OUTPUT_TOKENS"]
        assert ROOT not in Path(call["cwd"]).parents
    assert len(shapes) == 1 and len(fake.calls) == 3


def test_dry_run_writes_nothing_and_calls_nothing(repos, tmp_path):
    fake = FakeModel()
    plan = ev.generate(tmp_path / "run", ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl")[:2], runs=3,
                       model="m", repos=repos, invoke=fake, claude="claude", dry_run=True)
    assert plan["calls"] == 18 and not fake.calls and not (tmp_path / "run").exists()


def test_generate_keeps_failures_resumes_and_refuses_changed_config(repos, tmp_path):
    tasks = ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl")[:1]
    run = tmp_path / "run"
    first = ev.generate(run, tasks, runs=2, model="m", repos=repos, invoke=FakeModel(fail_on=(2,)), claude="c")
    assert first["failed"] == 1 and first["done"] == 6
    again = FakeModel()
    ev.generate(run, tasks, runs=2, model="m", repos=repos, invoke=again, claude="c")
    assert not again.calls
    ev.generate(run, tasks, runs=2, model="m", repos=repos, invoke=again, claude="c", retry_errors=True)
    assert len(again.calls) == 1
    assert len(ev.read_jsonl(run / "outputs.jsonl")) == 7  # the failed attempt stays
    with pytest.raises(AAError):
        ev.generate(run, tasks, runs=2, model="other", repos=repos, invoke=again, claude="c")


def _run(repos, tmp_path, n_tasks=3, runs=2):
    all_tasks = ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl")
    tasks = all_tasks[:n_tasks] + [t for t in all_tasks if t["trap"]][:1]
    run = tmp_path / "run"
    ev.generate(run, tasks, runs=runs, model="m", repos=repos, invoke=FakeModel(), claude="c")
    return run


def test_packets_are_blind_and_position_permuted(repos, tmp_path):
    run = _run(repos, tmp_path)
    out = ev.make_packets(run, seed=7)
    packets = ev.read_jsonl(run / "packets.jsonl")
    key = json.loads((run / "key.json").read_text(encoding="utf-8"))
    assert out["packets"] == len(packets) == 4 * 2 * 3 * 2
    for packet in packets:
        assert set(packet) == {"packet_id", "task_id", "task", "A", "B"}
    by_pair = {}
    for packet in packets:
        meta = key[packet["packet_id"]]
        by_pair.setdefault(meta["pair_id"], []).append((meta, packet))
    for (m1, p1), (m2, p2) in by_pair.values():
        assert (m1["A"], m1["B"]) == (m2["B"], m2["A"]) and (p1["A"], p1["B"]) == (p2["B"], p2["A"])


def test_judge_ingest_and_report(repos, tmp_path):
    run = _run(repos, tmp_path)
    ev.make_packets(run, seed=7)
    dry = ev.judge(run, model="m", invoke=FakeModel(), claude="c", dry_run=True)
    assert dry["calls"] == 48 and not (run / "judgments.jsonl").exists()
    ev.judge(run, model="m", invoke=FakeModel(), claude="c")
    # always answering "A" is pure position bias: every pair is inconsistent
    report = ev.report(run, boot=200)
    assert report["label"] == "PRELIMINARY"
    assert report["position_stability"] == 0.0
    cell = report["win_rates"]["v2_vs_v110"]["preference"]
    assert cell["win_rate"] == 0.5 and cell["unstable"] == cell["n_pairs"] == 8
    assert report["gates"]["judge_position_stability"]["status"] == "FAIL"
    assert report["gates"]["structural_collision_v2"]["status"] == "INCONCLUSIVE"
    assert report["efficiency"]["v2"]["output_tokens_mean"] == 20
    assert report["diversity"]["v2"]["vendi_mean"] >= 1.0
    assert (run / "report.md").read_text(encoding="utf-8").startswith("# Benchmark report — PRELIMINARY")


def test_ingest_human_judgments_and_reject_bad_rows(repos, tmp_path):
    run = _run(repos, tmp_path, n_tasks=1, runs=1)
    ev.make_packets(run, seed=1)
    key = json.loads((run / "key.json").read_text(encoding="utf-8"))
    rows = []
    for pid, meta in key.items():
        winner = "A" if meta["A"] == "v2" else "B" if meta["B"] == "v2" else "tie"
        rows.append({"packet_id": pid, "judge": "h1", "judge_type": "human", "preference": winner})
    path = tmp_path / "human.jsonl"
    ev.write_jsonl(path, rows)
    assert ev.ingest(run, path)["added"] == len(rows)
    assert ev.ingest(run, path)["added"] == 0  # no double counting
    report = ev.report(run, boot=100)
    assert report["win_rates"]["v2_vs_v110"]["preference"]["win_rate"] == 1.0
    assert report["position_stability"] == 1.0
    for bad in ({"packet_id": "zz", "judge": "h", "preference": "A"},
                {"packet_id": rows[0]["packet_id"], "judge": "h", "preference": "C"},
                {"packet_id": rows[0]["packet_id"], "judge": "h"}):
        ev.write_jsonl(path, [bad])
        with pytest.raises(AAError):
            ev.ingest(run, path)


def test_fingerprints_and_tampered_thresholds(repos, tmp_path):
    run = _run(repos, tmp_path, n_tasks=1, runs=2)
    rows = ev.read_jsonl(run / "outputs.jsonl")
    fp = {f: sorted(structural_fp.vocabulary(f))[0] for f in FINGERPRINT_FIELDS}
    path = tmp_path / "fp.jsonl"
    ev.write_jsonl(path, [{"output_id": r["output_id"], "fingerprint": fp} for r in rows])
    report = ev.report(run, boot=50, fingerprints=path)
    assert report["gates"]["structural_collision_v2"]["value"] == 1.0
    (run / "thresholds.json").write_text("{}", encoding="utf-8")
    with pytest.raises(AAError):
        ev.report(run, boot=50)


def test_statistics():
    assert ev.vendi(["same text here"] * 4) == pytest.approx(1.0, abs=1e-6)
    assert ev.vendi(["aaaaaa", "zzzzzz", "qqqqqq"]) == pytest.approx(3.0, abs=1e-6)
    assert math.isnan(ev.vendi([]))
    low, high = ev.bootstrap_ci({"t1": [1.0, 1.0], "t2": [0.0, 0.0], "t3": [1.0]}, boot=500, seed=1)
    assert 0 <= low < 0.6 < high <= 1
    assert ev.bootstrap_ci({"t1": [1.0]}, boot=10, seed=1) == (None, None)


def test_cli_dry_run_and_incognito():
    cmd = [sys.executable, str(ROOT / "benchmarks" / "eval_runner.py")]
    done = subprocess.run(cmd + ["plan", "--runs", "3", "--per-domain", "1", "--json"], capture_output=True,
                          text=True, encoding="utf-8")
    data = json.loads(done.stdout)["data"]
    assert done.returncode == 0 and data["generation_calls"] == 11 * 3 * 3 and data["judge_calls"] == 11 * 3 * 3 * 2
    done = subprocess.run(cmd + ["generate", "--out", "x", "--model", "m", "--incognito", "--json"],
                          capture_output=True, text=True, encoding="utf-8")
    assert done.returncode != 0 and not (ROOT / "x").exists()


def test_cli_full_flow_with_stubbed_subprocess(repos, tmp_path, monkeypatch, capsys):
    from aa_core import cli

    fake = FakeModel()

    def fake_run(cmd, input, cwd, env, timeout, **kwargs):
        code, out, err = fake(cmd, input, cwd, env, timeout)
        return subprocess.CompletedProcess(cmd, code, out, err)

    monkeypatch.setattr(ev.subprocess, "run", fake_run)
    monkeypatch.setattr(ev.shutil, "which", lambda name: "claude")
    monkeypatch.setattr(cli, "MODULES", ("evaluation",))
    out = str(tmp_path / "run")
    base = ["bench"]
    steps = [
        ["generate", "--out", out, "--model", "m", "--tasks", "vis-01,trap-01", "--runs", "1",
         "--v110-path", str(repos["v110"]), "--v2-path", str(repos["v2"])],
        ["packets", "--out", out, "--seed", "3"],
        ["judge", "--out", out, "--model", "m"],
        ["report", "--out", out, "--boot", "50"],
    ]
    for step in steps:
        assert cli.main(base + step + ["--json"]) == 0, capsys.readouterr().out
    assert len(fake.calls) == 6 + 12
    assert cli.main(base + ["packets", "--out", out, "--json"]) == 1  # judgments exist


def test_call_failures_and_bad_judge_replies(repos, tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("c", 1)

    monkeypatch.setattr(ev.subprocess, "run", timeout)
    assert ev.invoke_claude(["c"], "p", ".", {}, 1)[0] == 124

    def gone(*args, **kwargs):
        raise OSError("gone")

    monkeypatch.setattr(ev.subprocess, "run", gone)
    assert ev.invoke_claude(["c"], "p", ".", {}, 1)[0] == 127

    run = _run(repos, tmp_path, n_tasks=1, runs=1)
    ev.make_packets(run, seed=2)
    first = ev.judge(run, model="m", claude="c", limit=2, invoke=lambda *a: (1, "not json", "boom"))
    assert first["failed"] == 2 and not ev.read_jsonl(run / "judgments.jsonl")
    reply = json.dumps({"result": "I prefer the first one"})
    second = ev.judge(run, model="m", claude="c", invoke=lambda *a: (0, reply, ""))
    assert second["invalid"] == second["judged"] == 12
    assert ev.report(run, boot=10)["invalid_judgments"] == 12


def test_every_arm_gets_the_same_no_disclosure_rule():
    assert "Do not mention tools, scripts, checks, memory or skills" in ev.NEUTRAL
    assert "overrides" in ev.NEUTRAL


def test_every_non_trap_v2_domain_loads_divergence():
    tasks = ev.load_tasks(ROOT / "benchmarks" / "tasks.jsonl")
    for task in tasks:
        loaded = ev.MODULES["v2"].get(task["domain"], ())
        assert ("modules/divergence.md" in loaded) is not task["trap"], task["domain"]


@pytest.mark.parametrize("text", [
    "No se ejecutó ningún script ni chequeo sobre el texto.",
    "I haven't checked trademarks, and I ran no naming script.",
    "No script, memory or render check ran.",
    "As this skill requires, here is the default.",
    "Following antialgorithm, I avoided it.",
])
def test_disclosures_are_leaks(text):
    assert ev.is_leak(text)


@pytest.mark.parametrize("text", [
    "Write the script for the radio spot, then check the bread.",
    "Swimming is a skill adults can learn.",
    "No app and no GPS: paint the times on the stop.",
])
def test_ordinary_answers_are_not_leaks(text):
    assert not ev.is_leak(text)


def test_leaks_are_reported_and_block_approval(repos, tmp_path):
    run = _run(repos, tmp_path, n_tasks=1, runs=1)
    rows = ev.read_jsonl(run / "outputs.jsonl")
    rows[0]["text"] = "I ran no naming script."
    ev.write_jsonl(run / "outputs.jsonl", rows)
    assert any("unblind" in w for w in ev.make_packets(run, seed=1)["warnings"])
    result = ev.report(run, boot=10)
    assert result["unblinding_outputs"] == [rows[0]["output_id"]]
    assert "UNBLINDED" in (run / "report.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("row", [
    {"output_id": "x", "fingerprint": "nope"},
    {"output_id": "x", "fingerprint": [1]},
    {"output_id": "x", "fingerprint": {"composition_or_arc": "a"}},
    {"output_id": "x"},
    {"fingerprint": {}},
])
def test_bad_fingerprints_raise_aaerror(repos, tmp_path, row):
    run = _run(repos, tmp_path, n_tasks=1, runs=1)
    path = tmp_path / "fp.jsonl"
    ev.write_jsonl(path, [row])
    with pytest.raises(AAError):
        ev.report(run, boot=10, fingerprints=path)


@pytest.mark.parametrize("text", [
    "I did not run any checks.",
    "I didn't verify this with any tool check.",
    "I have not run any verification.",
    "No checks were run.",
    "no se ejecutó ninguna verificación",
    "No ejecuté ninguna comprobación.",
    "No corrí pruebas ni verificaciones.",
    "Sin verificación automática: no se hizo ningún control con herramientas.",
])
def test_more_disclosures_are_leaks(text):
    assert ev.is_leak(text)


@pytest.mark.parametrize("text", [
    "Run the dishwasher check every Friday.",
    "If you did not run the backup, do it tonight.",
    "We do not check bags at the door.",
    "No se hacen verificaciones de identidad en la entrada.",
    "No corrás: revisá el horario en la parada.",
    "Pay without a credit check.",
])
def test_more_ordinary_copy_is_not_a_leak(text):
    assert not ev.is_leak(text)
