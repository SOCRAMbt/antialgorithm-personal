"""SVG checks: static (stdlib, estimated geometry) and optional raster (needs a renderer and Pillow).

The static layer never guesses: what it cannot compute is listed in `unverified`
and keeps `passed` false.
"""

from __future__ import annotations

import copy
import io
import math
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

from . import art_direction as color
from . import svg_dom
from .schema import EXIT_IO, EXIT_MISSING_EXTRA, AAError

# Text inside these is not painted where it is written.
HOLDERS = {"defs", "clipPath", "mask", "pattern", "filter", "marker", "symbol"}
PAINTED = {"rect", "circle", "ellipse", "line", "polyline", "polygon", "path", "image", "use", "foreignObject"}
MAX_TEXTS = 2000
MAX_RASTER_TEXTS = 200  # each text costs one extra render
MIN_TEXT = 1.2  # ink height as a percent of the image side; about 0.6 for interfaces (same as upstream)
_GLYPH_ADVANCE = 0.55  # average advance per character, in em; fonts are not measured
_INK = 0.72  # visible letter height, in em


def canvas(doc: svg_dom.SvgDocument) -> tuple[float, float, list]:
    """(width px, height px, viewBox). Fails when the size is unknown."""
    root = doc.root
    box = [float(n) for n in svg_dom.NUM.findall(root.get("viewBox", ""))]
    w, h = svg_dom.length(root.get("width")), svg_dom.length(root.get("height"))
    w = w if w and w > 0 else None
    h = h if h and h > 0 else None
    if len(box) == 4:
        if not all(map(math.isfinite, box)) or box[2] <= 0 or box[3] <= 0:
            raise AAError("the viewBox needs a width and height above zero")
    elif w and h:
        box = [0.0, 0.0, w, h]
    else:
        raise AAError('canvas size unknown: add viewBox="0 0 W H" or width and height')
    if w is None and h is None:
        w, h = box[2], box[3]
    elif w is None:
        w = h * box[2] / box[3]
    elif h is None:
        h = w * box[3] / box[2]
    return w, h, box


def _number(value: str | None, default: float) -> float:
    text = (value or "").strip()
    try:
        number = float(text[:-1]) / 100 if text.endswith("%") else float(text)
    except ValueError:
        return default
    return min(max(number, 0.0), 1.0) if math.isfinite(number) else default


def _opacity(doc, element, kind: str) -> float:
    total = 1.0
    for node in doc.chain(element):
        total *= _number(doc.own_style(node, "opacity"), 1.0)
    return total * _number(doc.inherited(element, f"{kind}-opacity"), 1.0)


def _hidden(doc, element) -> bool:
    if any((doc.own_style(n, "display") or "").strip() == "none" for n in doc.chain(element)):
        return True
    return doc.inherited(element, "visibility") in ("hidden", "collapse")


def _in_holder(doc, element) -> bool:
    return any(svg_dom.tag(n) in HOLDERS for n in doc.chain(element)[:-1])


def _font_size(doc, element) -> float:
    size = 16.0
    for node in doc.chain(element):
        value = (doc.own_style(node, "font-size") or "").strip()
        found = svg_dom.length(value, em=size, percent_of=size)
        if found is not None and found >= 0:
            size = found
    return size


def _box(doc, element, points) -> tuple:
    matrix = doc.matrix(element)
    moved = [svg_dom.apply(matrix, x, y) for x, y in points]
    xs, ys = [p[0] for p in moved], [p[1] for p in moved]
    return (min(xs), min(ys), max(xs), max(ys))


