"""Characterization of the antialgorithm v1.1.0 command line (upstream 71e13cd).

Runs the vendored upstream scripts by default. To hold the compatibility
wrappers to the same behaviour, set AA_COMPAT_SCRIPTS to their directory:

    AA_COMPAT_SCRIPTS=scripts python -m pytest tests/regression
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "upstream"
SCRIPTS = Path(os.environ.get("AA_COMPAT_SCRIPTS") or FIXTURES).resolve()

VISUAL_AXES = ["method", "color", "layout", "type", "verb", "scale", "setting", "region", "anchor"]
TEXT_AXES = ["voice", "entry", "register", "setting", "region", "anchor"]
IDEA_AXES = ["verb", "constraint", "scale", "pressure", "setting", "region", "anchor"]

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
    '<pattern id="p"><rect width="4" height="4"/></pattern>'
    '<line x1="10" y1="10" x2="190" y2="10" stroke="black"/>'
    '<rect data-rough="off" x="20" y="20" width="50" height="50"/>'
    '<rect x="100" y="100" width="50" height="50"/></svg>'
)


@pytest.fixture
def history(tmp_path):
    return tmp_path / "history.jsonl"


@pytest.fixture
def run(tmp_path, history):
    env = dict(
        os.environ,
        ANTIALGORITHM_HISTORY=str(history),
        XDG_STATE_HOME=str(tmp_path / "xdg"),
        HOME=str(tmp_path),
        USERPROFILE=str(tmp_path),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONIOENCODING="utf-8",
    )

    def _run(script, *args, **override):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            env={**env, **override},
            cwd=tmp_path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )

    return _run


def pairs(stdout):
    return dict(line.split(": ", 1) for line in stdout.splitlines())


def rows(history):
    return [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]


def test_vendored_fixtures_are_unmodified():
    for line in (FIXTURES / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ")
        data = (FIXTURES / name).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest() == digest, name


# seed.py

@pytest.mark.parametrize("args, axes", [
    ((), VISUAL_AXES),
    (("visual",), VISUAL_AXES),
    (("text",), TEXT_AXES),
    (("idea",), IDEA_AXES),
])
def test_seed_axes_order_and_log(run, history, args, axes):
    done = run("seed.py", *args)
    assert done.returncode == 0, done.stderr
    assert list(pairs(done.stdout)) == axes
    [row] = rows(history)
    assert (row["type"], row["kind"]) == ("seed", args[0] if args else "visual")
    assert row["seed"] == pairs(done.stdout)
    assert len(row["date"]) == 10


def test_seed_no_log_writes_nothing(run, history):
    assert run("seed.py", "idea", "--no-log").returncode == 0
    assert not history.exists()


def test_seed_keep_is_case_insensitive_and_accepts_free_values(run):
    out = pairs(run("seed.py", "--keep", "method=X-RAY IMAGE", "--keep", "anchor=a red kettle").stdout)
    assert out["method"] == "x-ray image"
    assert out["color"] == "the method's own colors"
    assert out["anchor"] == "a red kettle"


def test_seed_only_prints_and_logs_the_rolled_axis(run, history):
    out = pairs(run("seed.py", "text", "--only", "voice").stdout)
    assert list(out) == ["voice"]
    assert rows(history)[0]["seed"] == out


def test_seed_only_method_also_rolls_color(run):
    assert list(pairs(run("seed.py", "--only", "method").stdout)) == ["method", "color"]


def test_seed_avoids_the_previous_value(run):
    seen = [pairs(run("seed.py", "text").stdout) for _ in range(5)]
    for before, after in zip(seen, seen[1:]):
        assert all(before[axis] != after[axis] for axis in TEXT_AXES)


@pytest.mark.parametrize("args, message", [
    (("--keep", "bad"), "--keep needs axis=value"),
    (("--keep", "method="), "--keep needs a value after '='"),
    (("--keep", "nope=1"), "no axis 'nope' for visual"),
    (("text", "--keep", "color=red"), "no axis 'color' for text"),
    (("--keep", "layout=the text is the image", "--keep", "type=only small type"), "clash"),
])
def test_seed_errors_exit_1(run, history, args, message):
    done = run("seed.py", *args)
    assert done.returncode == 1
    assert message in done.stderr
    assert not history.exists()


def test_seed_unknown_kind_exits_2(run):
    assert run("seed.py", "poster").returncode == 2


# moves.py and the history file

def test_moves_empty(run):
    assert run("moves.py").stdout.strip() == "no moves saved yet"


def test_moves_add_joins_words_and_lists_newest_first(run, history):
    assert run("moves.py", "add", "neon", "tube wall").stdout.strip() == "saved: neon tube wall"
    run("moves.py", "add", "señal de chapa")
    lines = run("moves.py").stdout.splitlines()
    assert [line.split("  ", 1)[1] for line in lines] == ["señal de chapa", "neon tube wall"]
    assert run("moves.py", "show", "--last", "1").stdout.splitlines() == lines[:1]
    assert [row["type"] for row in rows(history)] == ["move", "move"]


def test_moves_default_shows_twelve(run, history):
    history.write_text("".join(
        json.dumps({"date": "2026-01-01", "type": "move", "move": f"m{i}"}) + "\n" for i in range(20)
    ), encoding="utf-8")
    assert len(run("moves.py").stdout.splitlines()) == 12


def test_moves_errors(run):
    assert run("moves.py", "add").returncode == 1
    assert run("moves.py", "--last", "0").returncode == 2


def test_history_keeps_300_entries_across_both_types(run, history):
    history.write_text(json.dumps({"type": "move", "move": "oldest"}) + "\n" + "".join(
        json.dumps({"type": "seed", "seed": {}}) + "\n" for _ in range(299)
    ), encoding="utf-8")
    run("seed.py", "text")
    kept = rows(history)
    assert len(kept) == 300
    assert not any(row.get("move") == "oldest" for row in kept)


def test_history_tolerates_bom_and_corrupt_lines(run, history):
    history.write_bytes(b'\xef\xbb\xbf{"type":"move","move":"first"}\r\nnot json\r\n[1]\r\n')
    assert run("moves.py").stdout.split("  ", 1)[1].strip() == "first"
    run("moves.py", "add", "second")
    assert "not json" in history.read_text(encoding="utf-8")


def test_history_directory_override(run, tmp_path):
    folder = tmp_path / "dir"
    folder.mkdir()
    run("moves.py", "add", "x", ANTIALGORITHM_HISTORY=str(folder))
    assert (folder / "history.jsonl").is_file()


def test_history_default_location_uses_absolute_xdg_only(run, tmp_path):
    run("moves.py", "add", "x", ANTIALGORITHM_HISTORY="")
    assert (tmp_path / "xdg" / "antialgorithm" / "history.jsonl").is_file()
    run("moves.py", "add", "y", ANTIALGORITHM_HISTORY="", XDG_STATE_HOME="relative")
    assert (tmp_path / ".local" / "state" / "antialgorithm" / "history.jsonl").is_file()


def test_concurrent_adds_lose_nothing(run, history):
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda i: run("moves.py", "add", f"m{i}").returncode, range(8)))
    assert codes == [0] * 8
    assert sorted(row["move"] for row in rows(history)) == [f"m{i}" for i in range(8)]


# rough.py

def test_rough_is_reproducible_and_respects_exclusions(run, tmp_path):
    (tmp_path / "a.svg").write_text(SVG, encoding="utf-8")
    first = run("rough.py", "a.svg", "b.svg", "--seed", "7")
    assert first.returncode == 0, first.stderr
    assert first.stdout.startswith("wrote b.svg (amp ")
    run("rough.py", "a.svg", "c.svg", "--seed", "7")
    out = (tmp_path / "b.svg").read_text(encoding="utf-8")
    assert out == (tmp_path / "c.svg").read_text(encoding="utf-8")
    assert '<rect width="4" height="4" />' in out  # pattern tile untouched
    assert '<rect data-rough="off" x="20" y="20" width="50" height="50" />' in out
    assert "<line" not in out and 'x="100"' not in out


@pytest.mark.parametrize("args, code", [
    (("missing.svg", "o.svg"), 1),
    (("a.svg", "o.svg", "--amount", "-1"), 2),
])
def test_rough_errors(run, tmp_path, args, code):
    (tmp_path / "a.svg").write_text(SVG, encoding="utf-8")
    assert run("rough.py", *args).returncode == code


# check.py

@pytest.fixture
def check_deps():
    pytest.importorskip("numpy")
    pytest.importorskip("PIL")


@pytest.mark.parametrize("args, code", [
    (("missing.svg",), 1),
    (("a.svg", "--width", "5"), 2),
    (("a.svg", "--small", "2000"), 2),
    (("a.svg", "--min-text", "101"), 2),
])
def test_check_argument_errors(check_deps, run, tmp_path, args, code):
    (tmp_path / "a.svg").write_text(SVG, encoding="utf-8")
    assert run("check.py", *args).returncode == code


def can_render():
    if shutil.which("rsvg-convert"):
        return True
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def test_check_report_and_exit_codes(check_deps, run, tmp_path):
    if not can_render():
        pytest.skip("no rsvg-convert or cairosvg")
    (tmp_path / "a.svg").write_text(SVG, encoding="utf-8")
    clean = run("check.py", "a.svg", "--out", "out")
    assert clean.returncode == 0, clean.stdout + clean.stderr
    assert "texts checked: 0" in clean.stdout
    assert (tmp_path / "out" / "full.png").is_file() and (tmp_path / "out" / "small.png").is_file()
    (tmp_path / "t.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">'
        '<text x="180" y="100" font-size="30">overflowing</text></svg>', encoding="utf-8")
    bad = run("check.py", "t.svg", "--out", "out2")
    assert bad.returncode == 1
    assert "runs off the right edge" in bad.stdout
