import argparse
import json

import pytest

from aa_core import ledger, store
from aa_core.paths import state_dir
from aa_core.schema import AAError

FP = {
    "composition_or_arc": "card_grid",
    "root_metaphor_family": "machine",
    "aesthetic_philosophy": "raw_brutalist",
    "device_or_rhetoric": "juxtaposition",
}


def run(*argv):
    parser = argparse.ArgumentParser()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    common.add_argument("--project")
    common.add_argument("--incognito", action="store_true")
    ledger.register(parser.add_subparsers(dest="command"), common)
    args = parser.parse_args(list(argv))
    return args.handler(args)


def test_state_dir_follows_env(isolated_state):
    assert state_dir() == isolated_state


def test_add_and_read_back():
    event = ledger.add({"project": "Acme", "fingerprint": FP, "outcome": "accepted", "summary": "ñandú"})
    assert event["id"] and event["ts"] and event["project"] == "acme"
    assert ledger.events("acme") == [{k: v for k, v in event.items() if k != "persisted"}]


def test_incognito_writes_nothing(isolated_state):
    event = ledger.add({"summary": "secret"}, incognito=True)
    assert event["persisted"] is False
    assert not isolated_state.exists()
    assert ledger.events() == []
    assert not isolated_state.exists()


def test_edit_supersedes_and_keeps_history():
    first = ledger.add({"project": "a", "fingerprint": FP, "outcome": "accepted"})
    second = ledger.edit(first["id"], {"outcome": "rejected", "attribution": "global_dislike"})
    assert second["supersedes"] == first["id"] and second["ts"] == first["ts"]
    assert [e["id"] for e in ledger.events()] == [second["id"]]
    assert len(ledger.events(include_superseded=True)) == 2


def test_export_import_round_trip(tmp_path, monkeypatch):
    ledger.add({"project": "a", "summary": "one"})
    ledger.set_preference("language", "es-AR")
    ledger.set_preference("tone", "dry", project="a")
    bundle = ledger.export_bundle()
    monkeypatch.setenv("AA_STATE_HOME", str(tmp_path / "other"))
    result = ledger.import_bundle(bundle)
    assert result["events_added"] == 1
    assert ledger.import_bundle(bundle)["events_added"] == 0
    assert ledger.preferences("a") == {"language": "es-AR", "tone": "dry"}
    assert ledger.preferences() == {"language": "es-AR"}


def test_import_v1_history_has_no_outcome_and_is_idempotent(tmp_path):
    old = tmp_path / "history.jsonl"
    lines = [
        {"date": "2026-01-02", "type": "seed", "kind": "visual", "seed": {"method": "x-ray"}},
        {"date": "2026-01-03", "type": "move", "move": "poster: blue ground"},
        {"date": "2026-01-03", "type": "move", "move": "poster: blue ground"},
    ]
    old.write_bytes(("\ufeff" + "".join(json.dumps(x) + "\r\n" for x in lines) + "garbage\r\n").encode("utf-8"))
    result = ledger.import_v1(old)
    assert (result["events_added"], result["skipped_lines"]) == (3, 1)
    assert ledger.import_v1(old)["events_added"] == 0
    events = ledger.events()
    assert all(e["outcome"] is None and e["source"] == "antialgorithm-v1" for e in events)
    assert events[0]["surface"] == {"kind": "visual", "seed": {"method": "x-ray"}}
    assert old.exists()


def test_cli_add_inspect_forget(tmp_path):
    fp = tmp_path / "fp.json"
    fp.write_text(json.dumps(FP), encoding="utf-8")
    added = run("ledger", "add", "--fp-json", str(fp), "--outcome", "accepted", "--project", "a")
    assert run("ledger", "inspect", "--project", "a")["count"] == 1
    assert run("memory", "inspect")["projects"]["a"]["events"] == 1
    assert run("ledger", "forget", "--event", added["event"]["id"])["events_removed"] == 1
    assert run("ledger", "inspect")["count"] == 0


def test_cli_memory_edit_prefer_export_import(tmp_path):
    event = run("ledger", "add", "--outcome", "accepted", "--summary", "s")["event"]
    edited = run("memory", "edit", "--event", event["id"], "--summary", "t")
    assert edited["event"]["summary"] == "t"
    run("memory", "prefer", "--key", "language", "--value", "es-AR")
    out = tmp_path / "bundle.json"
    run("memory", "export", "--out", str(out))
    with pytest.raises(AAError):
        run("memory", "export", "--out", str(out))
    assert run("memory", "import", str(out))["events_added"] == 0
    run("memory", "prefer", "--key", "language", "--unset")
    assert run("memory", "inspect")["preferences"] == {}


def test_cli_incognito_add_and_blocked_writes(isolated_state):
    result = run("ledger", "add", "--summary", "x", "--incognito")
    assert result["event"]["persisted"] is False and result["warnings"]
    for argv in (
        ("memory", "prefer", "--key", "a", "--value", "b"),
        ("memory", "forget", "--all"),
        ("memory", "close-project", "--project", "a"),
    ):
        with pytest.raises(AAError):
            run(*argv, "--incognito")
    assert not isolated_state.exists()


def test_store_atomic_write_leaves_no_temp(isolated_state):
    with store.locked():
        store.write_json(isolated_state / "x.json", {"a": 1})
    assert store.read_json(isolated_state / "x.json", None) == {"a": 1}
    assert not list(isolated_state.glob("*.tmp"))
