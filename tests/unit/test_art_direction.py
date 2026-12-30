import argparse
import json

import pytest

from aa_core import art_direction as ad
from aa_core.schema import AAError


def rgb(value):
    return ad.parse_color(value)[:3]


def test_parse_color_forms():
    assert rgb("#fff") == (1.0, 1.0, 1.0)
    assert rgb("rgb(255, 0, 0)") == (1.0, 0.0, 0.0)
    assert rgb("rgb(100% 0% 0%)") == (1.0, 0.0, 0.0)
    assert rgb("navy") == (0.0, 0.0, 128 / 255)
    assert ad.parse_color("#00000080")[3] == pytest.approx(128 / 255)
    assert rgb("hsl(0, 100%, 50%)") == pytest.approx((1.0, 0.0, 0.0))
    for bad in ("", "#12", "notacolor", "rgb(1,2)", "url(#g)", "#ggg"):
        with pytest.raises(AAError):
            ad.parse_color(bad)


def test_oklch_reference_and_round_trip():
    lightness, chroma, hue = ad.srgb_to_oklch((1.0, 0.0, 0.0))
    assert (lightness, chroma, hue) == pytest.approx((0.62796, 0.25768, 29.234), abs=1e-3)
    for color in ((0, 0, 0), (1, 1, 1), (0.2, 0.4, 0.9), (0.9, 0.7, 0.1)):
        assert ad.oklch_to_srgb(ad.srgb_to_oklch(color)) == pytest.approx(color, abs=1e-4)


def test_oklch_out_of_gamut_is_mapped_by_reducing_chroma():
    assert not ad.in_gamut((0.7, 0.4, 150))
    mapped = ad.oklch_to_srgb((0.7, 0.4, 150))
    assert all(0 <= channel <= 1 for channel in mapped)
    assert ad.srgb_to_oklch(mapped)[0] == pytest.approx(0.7, abs=0.01)


def test_wcag_ratio_reference_values():
    assert ad.contrast_ratio((0, 0, 0), (1, 1, 1)) == pytest.approx(21.0)
    assert ad.contrast_ratio(rgb("#777777"), (1, 1, 1)) == pytest.approx(4.48, abs=0.01)


def test_wcag_thresholds():
    assert not ad.wcag_evaluate("#777", "#fff")["passes"]
    assert ad.wcag_evaluate("#777", "#fff", size_px=24)["passes"]
    assert ad.wcag_evaluate("#777", "#fff", size_px=19, bold=True)["passes"]
    assert not ad.wcag_evaluate("#777", "#fff", size_px=19)["passes"]
    assert ad.wcag_evaluate("#777", "#fff", usage="non_text")["required"] == 3.0


@pytest.mark.parametrize(
    "text,background,expected",
    [("#000", "#fff", 106.04), ("#fff", "#000", -107.88), ("#888", "#fff", 63.06), ("#fff", "#888", -68.54)],
)
def test_apca_reference_values(text, background, expected):
    assert ad.apca_lc(rgb(text), rgb(background)) == pytest.approx(expected, abs=0.1)


def test_apca_is_labelled_non_normative():
    result = ad.contrast_report("#000", "#fff")
    assert result["wcag22"]["normative"] is True
    assert result["apca"]["normative"] is False
    assert "not WCAG 2.2" in result["apca"]["note"]
    assert "passes" not in result["apca"]


def test_token_aliases_and_validation():
    tokens = {
        "color": {"$type": "color", "ink": {"$value": "#111111"}, "text": {"$value": "{color.ink}"}},
        "space": {"$type": "dimension", "s": {"$value": {"value": 4, "unit": "px"}}},
    }
    assert ad.resolve_tokens(tokens)["color.text"] == {"type": "color", "value": "#111111"}
    assert ad.validate_tokens(tokens) == []


@pytest.mark.parametrize(
    "tokens,needle",
    [
        ({"a": {"$type": "color", "$value": "{b}"}, "b": {"$type": "color", "$value": "{a}"}}, "cycle"),
        ({"a": {"$type": "color", "$value": "{nope}"}}, "unknown"),
        ({"a": {"$value": "#fff"}}, "$type"),
        ({"a": {"$type": "color", "$value": "zzz"}}, "color"),
        ({"a": {"$type": "dimension", "$value": "4px"}}, "dimension"),
        ({"a.b": {"$type": "number", "$value": 1}}, "name"),
    ],
)
def test_bad_tokens_are_reported(tokens, needle):
    assert any(needle in problem for problem in ad.validate_tokens(tokens))


