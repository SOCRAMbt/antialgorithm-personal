import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from aa_core import genome, ledger, paths, store
from aa_core.schema import AAError

SRC = str(Path(__file__).resolve().parents[2] / "src")
FP = {
    "composition_or_arc": "card_grid",
    "root_metaphor_family": "machine",
    "aesthetic_philosophy": "raw_brutalist",
    "device_or_rhetoric": "juxtaposition",
}


def all_bytes(root: Path) -> bytes:
    return b"".join(p.read_bytes() for p in root.rglob("*") if p.is_file())


def seed_two_projects():
    ledger.add({"project": "secretco", "fingerprint": FP, "outcome": "accepted",
                "summary": "SECRET-SUMMARY", "context": "SECRET-CONTEXT"})
    ledger.add({"project": "other", "summary": "keep-me"})
    ledger.set_preference("tone", "SECRET-TONE", project="secretco")
    genome.rebuild()


@pytest.mark.parametrize("bad", [
    "../x", "..", "a/b", "a\\b", "C:\\x", "/etc", "", " a", "a.", "con", "NUL.txt", "a\x00b", "x" * 65, "é", 5,
])
def test_project_id_traversal_rejected(bad, isolated_state):
    with pytest.raises(AAError):
        ledger.add({"project": bad, "summary": "s"})
    with pytest.raises(AAError):
        ledger.set_preference("k", "v", project=bad)
    with pytest.raises(AAError):
        paths.project_file(bad)
    assert not isolated_state.exists()


def test_projects_are_isolated():
    seed_two_projects()
    assert [e["summary"] for e in ledger.events("other")] == ["keep-me"]
    assert ledger.preferences("other") == {}
    for payload in (ledger.export_bundle("other"), genome.build("other"), ledger.overview("other")):
        text = json.dumps(payload)
        assert "SECRET" not in text and "secretco" not in text


def test_event_of_other_project_cannot_be_edited_or_forgotten():
    event = ledger.add({"project": "a", "summary": "s"})
    with pytest.raises(AAError):
        ledger.edit(event["id"], {"summary": "t"}, project="b")
    with pytest.raises(AAError):
        ledger.forget(project="b", event_id=event["id"])
    assert len(ledger.events("a")) == 1


def test_forget_project_is_physical_including_derived_and_leftovers(isolated_state):
    seed_two_projects()
    (isolated_state / "ledger.jsonl.abc.tmp").write_text("SECRET-TMP", encoding="utf-8")
    (isolated_state / "ledger.jsonl.bak").write_text("SECRET-BAK", encoding="utf-8")
    (isolated_state / "backups").mkdir()
    (isolated_state / "backups" / "ledger-old.jsonl").write_text("SECRET-BACKUP", encoding="utf-8")
    ledger.forget(project="secretco")
    data = all_bytes(isolated_state)
    assert b"SECRET" not in data and b"secretco" not in data
    assert b"keep-me" in data
    assert not paths.project_file("secretco").exists()


def test_forget_event_removes_whole_edit_chain(isolated_state):
    first = ledger.add({"summary": "SECRET-ONE", "fingerprint": FP, "outcome": "accepted"})
    second = ledger.edit(first["id"], {"summary": "SECRET-TWO"})
    ledger.forget(event_id=second["id"])
    assert b"SECRET" not in all_bytes(isolated_state)


def test_forget_before_and_all(isolated_state):
    ledger.add({"summary": "SECRET-OLD", "ts": "2020-01-01T00:00:00Z"})
    ledger.add({"summary": "new"})
    assert ledger.forget(before="2021-01-01")["events_removed"] == 1
    assert b"SECRET" not in all_bytes(isolated_state)
    ledger.set_preference("k", "SECRET-PREF")
    ledger.forget(everything=True)
    assert b"SECRET" not in all_bytes(isolated_state) and ledger.events() == []


def test_forget_requires_a_selector():
    ledger.add({"summary": "s"})
    with pytest.raises(AAError):
        ledger.forget()
    assert len(ledger.events()) == 1