def _corners(x0, y0, x1, y1) -> list:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _shape(doc, element, view) -> tuple[tuple | None, bool]:
    """(bounding box or None when unknown, True when the box is exactly filled)."""
    name = svg_dom.tag(element)

    def get(attr, ref=None):
        return svg_dom.length(element.get(attr), percent_of=ref)

    if name == "rect":
        w, h = get("width", view[2]), get("height", view[3])
        if w is None or h is None:
            return None, False
        x, y = get("x", view[2]) or 0, get("y", view[3]) or 0
        m = doc.matrix(element)
        return _box(doc, element, _corners(x, y, x + w, y + h)), abs(m[1]) < 1e-9 and abs(m[2]) < 1e-9
    if name in ("circle", "ellipse"):
        rx = get("r" if name == "circle" else "rx", view[2])
        ry = get("r" if name == "circle" else "ry", view[3])
        if rx is None or ry is None:
            return None, False
        cx, cy = get("cx", view[2]) or 0, get("cy", view[3]) or 0
        return _box(doc, element, _corners(cx - rx, cy - ry, cx + rx, cy + ry)), False
    if name == "line":
        x1, x2 = (get(a, view[2]) or 0 for a in ("x1", "x2"))
        y1, y2 = (get(a, view[3]) or 0 for a in ("y1", "y2"))
        return _box(doc, element, [(x1, y1), (x2, y2)]), False
    if name in ("polygon", "polyline"):
        v = [float(n) for n in svg_dom.NUM.findall(element.get("points", ""))]
        if len(v) >= 4:
            return _box(doc, element, list(zip(v[::2], v[1::2]))), False
    return None, False


def _overlaps(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _covers(a, b) -> bool:
    return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]


def _paint(doc, element, default: str) -> tuple | None:
    """RGBA of the fill, None for fill:none. Raises AAError for gradients, patterns and unknown syntax."""
    value = doc.inherited(element, "fill") or default
    if value == "currentColor":
        value = doc.inherited(element, "color") or "black"
    if value in ("none", "transparent"):
        return None
    r, g, b, a = color.parse_color(value)
    return (r, g, b, a * _opacity(doc, element, "fill"))


def _first(element, attr: str, em: float, ref: float) -> float | None:
    parts = (element.get(attr) or "").replace(",", " ").split()
    return svg_dom.length(parts[0], em=em, percent_of=ref) if parts else None


def _unreadable_size(doc, element) -> str | None:
    for node in doc.chain(element):
        value = (doc.own_style(node, "font-size") or "").strip()
        if value and value != "inherit" and svg_dom.length(value, percent_of=16) is None:
            return value
    return None


def _stroke_reaches(doc, element, shape, exact, box) -> bool:
    """True when a visible stroke may paint behind the text box."""
    if doc.inherited(element, "stroke") in (None, "none", "transparent") or _opacity(doc, element, "stroke") <= 0:
        return False
    width = svg_dom.length(doc.inherited(element, "stroke-width") or "1")
    if width is None:
        return True
    if width <= 0:
        return False
    m = doc.matrix(element)
    half = width * math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) / 2
    outer = (shape[0] - half, shape[1] - half, shape[2] + half, shape[3] + half)
    inner = (shape[0] + half, shape[1] + half, shape[2] - half, shape[3] - half)
    return _overlaps(outer, box) and not (exact and _covers(inner, box))


def _runs(doc, text, view) -> list:
    """Painted text chunks of one <text>: (element, string, size, box, anchor point)."""
    out: list = []
    pen = [0.0, 0.0]

    def emit(owner, raw):
        value = re.sub(r"\s+", " ", raw or "")
        if not value.strip():
            return
        size = _font_size(doc, owner)
        width = len(value) * size * _GLYPH_ADVANCE
        anchor = doc.inherited(owner, "text-anchor")
        x = pen[0] - (width / 2 if anchor == "middle" else width if anchor == "end" else 0)
        points = _corners(x, pen[1] - 0.8 * size, x + width, pen[1] + 0.2 * size)
        out.append((owner, value.strip(), size, _box(doc, text, points), svg_dom.apply(doc.matrix(text), *pen)))
        pen[0] += width

    def walk(element):
        size = _font_size(doc, element)
        for axis, index in (("x", 0), ("y", 1)):
            at = _first(element, axis, size, view[2 + index])
            if at is not None:
                pen[index] = at
            pen[index] += _first(element, "d" + axis, size, view[2 + index]) or 0
        emit(element, element.text)
        for child in element:
            walk(child)
            emit(element, child.tail)

    walk(text)
    return out