@pytest.mark.parametrize("ux_type", [1, 2, 3])
@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("hue", [0, 110, 260])
def test_built_program_passes_its_own_validation(ux_type, scheme, hue):
    program = ad.build_program({"concept": "tide tables", "ux_type": ux_type, "scheme": scheme, "hue": hue})
    assert ad.validate_program(program) == []
    assert ad.validate_tokens(program["tokens"]) == []
    for pair in program["contrast_pairs"]:
        assert pair["wcag22_ratio"] >= pair["required"]


def test_program_without_concept_warns_and_bad_input_fails():
    assert ad.build_program({"ux_type": 1})["warnings"]
    for bad in ({"ux_type": 4}, {"ux_type": 1, "precision": 2}, {"ux_type": 1, "scheme": "sepia"}):
        with pytest.raises(AAError):
            ad.build_program(bad)


def test_poster_scale_is_rejected_in_operational_type():
    program = ad.build_program({"concept": "ops console", "ux_type": 3})
    program["tokens"]["font_size"]["display"]["$value"] = {"value": 96, "unit": "px"}
    assert any("poster scale" in p for p in ad.validate_program(program))


def test_rough_only_below_precision_threshold():
    assert ad.build_program({"concept": "zine", "ux_type": 1, "precision": 0.2})["rough_allowed"]
    assert not ad.build_program({"concept": "zine", "ux_type": 1, "precision": 0.4})["rough_allowed"]
    assert not ad.build_program({"concept": "zine", "ux_type": 3, "precision": 0.1})["rough_allowed"]


def test_multi_piece_program_shares_invariants():
    program = ad.build_program({"concept": "show", "ux_type": 1, "pieces": ["poster", "web"]})
    assert [p["name"] for p in program["pieces"]] == ["poster", "web"]
    assert all(p["invariants"] == program["invariants"] for p in program["pieces"])
    program["pieces"][1]["invariants"] = []
    assert any("web" in p for p in ad.validate_program(program))


@pytest.mark.parametrize(
    "brief,expected",
    [("poster for a night photo show", 1), ("mobile app for freelancers", 2), ("warehouse admin dashboard", 3)],
)
def test_classify(brief, expected):
    assert ad.classify(brief)["ux_type"] == expected


def test_classify_uncertain_defaults_to_the_safer_hybrid():
    result = ad.classify("something")
    assert result["ux_type"] == 2 and result["uncertain"]
    assert ad.classify("a landing page with a data table dashboard")["ux_type"] == 3
    assert not ad.classify("application for a platform")["ux_type"] == 1


def test_contract_invariants():
    for ux_type in (1, 2, 3):
        contract = ad.ux_contract(ux_type)
        assert {"contrast", "keyboard", "focus", "target_size", "reflow"} <= {i["id"] for i in contract["invariable"]}
    assert any(i["id"] == "no_poster_scale" for i in ad.ux_contract(3)["invariable"])
    assert not any(i["id"] == "no_poster_scale" for i in ad.ux_contract(1)["invariable"])
    with pytest.raises(AAError):
        ad.ux_contract(9)


def good_spec():
    return {
        "ux_type": 3,
        "text_pairs": [{"fg": "#000", "bg": "#fff", "size_px": 14}, {"fg": "#555", "bg": "#fff", "usage": "non_text"}],
        "labels_and_names": True,
        "focus_not_obscured": True,
        "targets": [{"name": "save", "width": 32, "height": 32}],
        "states": sorted(ad.REQUIRED_STATES),
        "keyboard_operable": True,
        "visible_focus": True,
        "color_only_meaning": False,
        "reflow_320": True,
        "text_resize_200": True,
        "reduced_motion": True,
        "body_px": 14,
        "max_font_px": 24,
        "removed_functions": [],
    }


