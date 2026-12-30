import argparse
import gzip
import io
import time

import pytest

from aa_core import svg_check, svg_dom
from aa_core.schema import EXIT_IO, EXIT_MISSING_EXTRA, AAError

HEAD = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 200">'


def svg(body, head=HEAD):
    return f"{head}<title>t</title>{body}</svg>".encode()


def check(body, **kw):
    return svg_check.static_check(svg_dom.parse_svg(svg(body)), **kw)


def codes(result, severity=None):
    return {f["code"] for f in result["findings"] if severity in (None, f["severity"])}


OK_TEXT = '<text x="20" y="100" font-size="24" fill="#000">Hello</text>'


@pytest.mark.parametrize(
    "payload",
    [
        b'<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><svg>&b;</svg>',
        b'<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg><text>&x;</text></svg>',
        b'<!DOCTYPE svg [<!ENTITY % p SYSTEM "http://example.invalid/e.dtd"> %p;]><svg/>',
    ],
)
def test_entities_are_refused(payload):
    with pytest.raises(AAError, match="DTD|entit"):
        svg_dom.parse_svg(payload)


def test_utf16_entity_bomb_is_refused():
    payload = '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE svg [<!ENTITY a "a">]><svg/>'.encode("utf-16")
    with pytest.raises(AAError):
        svg_dom.parse_svg(payload)


def test_plain_public_doctype_is_accepted_but_never_fetched():
    data = b'<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://example.invalid/svg11.dtd">' + svg("")
    assert svg_dom.parse_svg(data).root.tag.endswith("svg")


@pytest.mark.parametrize("data", [b"", b"<svg><g></svg>", b"<html/>", gzip.compress(b"<svg/>"), b"\xff\xfe\x00"])
def test_invalid_input(data):
    with pytest.raises(AAError):
        svg_dom.parse_svg(data)


def test_limits():
    with pytest.raises(AAError):
        svg_dom.parse_svg(svg("<g>" * 300 + "</g>" * 300))
    with pytest.raises(AAError):
        svg_dom.parse_svg(b"<svg>" + b" " * (svg_dom.MAX_BYTES + 1) + b"</svg>")


def test_missing_file(tmp_path):
    with pytest.raises(AAError) as error:
        svg_dom.load_svg(tmp_path / "no.svg")
    assert error.value.exit_code == EXIT_IO


@pytest.mark.parametrize(
    "head",
    [
        '<svg xmlns="http://www.w3.org/2000/svg">',
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 0 10">',
    ],
)
def test_unknown_canvas_size(head):
    with pytest.raises(AAError):
        svg_check.static_check(svg_dom.parse_svg(svg("", head)))


def test_clean_file_passes():
    result = check(OK_TEXT)
    assert result["passed"], result["findings"]
    assert result["texts_checked"] == 1 and not result["unverified"]


def test_low_contrast_against_background_rect():
    result = check('<rect width="400" height="200" fill="#222"/>' + OK_TEXT)
    assert "low_contrast" in codes(result, "error")
    finding = next(f for f in result["findings"] if f["code"] == "low_contrast")
    assert finding["wcag22_ratio"] < 4.5 and finding["required"] == 3.0 and "apca_lc_complementary" in finding


def test_contrast_uses_css_classes_groups_and_transforms():
    body = (
        "<style>.bg{fill:#000} text.dim { fill: #222 }</style>"
        '<g transform="translate(10 50)"><rect class="bg" width="200" height="80"/></g>'
        '<text class="dim" x="20" y="100" font-size="24">Hi</text>'
    )
    assert "low_contrast" in codes(check(body))


def test_opacity_reduces_contrast():
    assert "low_contrast" in codes(check('<g opacity="0.2">' + OK_TEXT + "</g>"))


@pytest.mark.parametrize(
    "body",
    [
        '<path d="M0 0H400V200H0Z" fill="#000"/>' + OK_TEXT,
        '<rect width="400" height="200" fill="url(#g)"/>' + OK_TEXT,
        '<style>g > text { fill: red }</style>' + OK_TEXT,
        '<text x="20" y="100" font-size="24" fill="url(#g)">Hello</text>',
    ],
)
def test_what_cannot_be_computed_is_unverified_not_passed(body):
    result = check(body)
    assert result["unverified"] and result["status"] == "incomplete" and not result["passed"]