def _external_refs(doc) -> list:
    found = []
    for element in doc.root.iter():
        href = element.get("href") or element.get(svg_dom.XLINK_HREF)
        # A plain <a> link is navigation, not a resource the renderer loads.
        if href and svg_dom.tag(element) != "a" and not href.startswith(("#", "data:")):
            found.append(href)
        texts = list(element.attrib.values())
        if svg_dom.tag(element) == "style":
            texts.append("".join(element.itertext()))
        for value in texts:
            found += [u for u in re.findall(r"url\(\s*['\"]?([^)'\"]+)", value) if not u.startswith(("#", "data:"))]
            found += re.findall(r"@import\s+['\"]([^'\"]+)", value)
    return found


def _background(doc, order, index, box, point, view) -> tuple[list | None, str]:
    """Colors possibly behind a text run, or (None, reason) when they cannot be computed."""
    stack: list = []
    for element in order[:index]:
        if svg_dom.tag(element) not in PAINTED or _hidden(doc, element):
            continue
        shape, exact = _shape(doc, element, view)
        if shape is None:
            return None, f"a <{svg_dom.tag(element)}> is painted before the text and its area is unknown"
        if _stroke_reaches(doc, element, shape, exact, box):
            return None, "a stroked shape may paint behind the text"
        if not _overlaps(shape, box):
            continue
        try:
            fill = _paint(doc, element, "black")
        except AAError:
            return None, "a gradient, pattern or unsupported fill lies behind the text"
        if fill is None or fill[3] <= 0:
            continue
        # Anti-aliased rects are exact; circles and polygons only approximate their box.
        if not (exact and _covers(shape, (point[0], box[1], point[0], box[3]))):
            return None, "a shape only partly or irregularly covers the text"
        stack.append(fill)
    bases = [(1.0, 1.0, 1.0)]
    if not stack or stack[0][3] < 1:
        bases.append((0.0, 0.0, 0.0))  # transparent page: measured on white and black, as upstream did
    for fill in stack:
        bases = [color.composite(fill, base) for base in bases]
    return bases, ""