def test_validate_interface_pass_fail_and_not_checked():
    assert ad.validate_interface(good_spec())["status"] == "pass"
    spec = good_spec()
    spec.update(
        text_pairs=[{"fg": "#aaa", "bg": "#fff"}],
        targets=[{"name": "x", "width": 16, "height": 16}],
        max_font_px=120,
        removed_functions=["row comparison"],
        color_only_meaning=True,
    )
    result = ad.validate_interface(spec)
    assert result["status"] == "fail"
    failed = {f["invariant"] for f in result["failures"]}
    assert {"contrast", "target_size", "no_poster_scale", "critical_functions", "no_color_only"} <= failed
    empty = ad.validate_interface({"ux_type": 2})
    assert empty["status"] == "incomplete" and "contrast" in empty["not_checked"]


def test_decoration_test_needs_every_answer():
    yes = dict.fromkeys(ad.DECORATION_QUESTIONS, True)
    assert ad.decoration_test(yes)["keep"]
    assert not ad.decoration_test({**yes, "serves_task": False})["keep"]
    assert not ad.decoration_test({})["keep"]


def run(argv):
    parser = argparse.ArgumentParser()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    common.add_argument("--incognito", action="store_true")
    ad.register(parser.add_subparsers(dest="command"), common)
    args = parser.parse_args(argv)
    return args.handler(args)


def test_cli_commands(tmp_path):
    assert run(["design", "program", "--brief", "ops dashboard"])["ux_type"] == 3
    assert run(["design", "contract", "--type", "1"])["ux_type"] == 1
    assert run(["design", "contrast", "#000", "#fff"])["wcag22"]["ratio"] == 21.0
    assert run(["design", "color", "#ff0000"])["oklch"][0] == pytest.approx(0.628, abs=1e-3)
    spec = tmp_path / "s.json"
    spec.write_text(json.dumps(good_spec()), encoding="utf-8")
    assert run(["design", "validate", str(spec)])["status"] == "pass"
    tokens = tmp_path / "t.json"
    tokens.write_text('{"a":{"$type":"color","$value":"#fff"}}', encoding="utf-8")
    assert run(["design", "tokens", str(tokens)])["valid"]
    spec.write_text("[1]", encoding="utf-8")
    with pytest.raises(AAError):
        run(["design", "validate", str(spec)])
    spec.write_text("{", encoding="utf-8")
    with pytest.raises(AAError):
        run(["design", "validate", str(spec)])
    with pytest.raises(AAError):
        run(["design", "validate", str(tmp_path / "missing.json")])
    spec.write_text('{"ux_type": 1, "targets": [3]}', encoding="utf-8")
    with pytest.raises(AAError):
        run(["design", "validate", str(spec)])
    with pytest.raises(AAError):
        ad.parse_color("oklch(0.5 0.1 nan)")


@pytest.mark.parametrize(
    "key,value,invariant",
    [
        ("keyboard_operable", "false", "keyboard"),
        ("visible_focus", 0, "focus"),
        ("color_only_meaning", "yes", "no_color_only"),
        ("reflow_320", None, "reflow"),
        ("labels_and_names", "true", "labels_names"),
        ("focus_not_obscured", 1, "focus_not_obscured"),
    ],
)
def test_non_boolean_facts_are_not_checked(key, value, invariant):
    result = ad.validate_interface({**good_spec(), key: value})
    assert result["status"] == "incomplete" and invariant in result["not_checked"]


@pytest.mark.parametrize("key,invariant", [("labels_and_names", "labels_names"), ("focus_not_obscured", "focus_not_obscured")])
def test_new_invariants(key, invariant):
    assert invariant in {i["id"] for i in ad.ux_contract(2)["invariable"]}
    failures = ad.validate_interface({**good_spec(), key: False})["failures"]
    assert [f["invariant"] for f in failures] == [invariant]


def test_spacing_exemption_and_bold_need_real_true():
    spec = {**good_spec(), "targets": [{"name": "x", "width": 10, "height": 10, "spaced": "false"}]}
    assert ad.validate_interface(spec)["status"] == "fail"
    spec = good_spec()
    spec["text_pairs"].append({"fg": "#777", "bg": "#fff", "size_px": 19, "bold": "false"})
    assert ad.validate_interface(spec)["status"] == "fail"


def test_text_pairs_alone_do_not_cover_non_text_contrast():
    spec = good_spec()
    spec["text_pairs"] = spec["text_pairs"][:1]
    result = ad.validate_interface(spec)
    assert result["status"] == "incomplete" and result["not_checked"] == ["non_text_contrast"]