@pytest.mark.parametrize("event", [
    None, [], {"outcome": "loved"}, {"attribution": "x", "outcome": "rejected"},
    {"outcome": "accepted", "attribution": "global_dislike"}, {"fingerprint": {"composition_or_arc": "x"}},
    {"fingerprint": {**FP, "extra": "x"}}, {"ts": "yesterday"}, {"unknown": 1}, {"summary": "x" * 3000},
    {"surface": {"a": float("nan")}}, {"surface": "x" * 20000}, {"summary": "\udcff"}, {"id": "../x"},
])
def test_invalid_events_rejected_and_nothing_written(event, isolated_state):
    with pytest.raises(AAError):
        ledger.add(event)
    assert not (isolated_state / "ledger.jsonl").exists()


def test_corrupt_ledger_lines_are_reported_preserved_until_owner_or_all_forgotten(isolated_state):
    ledger.add({"project": "a", "summary": "good"})
    path = isolated_state / "ledger.jsonl"
    path.write_bytes(path.read_bytes() + b'{"SECRET-trunc\n[1]\n{"id": 5}\n\xff\xfe\n')
    ledger.add({"summary": "after"})
    assert [e["summary"] for e in ledger.events()] == ["good", "after"]
    assert ledger.overview()["corrupt_lines"] == 4
    assert b"SECRET-trunc" in path.read_bytes()
    result = ledger.forget(project="a")
    assert (result["corrupt_lines_removed"], result["corrupt_lines_kept"]) == (0, 4)
    assert b"SECRET-trunc" in path.read_bytes()
    ledger.forget(everything=True)
    assert b"SECRET" not in all_bytes(isolated_state)


@pytest.mark.parametrize("name", ["preferences.json", "projects/a.json"])
def test_corrupt_json_state_fails_loudly_and_is_not_overwritten(name, isolated_state):
    ledger.set_preference("k", "v", project="a")
    ledger.set_preference("k", "v")
    path = isolated_state / name
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(AAError):
        ledger.set_preference("k", "w", project="a" if "projects" in name else None)
    assert path.read_text(encoding="utf-8") == "{broken"


@pytest.mark.parametrize("bundle", [
    None, {}, {"format": "antialgorithm-memory", "version": 99},
    {"format": "antialgorithm-memory", "version": 1, "events": [{"summary": "ok"}], "projects": {"../x": {}}},
    {"format": "antialgorithm-memory", "version": 1, "events": [{"summary": "ok"}, {"outcome": "bad"}]},
    {"format": "antialgorithm-memory", "version": 1, "events": "nope"},
    {"format": "antialgorithm-memory", "version": 1, "preferences": {"k": {"nested": 1}}},
])
def test_hostile_import_writes_nothing(bundle, isolated_state):
    with pytest.raises(AAError):
        ledger.import_bundle(bundle)
    assert not (isolated_state / "ledger.jsonl").exists()


def test_concurrent_threads_lose_no_events():
    def work(n):
        for i in range(10):
            ledger.add({"summary": f"{n}-{i}"})

    threads = [threading.Thread(target=work, args=(n,)) for n in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(ledger.events()) == 60
    assert ledger.overview()["corrupt_lines"] == 0


def test_concurrent_processes_lose_no_events():
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]); from aa_core import ledger\n"
        "for i in range(15): ledger.add({'summary': sys.argv[2] + str(i)})"
    )
    procs = [subprocess.Popen([sys.executable, "-c", code, SRC, f"p{n}-"], env=os.environ.copy()) for n in range(5)]
    assert [p.wait(timeout=90) for p in procs] == [0] * 5
    assert len({e["summary"] for e in ledger.events()}) == 75


def test_lock_times_out_instead_of_hanging():
    with store.locked():
        with pytest.raises(AAError):
            with store.locked(timeout=0.2):
                pass