def test_small_text_and_min_text_option():
    body = '<text x="20" y="100" font-size="3" fill="#000">tiny</text>'
    assert "very_small_text" in codes(check(body))
    assert "very_small_text" not in codes(check(body, min_text=0.5))


def test_offscreen_and_estimated_overflow():
    assert "off_canvas" in codes(check('<text x="900" y="100" font-size="24">gone</text>'), "error")
    assert "may_overflow" in codes(check('<text x="380" y="100" font-size="24">overflowing words</text>'), "warning")


@pytest.mark.parametrize(
    "body",
    [
        '<text x="1" y="50" font-size="24"></text>',
        '<text x="1" y="50" font-size="0">a</text>',
        '<text x="1" y="50" font-size="24" opacity="0">a</text>',
        '<g style="display:none"><text x="1" y="50" font-size="24">a</text></g>',
    ],
)
def test_draws_nothing(body):
    assert "draws_nothing" in codes(check(body))


def test_defs_text_is_not_checked():
    assert check("<defs>" + OK_TEXT + "</defs>")["texts_checked"] == 0


def test_covered_text():
    assert "maybe_covered" in codes(check(OK_TEXT + '<rect width="400" height="200" fill="red"/>'))


def test_missing_name_and_unsafe_content():
    data = (
        f'{HEAD}<script>1</script><image href="http://example.invalid/a.png"/>'
        '<rect onclick="x()" width="1" height="1"/></svg>'
    ).encode()
    found = codes(svg_check.static_check(svg_dom.parse_svg(data)))
    assert {"no_accessible_name", "script", "external_reference", "event_handler"} <= found


def test_bad_min_text():
    with pytest.raises(AAError):
        check(OK_TEXT, min_text=-1)


def parse(argv):
    parser = argparse.ArgumentParser()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--incognito", action="store_true")
    svg_check.register(parser.add_subparsers(dest="command"), common)
    args = parser.parse_args(argv)
    return args.handler(args)


@pytest.fixture
def good_file(tmp_path):
    path = tmp_path / "a.svg"
    path.write_bytes(svg(OK_TEXT))
    return str(path)


def test_cli_auto_degrades_without_renderer(good_file, monkeypatch):
    monkeypatch.setattr(svg_check, "find_renderer", lambda: None)
    result = parse(["check", good_file])
    assert result["degraded"] and result["mode_used"] == "static" and result["rendered"] is False
    assert result["warnings"]
    assert not parse(["check", good_file, "--mode", "static"])["degraded"]
    with pytest.raises(AAError) as error:
        parse(["check", good_file, "--mode", "raster"])
    assert error.value.exit_code == EXIT_MISSING_EXTRA


def test_cli_strict(tmp_path):
    path = tmp_path / "bad.svg"
    path.write_bytes(svg('<text x="900" y="100" font-size="24">gone</text>'))
    assert parse(["check", str(path), "--mode", "static"])["passed"] is False
    with pytest.raises(AAError, match="off_canvas|off the canvas"):
        parse(["check", str(path), "--mode", "static", "--strict"])