def static_check(doc: svg_dom.SvgDocument, *, min_text: float = MIN_TEXT) -> dict:
    if not 0 <= min_text <= 100:
        raise AAError("min-text must be between 0 and 100")
    width, height, view = canvas(doc)
    scale = min(width / view[2], height / view[3])
    edges = (view[0], view[1], view[0] + view[2], view[1] + view[3])
    findings: list = []
    unverified: list = []

    def add(severity, code, message, **extra):
        findings.append({"severity": severity, "code": code, "message": message, **extra})

    def unknown(text, reason):
        unverified.append({"text": text, "reason": reason})

    root = doc.root
    if not (root.get("aria-label") or any(svg_dom.tag(c) == "title" and (c.text or "").strip() for c in root)):
        add("warning", "no_accessible_name", "no <title> or aria-label on the root (WCAG 2.2 SC 1.1.1)")
    elements = list(root.iter())
    if any(svg_dom.tag(e) == "script" for e in elements):
        add("warning", "script", "contains <script>")
    if any(k.lower().startswith("on") for e in elements for k in e.attrib):
        add("warning", "event_handler", "contains inline event handlers")
    for ref in _external_refs(doc):
        add("warning", "external_reference", f"loads an external resource: {ref[:80]}")
    if doc.unsupported_css:
        add("warning", "unsupported_css", f"CSS not evaluated: {', '.join(doc.unsupported_css[:5])}")

    order = [e for e in elements if not _in_holder(doc, e)]
    texts = [e for e in order if svg_dom.tag(e) == "text"]
    if len(texts) > MAX_TEXTS:
        raise AAError(f"more than {MAX_TEXTS} text elements; split the file")
    for text in texts:
        label = " ".join("".join(text.itertext()).split())[:40] or "(empty)"
        runs = _runs(doc, text, view)
        if not runs or _hidden(doc, text) or all(r[2] * scale <= 0 or _opacity(doc, r[0], "fill") <= 0 for r in runs):
            add("error", "draws_nothing", f"text '{label}' draws nothing", text=label)
            continue
        if any(svg_dom.tag(e) == "textPath" for e in text.iter()):
            unknown(label, "textPath: position, size fit and contrast need a render")
            continue
        if (doc.inherited(text, "writing-mode") or "").startswith(("tb", "vertical")):
            unknown(label, "vertical writing mode needs a render")
            continue
        index = order.index(text)
        matrix = doc.matrix(text)
        stretch = math.sqrt(abs(matrix[0] * matrix[3] - matrix[1] * matrix[2]))
        for owner, value, size, box, point in runs:
            short = value[:40]
            px = size * stretch * scale
            share = _INK * size * stretch / max(view[2], view[3]) * 100
            if share < min_text:
                add("error", "very_small_text",
                    f"text '{short}' is about {share:.1f}% of the image side (want {min_text:g}%+)", text=short)
            if not (edges[0] <= point[0] <= edges[2] and edges[1] <= point[1] <= edges[3]):
                add("error", "off_canvas", f"text '{short}' is anchored off the canvas", text=short)
                continue
            if not _covers(edges, box):
                add("warning", "may_overflow", f"text '{short}' may run off an edge (estimated width)", text=short)
            covered = False
            for later in order[index + 1:]:
                if svg_dom.tag(later) not in PAINTED or _hidden(doc, later):
                    continue
                shape, exact = _shape(doc, later, view)
                if shape is None:
                    unknown(short, f"a <{svg_dom.tag(later)}> painted over the text has an unknown area")
                    break
                if _stroke_reaches(doc, later, shape, exact, box):
                    unknown(short, "a stroked shape may paint over the text")
                    break
                if covered or svg_dom.tag(later) == "line" or not _overlaps(shape, box):
                    continue
                try:
                    fill = _paint(doc, later, "black")
                except AAError:
                    fill = (0, 0, 0, 1)
                if fill and fill[3] > 0.04:
                    add("warning", "maybe_covered", f"text '{short}' may be covered by a later shape", text=short)
                    covered = True
            bad_size = _unreadable_size(doc, owner)
            if bad_size:
                unknown(short, f"font size not evaluated: {bad_size[:60]}")
                continue
            if doc.unsupported_css:
                unknown(short, "stylesheet uses selectors that are not evaluated")
                continue
            if any(doc.own_style(n, "filter") or doc.own_style(n, "mask") for n in doc.chain(owner)):
                unknown(short, "filter or mask changes the rendered color")
                continue
            try:
                fill = _paint(doc, owner, "black")
            except AAError as exc:
                unknown(short, str(exc))
                continue
            if fill is None:
                if doc.inherited(owner, "stroke") in (None, "none"):
                    add("error", "draws_nothing", f"text '{short}' draws nothing", text=short)
                else:
                    unknown(short, "outline-only text needs a render")
                continue
            backgrounds, reason = _background(doc, order, index, box, point, view)
            if backgrounds is None:
                unknown(short, reason)
                continue
            alpha_fill = (*fill[:3], fill[3])
            # For a see-through page the better of white and black counts.
            ratio, back = max((color.contrast_ratio(color.composite(alpha_fill, b), b), b) for b in backgrounds)
            weight = doc.inherited(owner, "font-weight") or "400"
            bold = weight in ("bold", "bolder") or (weight.isdigit() and int(weight) >= 700)
            need = color.required_ratio(px, bold)
            if len(backgrounds) > 1:
                # bases[0] is the white page, bases[1] the black one.
                on_white, on_black = (
                    color.contrast_ratio(color.composite(alpha_fill, b), b) for b in backgrounds)
                if on_white < need <= on_black:
                    unknown(short, "see-through canvas: fails on white, passes on black")
                    continue
                if on_black < need <= on_white:
                    add("warning", "background_dependent",
                        f"text '{short}': see-through canvas; passes on white, fails on black", text=short)
            if ratio < need:
                add("error", "low_contrast",
                    f"text '{short}': {ratio:.2f}:1, WCAG 2.2 AA wants {need:g}:1", text=short,
                    wcag22_ratio=round(ratio, 2), required=need,
                    apca_lc_complementary=round(color.apca_lc(color.composite(alpha_fill, back), back), 1))

    errors = sum(f["severity"] == "error" for f in findings)
    status = "fail" if errors else "incomplete" if unverified else "pass"
    return {
        "canvas": {"width": round(width, 2), "height": round(height, 2), "viewBox": view},
        "texts_checked": len(texts),
        "findings": findings,
        "unverified": unverified,
        "status": status,
        "passed": status == "pass",
        "geometry": "estimated from attributes; fonts are not measured",
    }