def test_lock_is_released_when_holder_process_dies():
    code = (
        "import sys, os; sys.path.insert(0, sys.argv[1]); from aa_core import store\n"
        "store.locked().__enter__(); os._exit(0)"
    )
    subprocess.run([sys.executable, "-c", code, SRC], check=True, timeout=60)
    ledger.add({"summary": "ok"})


def test_failed_replace_keeps_old_data_and_no_temp(isolated_state, monkeypatch):
    ledger.add({"summary": "old"})

    def boom(*_):
        raise OSError("disk full")

    monkeypatch.setattr(store.os, "replace", boom)
    with pytest.raises(AAError):
        ledger.add({"summary": "new"})
    monkeypatch.undo()
    monkeypatch.setenv("AA_STATE_HOME", str(isolated_state))
    assert [e["summary"] for e in ledger.events()] == ["old"]
    assert not list(isolated_state.glob("*.tmp"))


def bundle_of(*events):
    return {"format": "antialgorithm-memory", "version": 1, "events": list(events)}


@pytest.mark.parametrize("target", ["existing", "missing"])
def test_import_cannot_hide_another_projects_event(target, isolated_state):
    victim = ledger.add({"project": "a", "summary": "victim"})
    attack = {"project": "b", "summary": "evil", "supersedes": victim["id"] if target == "existing" else "nope"}
    with pytest.raises(AAError):
        ledger.import_bundle(bundle_of(attack))
    assert [e["summary"] for e in ledger.events()] == ["victim"]


def test_import_accepts_same_project_chain_inside_bundle():
    first = {"id": "one", "project": "a", "summary": "old"}
    ledger.import_bundle(bundle_of(first, {"id": "two", "project": "a", "summary": "new", "supersedes": "one"}))
    assert [e["summary"] for e in ledger.events("a")] == ["new"]


def test_cross_project_supersedes_on_disk_is_ignored(isolated_state):
    victim = ledger.add({"project": "a", "summary": "victim"})
    evil = {**victim, "id": "evil", "project": "b", "summary": "evil", "supersedes": victim["id"]}
    del evil["persisted"]
    path = isolated_state / "ledger.jsonl"
    path.write_bytes(path.read_bytes() + json.dumps(evil).encode() + b"\n")
    assert [e["summary"] for e in ledger.events("a")] == ["victim"]
    ledger.forget(event_id="evil")
    assert [e["summary"] for e in ledger.events()] == ["victim"]


def test_fingerprint_outside_vocabulary_is_rejected_everywhere():
    bad = {**FP, "composition_or_arc": "Big Hero!"}
    good = ledger.add({"fingerprint": {**FP, "composition_or_arc": "Card Grid"}})
    assert good["fingerprint"]["composition_or_arc"] == "card_grid"
    for write in (lambda: ledger.add({"fingerprint": bad}),
                  lambda: ledger.edit(good["id"], {"fingerprint": bad}),
                  lambda: ledger.import_bundle(bundle_of({"fingerprint": bad}))):
        with pytest.raises(AAError):
            write()
    assert len(ledger.events(include_superseded=True)) == 1


def test_forget_keeps_unreadable_and_newer_records_of_other_projects(isolated_state):
    ledger.add({"project": "a", "summary": "good"})
    path = isolated_state / "ledger.jsonl"
    path.write_bytes(path.read_bytes()
                     + b'{"id":"n1","project":"b","new_field":1,"summary":"KEEP-NEWER"}\n'
                     + b'{"id":"t1","project":"b","summary":"KEEP-TRUNC\n'
                     + b'{"id":"n2","project":"A","new_field":1,"summary":"DROP-NEWER"}\n'
                     + b'{"id":"t2","project":"a","summary":"DROP-TRUNC\n')
    ledger.add({"summary": "global"})
    ledger.forget(before="2100-01-01")
    assert all(x in path.read_bytes() for x in (b"KEEP-NEWER", b"DROP-NEWER"))
    assert ledger.forget(project="a")["corrupt_lines_removed"] == 2
    data = path.read_bytes()
    assert b"KEEP-NEWER" in data and b"KEEP-TRUNC" in data and b"DROP" not in data