def fake_renderer(ink):
    """Stands in for a real rasterizer: white page, a block of `ink` wherever a text is visible."""
    Image = pytest.importorskip("PIL.Image")

    def render(data, width):
        image = Image.new("RGBA", (width, width // 2), (255, 255, 255, 255))
        if b"display:none" not in data:
            image.paste(ink, (10, 10, 60, 30))
        out = io.BytesIO()
        image.save(out, "PNG")
        return out.getvalue()

    return ("fake", render)


def test_cli_raster_with_injected_renderer(good_file, tmp_path, monkeypatch):
    monkeypatch.setattr(svg_check, "find_renderer", lambda: fake_renderer((220, 220, 220, 255)))
    out = tmp_path / "renders"
    result = parse(["check", good_file, "--mode", "raster", "--out", str(out)])
    assert result["mode_used"] == "raster" and result["rendered"] and not result["degraded"]
    assert "low_contrast_rendered" in codes(result)
    assert (out / "full.png").is_file() and (out / "small.png").is_file()
    assert sorted(result["renders"]) == ["full", "small"]
    skipped = parse(["check", good_file, "--out", str(tmp_path / "none"), "--incognito"])
    assert not (tmp_path / "none").exists() and "renders" not in skipped


def test_raster_refuses_external_references(tmp_path, monkeypatch):
    monkeypatch.setattr(svg_check, "find_renderer", lambda: fake_renderer((0, 0, 0, 255)))
    path = tmp_path / "x.svg"
    path.write_bytes(svg('<image href="file:///etc/passwd"/>' + OK_TEXT))
    result = parse(["check", str(path)])
    assert result["rendered"] is False and result["degraded"]


def test_renderer_failure_is_reported_not_hidden(good_file, monkeypatch):
    def boom(data, width):
        raise RuntimeError("no fonts")

    monkeypatch.setattr(svg_check, "find_renderer", lambda: ("boom", boom))
    result = parse(["check", good_file])
    assert result["rendered"] is False and result["degraded"] and "no fonts" in result["warnings"][-1]


def test_hostile_css_and_lengths_stay_linear():
    start = time.perf_counter()
    check("<style>" + "a" * 500_000 + "/*" * 200_000 + "</style>" + OK_TEXT)
    check('<rect width="1' + " " * 500_000 + 'x" height="1"/>' + OK_TEXT)
    assert time.perf_counter() - start < 5


def test_text_count_limit():
    with pytest.raises(AAError):
        check(OK_TEXT * (svg_check.MAX_TEXTS + 1))


def test_white_text_on_transparent_canvas_is_not_a_pass():
    result = check('<text x="20" y="100" font-size="24" fill="#fff">Hi</text>')
    assert not result["passed"] and result["unverified"]


@pytest.mark.parametrize(
    "body",
    [
        '<text x="20" y="100" style="font: 2px serif">tiny</text>',
        '<text x="20" y="100" style="font: bold 2px/3px \'A B\', serif">tiny</text>',
        '<style>text{font:2px serif}</style><text x="20" y="100">tiny</text>',
        '<g style="font: 2px serif"><text x="20" y="100">tiny</text></g>',
    ],
)
def test_font_shorthand_size_is_read(body):
    assert "very_small_text" in codes(check(body))


def test_unparseable_font_shorthand_is_unverified():
    result = check('<text x="20" y="100" style="font: caption">a</text>')
    assert result["unverified"] and not result["passed"]


@pytest.mark.parametrize(
    "shape",
    [
        '<line x1="0" y1="95" x2="400" y2="95" stroke="#000" stroke-width="60"/>',
        '<rect x="0" y="0" width="400" height="60" fill="none" stroke="#000" stroke-width="80"/>',
        '<path d="M0 95H400" fill="none" stroke="#000" stroke-width="60"/>',
        '<rect width="400" height="200" fill="#fff" stroke="#000" stroke-width="300"/>',
    ],
)
def test_stroked_shape_under_text_is_unverified(shape):
    result = check(shape + OK_TEXT)
    assert result["unverified"] and not result["passed"]


def test_distant_stroke_does_not_block_a_pass():
    frame = '<rect x="1" y="1" width="398" height="198" fill="none" stroke="#000" stroke-width="2"/>'
    assert check(frame + OK_TEXT)["passed"]


def test_unclosed_transform_parens_stay_linear():
    start = time.perf_counter()
    svg_dom.transform("scale(" * 40_000)
    assert time.perf_counter() - start < 2


@pytest.mark.parametrize(
    "shape",
    [
        '<line x1="0" y1="95" x2="400" y2="95" stroke="#fff" stroke-width="80"/>',
        '<rect x="0" y="0" width="400" height="60" fill="none" stroke="#fff" stroke-width="80"/>',
        '<path d="M0 95H400" fill="none" stroke="#fff" stroke-width="80"/>',
        '<rect x="0" y="0" width="1" height="1"/><line x1="0" y1="95" x2="400" y2="95" stroke="#fff" stroke-width="80"/>',
    ],
)
def test_stroke_painted_over_text_is_not_a_pass(shape):
    result = check(OK_TEXT + shape)
    assert result["unverified"] and not result["passed"]


def test_distant_later_stroke_still_passes():
    frame = '<rect x="1" y="1" width="398" height="198" fill="none" stroke="#000" stroke-width="2"/>'
    line = '<line x1="0" y1="190" x2="400" y2="190" stroke="#000" stroke-width="2"/>'
    assert check(OK_TEXT + frame + line)["passed"]