# ---------------------------------------------------------------- raster layer


def find_renderer():
    """(name, render(svg_bytes, width) -> png bytes) or None. Pillow is required to read the pixels."""
    try:
        import PIL.Image  # noqa: F401
    except ImportError:
        return None
    try:
        import resvg_py

        def with_resvg(data, width):
            return bytes(resvg_py.svg_to_bytes(svg_string=data.decode("utf-8"), width=width))

        return ("resvg_py", with_resvg)
    except ImportError:
        pass
    rsvg = shutil.which("rsvg-convert")
    if rsvg:

        def with_rsvg(data, width):
            done = subprocess.run([rsvg, "-w", str(width)], input=data, capture_output=True, timeout=120, check=False)
            if done.returncode:
                raise RuntimeError(done.stderr.decode("utf-8", "replace")[:300] or f"exit {done.returncode}")
            return done.stdout

        return ("rsvg-convert", with_rsvg)
    try:
        import cairosvg
    except (ImportError, OSError):
        return None
    return ("cairosvg", lambda data, width: cairosvg.svg2png(bytestring=data, output_width=width))


def _png(data: bytes):
    from PIL import Image

    image = Image.open(io.BytesIO(data)).convert("RGBA")
    page = Image.new("RGBA", image.size, (255, 255, 255, 255))
    page.alpha_composite(image)
    return page.convert("RGB")


def _serialize(root) -> bytes:
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    return ET.tostring(root)


def raster_check(doc, render, *, width: int) -> tuple[list, bytes]:
    """Render with and without each text; measure what the text really changes."""
    from PIL import ImageChops

    width_px, height_px, _ = canvas(doc)
    if width * width * height_px / width_px > 40_000_000:
        raise AAError("the image is too tall or large to render at this width")
    full_bytes = render(_serialize(doc.root), width)
    full = _png(full_bytes)
    findings: list = []
    texts = [e for e in doc.root.iter() if svg_dom.tag(e) == "text" and not _in_holder(doc, e)]
    if len(texts) > MAX_RASTER_TEXTS:
        raise AAError(f"raster mode handles at most {MAX_RASTER_TEXTS} text elements")
    positions = {e: i for i, e in enumerate(doc.root.iter())}
    for text in texts:
        label = " ".join("".join(text.itertext()).split())[:40] or "(empty)"
        clone = copy.deepcopy(doc.root)
        target = list(clone.iter())[positions[text]]
        for node in target.iter():
            node.set("style", node.get("style", "") + ";display:none")
        without = _png(render(_serialize(clone), width))
        if without.size != full.size:
            raise AAError("renderer returned images of different sizes")
        mask = ImageChops.difference(full, without).convert("L").point(lambda v: 255 if v > 8 else 0)
        region = mask.getbbox()
        if not region:
            findings.append({"severity": "error", "code": "invisible_rendered", "text": label,
                             "message": f"text '{label}' changes no pixel: invisible or fully covered"})
            continue
        samples = []
        a, b, m = full.load(), without.load(), mask.load()
        for y in range(region[1], region[3]):
            for x in range(region[0], region[2]):
                if m[x, y]:
                    fg = tuple(c / 255 for c in a[x, y])
                    bg = tuple(c / 255 for c in b[x, y])
                    samples.append((color.contrast_ratio(fg, bg), fg, bg))
        samples.sort()
        # The upper part of the distribution is solid ink; the low tail is anti-aliased edges.
        ratio = samples[int(len(samples) * 0.75)][0]
        if ratio < 3.0:
            findings.append({"severity": "error", "code": "low_contrast_rendered", "text": label,
                             "message": f"text '{label}': rendered contrast about {ratio:.2f}:1, under 3:1",
                             "wcag22_ratio": round(ratio, 2), "required": 3.0})
    return findings, full_bytes


