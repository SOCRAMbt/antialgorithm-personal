"""Safe stdlib SVG parsing plus the small part of CSS and geometry the static checks need.

Internal DTD subsets and entity declarations are refused, so there is no entity
expansion and no XXE. External DTDs named by a plain DOCTYPE are never fetched.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from xml.parsers import expat

from .schema import EXIT_IO, AAError

MAX_BYTES = 5_000_000
MAX_ELEMENTS = 100_000
MAX_DEPTH = 200
MAX_CSS_RULES = 2000
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
NUM = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")
_LENGTH = re.compile(rf"({NUM.pattern})(?:\s*(px|pt|pc|in|cm|mm|q|em|ex|%))?$", re.IGNORECASE)
_UNITS = {"px": 1, "pt": 4 / 3, "pc": 16, "in": 96, "cm": 96 / 2.54, "mm": 96 / 25.4, "q": 96 / 101.6}
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def tag(element) -> str:
    return element.tag.split("}")[-1]


class SvgDocument:
    def __init__(self, root) -> None:
        self.root = root
        self.parent = {child: node for node in root.iter() for child in node}
        self.rules, self.unsupported_css = _stylesheet(root)

    def chain(self, element) -> list:
        """Ancestors from the root down to and including `element`."""
        out = []
        while element is not None:
            out.append(element)
            element = self.parent.get(element)
        return out[::-1]

    def own_style(self, element, prop: str) -> str | None:
        """Cascade for one element: attribute < stylesheet < style attribute."""
        value = element.get(prop)
        best = None
        for order, (specificity, selector, decls) in enumerate(self.rules):
            if prop in decls and _matches(element, selector):
                key = (specificity, order)
                if best is None or key >= best[0]:
                    best = (key, decls[prop])
        if best:
            value = best[1]
        inline = _declarations(element.get("style", "")).get(prop)
        return inline if inline is not None else value

    def inherited(self, element, prop: str) -> str | None:
        for node in reversed(self.chain(element)):
            value = self.own_style(node, prop)
            if value is not None and value.strip() != "inherit":
                return value.strip()
        return None

    def matrix(self, element) -> tuple:
        total = IDENTITY
        for node in self.chain(element):
            total = multiply(total, transform(node.get("transform")))
        return total


def parse_svg(data: bytes) -> SvgDocument:
    if len(data) > MAX_BYTES:
        raise AAError(f"SVG is larger than {MAX_BYTES} bytes")
    if data[:2] == b"\x1f\x8b":
        raise AAError("SVG is gzip-compressed (svgz); unzip it first")
    builder = ET.TreeBuilder()
    parser = expat.ParserCreate(namespace_separator="}")
    parser.buffer_text = True
    count = [0, 0]  # elements, depth

    def name(raw: str) -> str:
        return "{" + raw if "}" in raw else raw

    def doctype(_name, _system, _public, has_internal_subset):
        if has_internal_subset:
            raise AAError("SVG has an internal DTD subset; refused (entity expansion risk)")

    def entity(*_args):
        raise AAError("SVG declares entities; refused (entity expansion risk)")

    def start(tag_name, attrs):
        count[0] += 1
        count[1] += 1
        if count[0] > MAX_ELEMENTS or count[1] > MAX_DEPTH:
            raise AAError("SVG has too many elements or nests too deeply")
        builder.start(name(tag_name), {name(k): v for k, v in attrs.items()})

    def end(tag_name):
        count[1] -= 1
        builder.end(name(tag_name))

    parser.StartDoctypeDeclHandler = doctype
    parser.EntityDeclHandler = entity
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = builder.data
    try:
        parser.Parse(data, True)
        root = builder.close()
    except (expat.ExpatError, ET.ParseError, ValueError, LookupError) as exc:
        raise AAError(f"not valid SVG XML: {exc}") from None
    if tag(root) != "svg":
        raise AAError(f"root element is <{tag(root)}>, not <svg>")
    return SvgDocument(root)


def load_svg(path) -> SvgDocument:
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError as exc:
        raise AAError(f"cannot open {path}: {exc.strerror}", EXIT_IO) from None
    return parse_svg(data)


# ---------------------------------------------------------------- CSS subset

_SIMPLE = re.compile(r"([A-Za-z][\w-]*|\*)?((?:[.#][\w-]+)*)$")


_SIZE_KEYWORDS = {"xx-small", "x-small", "small", "medium", "large", "x-large", "xx-large", "smaller", "larger"}


def _font_shorthand(value: str) -> dict:
    """Size and weight from `font:`. An unreadable shorthand yields a size no check will accept."""
    weight = "400"
    for token in value.lower().split():
        size = token.partition("/")[0]
        match = _LENGTH.match(size)
        if size in _SIZE_KEYWORDS or (match and (match.group(2) or match.group(1) == "0")):
            return {"font-size": size, "font-weight": weight}
        if token in ("bold", "bolder") or re.fullmatch(r"[1-9]00", token):
            weight = token
    return {"font-size": f"font: {value}"}


def _declarations(text: str) -> dict:
    out = {}
    for decl in text.split(";"):
        key, sep, value = decl.partition(":")
        if sep:
            key, value = key.strip().lower(), value.replace("!important", "").strip()
            out[key] = value
            if key == "font":
                out.update(_font_shorthand(value))
    return out


def _stylesheet(root) -> tuple[list, list]:
    """Simple selectors (tag, .class, #id and compounds). Anything else is reported, not guessed."""
    rules: list = []
    unsupported: list = []
    for element in root.iter():
        if tag(element) != "style":
            continue
        css = _strip_comments("".join(element.itertext()))
        if "@" in css:
            unsupported.append("at-rule")
        # split, not a regex: untrusted CSS must not cause quadratic backtracking
        for block in css.split("}"):
            selectors, brace, body = block.rpartition("{")
            if not brace:
                continue
            for selector in selectors.split(","):
                match = _SIMPLE.match(selector.strip())
                if not match or not selector.strip():
                    unsupported.append(selector.strip())
                    continue
                name = match.group(1) if match.group(1) != "*" else None
                ids = re.findall(r"#([\w-]+)", match.group(2))
                classes = re.findall(r"\.([\w-]+)", match.group(2))
                specificity = (len(ids), len(classes), 1 if name else 0)
                rules.append((specificity, (name, ids, classes), _declarations(body)))
                if len(rules) > MAX_CSS_RULES:
                    raise AAError("stylesheet has too many rules")
    return rules, unsupported


def _strip_comments(css: str) -> str:
    head, *rest = css.split("/*")
    return head + "".join(part.partition("*/")[2] for part in rest)


def _matches(element, selector) -> bool:
    name, ids, classes = selector
    have = element.get("class", "").split()
    return (
        (name is None or tag(element) == name)
        and all(element.get("id") == i for i in ids)
        and all(c in have for c in classes)
    )


# ---------------------------------------------------------------- lengths and transforms


def length(value: str | None, *, em: float = 16.0, percent_of: float | None = None) -> float | None:
    match = _LENGTH.match((value or "").strip())
    if not match:
        return None
    number, unit = float(match.group(1)), (match.group(2) or "px").lower()
    if unit == "%":
        result = None if percent_of is None else number * percent_of / 100
    elif unit in ("em", "ex"):
        result = number * em / (1 if unit == "em" else 2)
    else:
        result = number * _UNITS[unit]
    return result if result is not None and math.isfinite(result) else None


def multiply(a: tuple, b: tuple) -> tuple:
    return (
        a[0] * b[0] + a[2] * b[1],
        a[1] * b[0] + a[3] * b[1],
        a[0] * b[2] + a[2] * b[3],
        a[1] * b[2] + a[3] * b[3],
        a[0] * b[4] + a[2] * b[5] + a[4],
        a[1] * b[4] + a[3] * b[5] + a[5],
    )


def apply(m: tuple, x: float, y: float) -> tuple:
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def transform(value: str | None) -> tuple:
    total = IDENTITY
    for kind, raw in re.findall(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^()]*)\)", value or ""):
        v = [float(n) for n in NUM.findall(raw)]
        if not v or not all(map(math.isfinite, v)):
            continue
        angle = math.radians(v[0])
        step = IDENTITY
        if kind == "matrix" and len(v) == 6:
            step = tuple(v)
        elif kind == "translate":
            step = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif kind == "scale":
            step = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif kind == "rotate":
            cos, sin = math.cos(angle), math.sin(angle)
            step = (cos, sin, -sin, cos, 0, 0)
            if len(v) == 3:
                step = multiply(multiply((1, 0, 0, 1, v[1], v[2]), step), (1, 0, 0, 1, -v[1], -v[2]))
        elif kind == "skewX":
            step = (1, 0, math.tan(angle), 1, 0, 0)
        elif kind == "skewY":
            step = (1, math.tan(angle), 0, 1, 0, 0)
        total = multiply(total, step)
    return total
