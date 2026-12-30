import argparse

import pytest

from aa_core import name_check, text_lint
from aa_core.schema import AAError


def rules(result, name):
    entry = next(c for c in result["candidates"] if c["name"] == name)
    return {f["rule"] for f in entry["findings"]}


@pytest.mark.parametrize("name", ["Cotejo", "Muesca", "Plomo", "Calibre", "Plumb", "Casanova", "Novato", "Innovar"])
def test_ordinary_names_are_clean(name):
    assert name_check.check_names([name])["candidates"][0]["findings"] == []


@pytest.mark.parametrize("name", ["Elara", "NovaTech", "Aetherflow", "Marcus Chen", "Éter", "Quantum Labs"])
def test_promptonyms(name):
    assert "promptonym" in rules(name_check.check_names([name]), name)


@pytest.mark.parametrize("a,b", [("Kasa", "Casa"), ("Vaca", "Baka"), ("Filo", "Phylo"), ("Sielo", "Cielo")])
def test_sound_alike_in_batch(a, b):
    result = name_check.check_names([a, b])
    assert "sound_alike" in rules(result, a) and "sound_alike" in rules(result, b)


def test_spelling_near_and_history():
    result = name_check.check_names(["Cotejo"], history=["Cotejos", "Muesca"])
    finding = result["candidates"][0]["findings"][0]
    assert (finding["rule"], finding["against"], finding["source"]) == ("spelling_near", "Cotejos", "history")


def test_history_exact_and_batch_duplicate():
    assert "duplicate" in rules(name_check.check_names(["Muesca"], history=["muesca"]), "Muesca")
    batch = name_check.check_names(["Plomo", "Plomo"])
    assert all(c["findings"] for c in batch["candidates"])


def test_distinct_short_names_not_collided():
    result = name_check.check_names(["Sol", "Sal", "Mar", "Pan"])
    assert not any(c["findings"] for c in result["candidates"])


def test_missing_data_degrades(tmp_path):
    result = name_check.check_names(["Elara"], data_dir=tmp_path)
    assert result["degraded"] and result["warnings"] and result["candidates"][0]["findings"] == []


def test_empty_candidates():
    with pytest.raises(AAError):
        name_check.check_names([" ", ""])


def test_cli(tmp_path):
    parser = argparse.ArgumentParser()
    common = argparse.ArgumentParser(add_help=False)
    text_lint.register(parser.add_subparsers(dest="command"), common)
    history = tmp_path / "h.txt"
    history.write_text("Kasa\n", encoding="utf-8")
    args = parser.parse_args(["lint", "name", "--candidates", "Casa, Muesca", "--history", "Muezca",
                              "--history-file", str(history)])
    data = args.handler(args)
    assert "sound_alike" in rules(data, "Casa") and "sound_alike" in rules(data, "Muesca")
    assert args.lint_command == "name"
