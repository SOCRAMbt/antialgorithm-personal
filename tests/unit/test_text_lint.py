import argparse
import json
import time

import pytest

from aa_core import text_lint
from aa_core.schema import AAError

EN_PLAIN = """I fixed the gate on Saturday. The hinge had rusted through, so I drove to the hardware store and bought a new one, plus screws.

It took an hour. My neighbour, Ana, lent me her drill because mine was flat. We had coffee afterwards and talked about the weather, which has been strange this year. The gate closes now. I still need to paint it."""

ES_PLAIN = """El sábado arreglé el portón. La bisagra estaba oxidada, así que fui a la ferretería y compré una nueva.

Tardé una hora. Ana, la vecina, me prestó el taladro porque el mío no tenía batería. Después tomamos mate y hablamos del clima, que este año viene rarísimo. El portón ya cierra. Todavía falta pintarlo, pero eso puede esperar."""

RIO = "Hola, Martín. Te escribo por la factura del mes pasado. Si ya la cargaron, avisame con el comprobante. Vos sabés que además el inglés del contrato es raro, así que después lo vemos."


def rules(result):
    return {f["rule"] for f in result["findings"]}


@pytest.mark.parametrize("text", [EN_PLAIN, ES_PLAIN, RIO, "", "Hola.", "We sell apples, pears and plums."])
def test_ordinary_prose_is_clean(text):
    assert text_lint.lint(text)["findings"] == []


def test_rioplatense_prose_is_clean_with_dialect():
    assert text_lint.lint(RIO, dialect="rioplatense")["findings"] == []


def test_findings_have_location_and_no_verdict():
    result = text_lint.lint("Line one is fine.\nLet us delve into the data.")
    finding = result["findings"][0]
    assert (finding["rule"], finding["line"], finding["column"]) == ("ai_phrase", 2, 8)
    assert finding["severity"] == "review"
    assert not {"score", "verdict", "passed"} & set(result)


@pytest.mark.parametrize("text", [
    "It's not just a tool, it's a movement.",
    "Not only is it fast, but it also scales.",
    "No solo vendemos café, sino que creamos momentos.",
    "No es solo una app, es una forma de vivir.",
])
def test_negative_parallelism(text):
    assert "negative_parallelism" in rules(text_lint.lint(text))


def test_plain_negation_not_flagged():
    assert text_lint.lint("It's not raining, it's snowing. No es lunes, es martes.")["findings"] == []


def test_spanish_ai_phrase():
    assert "ai_phrase" in rules(text_lint.lint("Cabe destacar que en el mundo actual todo cambia."))


def test_triads_only_when_dense():
    dense = "We are fast, bold and kind. It is cheap, safe and small. They plan, build and ship."
    assert "triad_density" in rules(text_lint.lint(dense))


def test_low_cadence_variance():
    flat = " ".join(f"The team ships the {w} report today." for w in
                    ["red", "blue", "green", "gold", "grey", "pink", "teal", "plum"])
    found = rules(text_lint.lint(flat))
    assert {"low_cadence_variance", "repeated_opener"} <= found


def test_redundancy():
    text = "The new pricing plan starts on Monday morning. Bring your laptop. The new pricing plan starts on Monday morning."
    assert "near_duplicate_sentence" in rules(text_lint.lint(text))
    assert "redundant_pair" in rules(text_lint.lint("Vamos a subir arriba."))


@pytest.mark.parametrize("dialect", [None, "rioplatense"])
def test_voseo_tuteo_mixing(dialect):
    result = text_lint.lint("Vos tenés la clave. Si quieres, avísame mañana.", dialect=dialect)
    hits = [f["excerpt"].lower() for f in result["findings"] if f["rule"] == "dialect_mixing"]
    assert hits == ["quieres", "avísame"]


def test_voseo_flagged_for_tuteo_dialect():
    assert "dialect_mixing" in rules(text_lint.lint("Mirá, vos podés.", dialect="neutral"))


def test_quotes_and_code_ignored():
    text = 'Ella dijo "tú eres así" y vos tenés razón.\n```\ndelve into tienes\n```\nUsá `delve into` con cuidado.'
    assert text_lint.lint(text)["findings"] == []


def test_english_spelling_mixing():
    assert "dialect_mixing" in rules(text_lint.lint("The color of the harbour is grey and the color fades.", dialect="en-gb"))


def test_bad_dialect():
    with pytest.raises(AAError):
        text_lint.lint("x", dialect="klingon")


def cli(argv):
    parser = argparse.ArgumentParser()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    text_lint.register(parser.add_subparsers(dest="command"), common)
    args = parser.parse_args(argv)
    return args.handler(args)


def test_cli_file(tmp_path):
    path = tmp_path / "d.md"
    path.write_text("\ufeffLet us delve into it.", encoding="utf-8")
    data = cli(["lint", "text", str(path), "--json"])
    assert data["findings"][0]["column"] == 8
    assert json.dumps(data)


def test_cli_errors(tmp_path):
    with pytest.raises(AAError):
        cli(["lint", "text", str(tmp_path / "missing.md")])
    bad = tmp_path / "bad.md"
    bad.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(AAError):
        cli(["lint", "text", str(bad)])


def test_html_tags_ignored():
    assert text_lint.lint('<p alt="delve into">Fine.</p> <img alt=tienes> Vos tenés razón.')["findings"] == []


@pytest.mark.parametrize("unit", ["a", "a@", "@a.", "<a", "“", "«", '"', "`", "www.", "a, ", "a1", " \n", "> "])
def test_masking_is_not_quadratic(unit):
    text = unit * (200_000 // len(unit))
    start = time.perf_counter()
    text_lint.lint(text)
    assert time.perf_counter() - start < 3


def test_email_ignored():
    assert text_lint.lint("Vos tenés razón, escribí a tienes@quieres.com hoy.")["findings"] == []
