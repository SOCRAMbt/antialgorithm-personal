import json

import pytest

from aa_core import cli, signature
from aa_core.schema import AAError

A = {"composition_or_arc": "card_grid", "root_metaphor_family": "flow",
     "aesthetic_philosophy": "corporate_clean", "device_or_rhetoric": "triad"}
B = {"composition_or_arc": "timeline_sequence", "root_metaphor_family": "map",
     "aesthetic_philosophy": "playful", "device_or_rhetoric": "scale_shift"}


def events(*fps, project="p"):
    return [{"id": str(i), "ts": f"2026-01-{i + 1:02d}", "project": project, "fingerprint": fp}
            for i, fp in enumerate(fps)]


def test_dominant_repeated_unexplored_and_drift():
    report = signature.analyze(events(*[A] * 5, *[B] * 5))
    assert report["drift"]["composition_or_arc"] == 1.0
    assert report["repeated_signatures"][0]["count"] == 5
    assert "radial_hub" in report["unexplored"]["composition_or_arc"]
    assert report["dominant"]["composition_or_arc"] == {"card_grid": 0.5, "timeline_sequence": 0.5}


def test_small_sample_claims_nothing_and_bad_events_are_counted():
    report = signature.analyze(events(A, A) + [{"fingerprint": None}, "junk"])
    assert report["dominant"] == {} and report["drift"] is None
    assert report["events_used"] == 2 and report["events_skipped"] == 2


def test_project_filter_order_and_window():
    log = events(*[A] * 6) + events(*[B] * 6, project="q")
    assert signature.analyze(log, project="q")["events_used"] == 6
    shuffled = list(reversed(events(A, A, B)))
    assert signature.analyze(shuffled, window=1)["distribution"]["composition_or_arc"] == {"timeline_sequence": 1.0}
    with pytest.raises(AAError):
        signature.analyze(log, window=0)


def test_empty():
    assert signature.analyze([])["events_used"] == 0


def test_cli_reads_a_list(tmp_path, capsys):
    path = tmp_path / "e.json"
    path.write_text(json.dumps(events(*[A] * 5)), encoding="utf-8")
    assert cli.main(["signature", "--events-json", str(path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["data"]["events_used"] == 5