# ---------------------------------------------------------------- CLI


def check_file(path, *, mode: str = "auto", min_text: float = MIN_TEXT, width: int = 800,
               small: int = 64, out: str | None = None) -> dict:
    if not 100 <= width <= 4000 or not 8 <= small <= 1024:
        raise AAError("width must be 100..4000 and small 8..1024")
    doc = svg_dom.load_svg(path)
    result = static_check(doc, min_text=min_text)
    result.update(mode_used="static", rendered=False, degraded=False, warnings=[])
    if mode == "static":
        return result

    def degrade(reason, exit_code=EXIT_MISSING_EXTRA):
        if mode == "raster":
            raise AAError(reason, exit_code)
        result.update(degraded=True)
        result["warnings"].append(f"{reason}; static checks only")
        return result

    renderer = find_renderer()
    if renderer is None:
        return degrade("no SVG renderer with Pillow available (install the [visual] extra)")
    if _external_refs(doc):
        return degrade("not rendered: the SVG references external resources", 1)
    name, render = renderer
    try:
        findings, full = raster_check(doc, render, width=width)
        small_png = render(_serialize(doc.root), small) if out else None
    except AAError as exc:
        return degrade(str(exc), exc.exit_code)
    except Exception as exc:  # third-party renderers raise their own types
        return degrade(f"{name} could not render: {exc}", 1)
    if out:
        try:
            os.makedirs(out, exist_ok=True)
            result["renders"] = {}
            for key, data in (("full", full), ("small", small_png)):
                target = os.path.join(out, f"{key}.png")
                with open(target, "wb") as handle:
                    handle.write(data)
                result["renders"][key] = target
        except OSError as exc:
            raise AAError(f"cannot write renders: {exc}", EXIT_IO) from None
    result["findings"] += findings
    if any(f["severity"] == "error" for f in result["findings"]):
        result["status"], result["passed"] = "fail", False
    result.update(mode_used="raster", rendered=True, renderer=name)
    return result


def _handle(args) -> dict:
    out = None if args.incognito else args.out
    result = check_file(args.svg, mode=args.mode, min_text=args.min_text, width=args.width,
                        small=args.small, out=out)
    if args.out and args.incognito:
        result["warnings"].append("incognito: renders not written")
    elif args.out and not result["rendered"]:
        result["warnings"].append("nothing written to --out: no render happened")
    if args.strict and not result["passed"]:
        details = [f"{f['code']}: {f['message']}" for f in result["findings"] if f["severity"] == "error"]
        details += [f"unverified '{u['text']}': {u['reason']}" for u in result["unverified"]]
        raise AAError("SVG check did not pass: " + "; ".join(details[:10]))
    return result


def register(subparsers, common) -> None:
    p = subparsers.add_parser("check", parents=[common], help="check an SVG's text, contrast and safety")
    p.add_argument("svg")
    p.add_argument("--mode", choices=("auto", "static", "raster"), default="auto")
    p.add_argument("--min-text", type=float, default=MIN_TEXT,
                   help="smallest text height, percent of image side; about 0.6 for interfaces")
    p.add_argument("--width", type=int, default=800, help="raster width in px")
    p.add_argument("--small", type=int, default=64, help="icon render width in px")
    p.add_argument("--out", help="directory for full.png and small.png (raster only)")
    p.add_argument("--strict", action="store_true", help="exit 1 unless everything passed")
    p.set_defaults(handler=_handle)
