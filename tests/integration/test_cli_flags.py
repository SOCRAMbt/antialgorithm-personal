import json

from aa_core.cli import main


def _count(capsys, argv):
    assert main(argv) == 0
    return json.loads(capsys.readouterr().out)["data"]


def test_common_flags_survive_before_the_subcommand(tmp_path, capsys):
    """--project given on the group parser must not be dropped (isolation)."""
    from aa_core import ledger

    ledger.add({"project": "alice", "summary": "x", "outcome": "accepted"})
    candidates = tmp_path / "c.json"
    candidates.write_text('[{"id": "a", "text": "x"}]', encoding="utf-8")
    after = _count(capsys, ["novelty", "check", "--project", "bob", "--json", "--candidates-json", str(candidates)])
    before = _count(capsys, ["novelty", "--project", "bob", "--json", "check", "--candidates-json", str(candidates)])
    assert after == before
