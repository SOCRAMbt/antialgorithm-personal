"""DesignProgram, design tokens, color math, contrast and the functional UX contract.

WCAG 2.2 is the only normative contrast reference here. APCA is reported as a
complementary perceptual figure and never decides pass or fail.
"""

from __future__ import annotations

import colorsys
import json
import math
import re

from .schema import EXIT_IO, EXIT_USAGE, AAError

# ---------------------------------------------------------------- color

_NAMED = dict(
    pair.split(":")
    for pair in (
        "black:000000 silver:c0c0c0 gray:808080 grey:808080 white:ffffff maroon:800000 red:ff0000 "
        "purple:800080 fuchsia:ff00ff magenta:ff00ff green:008000 lime:00ff00 olive:808000 yellow:ffff00 "
        "navy:000080 blue:0000ff teal:008080 aqua:00ffff cyan:00ffff orange:ffa500 pink:ffc0cb brown:a52a2a "
        "gold:ffd700 beige:f5f5dc ivory:fffff0 coral:ff7f50 crimson:dc143c indigo:4b0082 violet:ee82ee "
        "darkgray:a9a9a9 darkgrey:a9a9a9 lightgray:d3d3d3 lightgrey:d3d3d3 dimgray:696969 darkred:8b0000 "
        "darkblue:00008b darkgreen:006400 whitesmoke:f5f5f5 tomato:ff6347 salmon:fa8072 khaki:f0e68c "
        "tan:d2b48c"
    ).split()
)


def _channel(text: str, scale: float) -> float:
    text = text.strip()
    value = float(text[:-1]) / 100 if text.endswith("%") else float(text) / scale
    if not math.isfinite(value):
        raise ValueError(text)
    return min(max(value, 0.0), 1.0)


def parse_color(value: str) -> tuple[float, float, float, float]:
    """Return (r, g, b, a) in 0..1 for hex, rgb(), hsl(), oklch() and common names."""
    text = str(value).strip().lower()
    bad = AAError(f"unsupported color: {value!r}")
    if text in _NAMED:
        text = "#" + _NAMED[text]
    try:
        if text.startswith("#"):
            digits = text[1:]
            if len(digits) in (3, 4):
                digits = "".join(c * 2 for c in digits)
            if len(digits) not in (6, 8):
                raise bad
            parts = [int(digits[i : i + 2], 16) / 255 for i in range(0, len(digits), 2)]
            return (parts[0], parts[1], parts[2], parts[3] if len(parts) == 4 else 1.0)
        match = re.fullmatch(r"(rgba?|hsla?|oklch)\((.*)\)", text)
        if not match:
            raise bad
        kind = match.group(1)
        args = [a for a in re.split(r"[\s,/]+", match.group(2).strip()) if a]
        if len(args) not in (3, 4):
            raise bad
        alpha = _channel(args[3], 1) if len(args) == 4 else 1.0
        if kind.startswith("rgb"):
            r, g, b = (_channel(a, 255) for a in args[:3])
        elif kind.startswith("hsl"):
            hue = float(args[0].removesuffix("deg")) / 360 % 1
            r, g, b = colorsys.hls_to_rgb(hue, _channel(args[2], 100), _channel(args[1], 100))
        else:
            lightness = _channel(args[0], 1)
            chroma = float(args[1])
            hue = float(args[2].removesuffix("deg"))
            if not (math.isfinite(chroma) and math.isfinite(hue)):
                raise bad
            r, g, b = oklch_to_srgb((lightness, chroma, hue))
        return (r, g, b, alpha)
    except ValueError:
        raise bad from None


def to_hex(rgb) -> str:
    return "#" + "".join(f"{round(min(max(c, 0), 1) * 255):02x}" for c in rgb[:3])


def _linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _encode(c: float) -> float:
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _cbrt(x: float) -> float:
    return math.copysign(abs(x) ** (1 / 3), x)


def srgb_to_oklch(rgb) -> tuple[float, float, float]:
    r, g, b = (_linear(c) for c in rgb[:3])
    l = _cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = _cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = _cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    chroma = math.hypot(a, bb)
    hue = math.degrees(math.atan2(bb, a)) % 360 if chroma > 1e-6 else 0.0
    return (lightness, chroma, hue)


def _oklch_linear(lch) -> tuple[float, float, float]:
    lightness, chroma, hue = lch
    a = chroma * math.cos(math.radians(hue))
    b = chroma * math.sin(math.radians(hue))
    l = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def in_gamut(lch) -> bool:
    return all(-1e-4 <= c <= 1 + 1e-4 for c in _oklch_linear(lch))


def oklch_to_srgb(lch) -> tuple[float, float, float]:
    """Convert to sRGB; out-of-gamut colors keep lightness and hue and lose chroma."""
    lightness, chroma, hue = lch
    lightness = min(max(lightness, 0.0), 1.0)
    if not in_gamut((lightness, chroma, hue)):
        low, high = 0.0, chroma
        for _ in range(30):
            mid = (low + high) / 2
            low, high = (mid, high) if in_gamut((lightness, mid, hue)) else (low, mid)
        chroma = low
    r, g, b = (min(max(_encode(min(max(c, 0.0), 1.0)), 0.0), 1.0) for c in _oklch_linear((lightness, chroma, hue)))
    return (r, g, b)


# ---------------------------------------------------------------- contrast


def relative_luminance(rgb) -> float:
    r, g, b = (_linear(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a, b) -> float:
    """WCAG 2.2 contrast ratio of two opaque sRGB colors."""
    light, dark = sorted((relative_luminance(a), relative_luminance(b)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def composite(top, bottom) -> tuple[float, float, float]:
    alpha = top[3] if len(top) == 4 else 1.0
    return tuple(top[i] * alpha + bottom[i] * (1 - alpha) for i in range(3))


def apca_lc(text, background) -> float:
    """APCA-W3 0.0.98G-4g lightness contrast. Complementary only, not WCAG 2.2."""

    def y(rgb):
        value = 0.2126729 * rgb[0] ** 2.4 + 0.7151522 * rgb[1] ** 2.4 + 0.0721750 * rgb[2] ** 2.4
        return value + (0.022 - value) ** 1.414 if value < 0.022 else value

    yt, yb = y(text), y(background)
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        s = (yb**0.56 - yt**0.57) * 1.14
        return 0.0 if s < 0.1 else (s - 0.027) * 100
    s = (yb**0.65 - yt**0.62) * 1.14
    return 0.0 if s > -0.1 else (s + 0.027) * 100


def required_ratio(size_px: float = 16.0, bold: bool = False, usage: str = "text") -> float:
    """AA minimum: SC 1.4.3 for text, SC 1.4.11 for non-text."""
    if usage == "non_text":
        return 3.0
    large = size_px >= 24 or (bold and size_px >= 18.66)
    return 3.0 if large else 4.5


def wcag_evaluate(fg: str, bg: str, size_px: float = 16.0, bold: bool = False, usage: str = "text") -> dict:
    back = parse_color(bg)
    if back[3] < 1:
        raise AAError("background must be opaque to measure contrast")
    ratio = contrast_ratio(composite(parse_color(fg), back), back)
    need = required_ratio(size_px, bold, usage)
    return {"ratio": round(ratio, 2), "required": need, "passes": ratio >= need, "level": "AA", "normative": True}


def contrast_report(fg: str, bg: str, size_px: float = 16.0, bold: bool = False, usage: str = "text") -> dict:
    wcag = wcag_evaluate(fg, bg, size_px, bold, usage)
    back = parse_color(bg)
    return {
        "wcag22": wcag,
        "apca": {
            "lc": round(apca_lc(composite(parse_color(fg), back), back[:3]), 2),
            "normative": False,
            "note": "complementary perceptual analysis; not WCAG 2.2 conformance",
        },
    }


# ---------------------------------------------------------------- tokens (DTCG-style)

_ALIAS = re.compile(r"\{([^{}]+)\}")


def _walk_tokens(node: dict, path: tuple, inherited: str | None, out: dict, problems: list) -> None:
    kind = node.get("$type", inherited)
    if "$value" in node:
        out[".".join(path)] = (kind, node["$value"])
        return
    for name, child in node.items():
        if name.startswith("$"):
            continue
        if any(c in name for c in ".{}"):
            problems.append(f"token name {name!r} may not contain '.', '{{' or '}}'")
        elif not isinstance(child, dict):
            problems.append(f"{'.'.join((*path, name))}: expected a token or group object")
        else:
            _walk_tokens(child, (*path, name), kind, out, problems)


def _token_problem(kind: str, value) -> str | None:
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

    if kind == "color":
        if isinstance(value, dict):
            parts = value.get("components")
            if value.get("colorSpace") not in ("srgb", "oklch") or not (
                isinstance(parts, list) and len(parts) == 3 and all(map(number, parts))
            ):
                return "color object needs colorSpace srgb|oklch and three numeric components"
            return None
        try:
            parse_color(value)
        except AAError:
            return f"not a color: {value!r}"
    elif kind == "dimension":
        if not (isinstance(value, dict) and number(value.get("value")) and value.get("unit") in ("px", "rem")):
            return 'dimension must be {"value": number, "unit": "px"|"rem"}'
    elif kind == "number":
        if not number(value):
            return "number must be numeric"
    elif kind == "fontFamily":
        if not (isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value))):
            return "fontFamily must be a string or list of strings"
    else:
        return f"missing or unsupported $type: {kind!r}"
    return None


def _resolve(tokens: dict) -> tuple[dict, list]:
    if not isinstance(tokens, dict):
        return {}, ["tokens must be a JSON object"]
    flat: dict = {}
    problems: list = []
    _walk_tokens(tokens, (), None, flat, problems)
    resolved = {}
    for name, (kind, value) in flat.items():
        seen = [name]
        while isinstance(value, str) and (alias := _ALIAS.fullmatch(value)):
            target = alias.group(1)
            if target in seen:
                problems.append(f"{name}: alias cycle through {target}")
                break
            if target not in flat:
                problems.append(f"{name}: unknown alias {target}")
                break
            seen.append(target)
            target_kind, value = flat[target]
            kind = kind or target_kind
        else:
            resolved[name] = {"type": kind, "value": value}
            problem = _token_problem(kind, value)
            if problem:
                problems.append(f"{name}: {problem}")
    return resolved, problems


def resolve_tokens(tokens: dict) -> dict:
    resolved, problems = _resolve(tokens)
    if problems:
        raise AAError("invalid tokens: " + "; ".join(problems))
    return resolved


def validate_tokens(tokens: dict) -> list[str]:
    return _resolve(tokens)[1]


# ---------------------------------------------------------------- functional UX contract

_TYPE_WORDS = {
    3: "dashboard dashboards admin console table tables spreadsheet crm erp trading monitoring operations "
    "operational backoffice inventory clinical panel tablero planilla inventario",
    2: "app mobile saas product ecommerce shop store checkout onboarding settings form docs portal banking "
    "tienda formulario",
    1: "poster cover editorial campaign zine exhibition portfolio promo art illustration identity landing "
    "afiche portada campaña muestra",
}
TYPE_NAMES = {1: "expressive/editorial", 2: "hybrid", 3: "operational/high density"}
# Largest font size allowed as a multiple of body size. Type 1 has no cap. Configurable hypotheses, not standards.
SCALE_CAP = {2: 3.0, 3: 2.0}
REQUIRED_STATES = frozenset({"default", "hover", "focus", "active", "disabled", "loading", "error", "empty"})
ROUGH_BELOW = 0.4

_INVARIANTS = [
    ("contrast", "1.4.3", "Text 4.5:1 (large 3:1)."),
    ("non_text_contrast", "1.4.11", "Controls, states and meaningful graphics 3:1."),
    ("labels_names", "3.3.2 / 4.1.2", "Inputs have labels; every control has an accessible name and role."),
    ("focus_not_obscured", "2.4.11", "The focused element is not entirely hidden by author content."),
    ("keyboard", "2.1.1", "Every function works from a keyboard."),
    ("focus", "2.4.7", "Keyboard focus is visible."),
    ("target_size", "2.5.8", "Pointer targets are at least 24x24 CSS px or have equivalent spacing."),
    ("no_color_only", "1.4.1", "Color is never the only carrier of meaning."),
    ("reflow", "1.4.10", "Content reflows at 320 CSS px (two-dimensional data tables excepted)."),
    ("text_resize", "1.4.4", "Text resizes to 200% without loss of content or function."),
    ("reduced_motion", "2.3.3 (AAA, project rule)", "Non-essential motion respects reduced-motion."),
    ("states", "project rule", "Interactive elements define: " + ", ".join(sorted(REQUIRED_STATES)) + "."),
    ("critical_functions", "project rule", "No user task or function is removed for the sake of the look."),
]
_ZONES = {
    1: (["composition", "typographic scale", "color", "materiality", "navigation metaphor"], ["grid", "motion"]),
    2: (["information hierarchy", "data representation", "color", "illustration"], ["layout", "navigation", "motion"]),
    3: (["information hierarchy", "data representation", "density"], ["color", "grouping", "defaults"]),
}
DECORATION_QUESTIONS = {
    "serves_task": "Does it help the user's main task or the piece's message?",
    "keeps_function": "Is every function still as easy to find and operate?",
    "keeps_access": "Does it keep contrast, keyboard use and non-color cues intact?",
    "survives_swap": "Would replacing it with the conventional option lose real information?",
}


def classify(brief: str) -> dict:
    """Keyword heuristic for Type 1/2/3. When signals are mixed the more operational type wins."""
    words = set(re.findall(r"\w+", str(brief).lower()))
    hits = {t: sorted(words & set(text.split())) for t, text in _TYPE_WORDS.items()}
    ux_type = next((t for t in (3, 2, 1) if hits[t]), None)
    return {
        "ux_type": ux_type or 2,
        "name": TYPE_NAMES[ux_type or 2],
        "signals": hits.get(ux_type, []),
        "uncertain": ux_type is None or sum(bool(v) for v in hits.values()) > 1,
    }


def _check_type(ux_type) -> int:
    if ux_type not in (1, 2, 3):
        raise AAError("ux_type must be 1, 2 or 3")
    return ux_type


def ux_contract(ux_type: int) -> dict:
    _check_type(ux_type)
    invariable = [{"id": i, "reference": ref, "rule": rule} for i, ref, rule in _INVARIANTS]
    if ux_type in SCALE_CAP:
        rule = f"No poster scale: largest text at most {SCALE_CAP[ux_type]:g}x body size."
        invariable.append({"id": "no_poster_scale", "reference": "project rule", "rule": rule})
    innovation, adaptive = _ZONES[ux_type]
    return {
        "ux_type": ux_type,
        "name": TYPE_NAMES[ux_type],
        "innovation": innovation,
        "adaptive": adaptive,
        "invariable": invariable,
        "decoration_test": DECORATION_QUESTIONS,
    }


def decoration_test(answers: dict) -> dict:
    missing = [q for q in DECORATION_QUESTIONS if answers.get(q) is not True]
    return {"keep": not missing, "failed_or_unanswered": missing}


def validate_interface(spec: dict) -> dict:
    """Check declared facts against the contract. Undeclared facts are 'not_checked', never passed.

    This audits what the caller declares; it does not inspect a running interface.
    """
    ux_type = _check_type(spec.get("ux_type"))
    failures: list = []
    not_checked: list = []

    def verdict(invariant: str, problems: list | None) -> None:
        if problems is None:
            not_checked.append(invariant)
        else:
            failures.extend({"invariant": invariant, "detail": p} for p in problems)

    def flag(invariant: str, key: str, bad: bool, detail: str) -> None:
        value = spec.get(key)
        # "false", 0 or null are not declarations; only real booleans count.
        verdict(invariant, None if not isinstance(value, bool) else [detail] if value is bad else [])

    pairs = spec.get("text_pairs") or []
    for invariant, non_text in (("contrast", False), ("non_text_contrast", True)):
        group = [p for p in pairs if (p.get("usage") == "non_text") is non_text]
        problems = []
        for pair in group:
            result = wcag_evaluate(
                pair["fg"], pair["bg"], pair.get("size_px", 16), pair.get("bold") is True,
                "non_text" if non_text else "text",
            )
            if not result["passes"]:
                problems.append(f"{pair['fg']} on {pair['bg']}: {result['ratio']}:1, needs {result['required']}:1")
        verdict(invariant, problems if group else None)
    targets = spec.get("targets")
    verdict(
        "target_size",
        None
        if not targets
        else [
            f"{t.get('name', '?')}: {t['width']}x{t['height']} px is under 24x24 and declares no spacing"
            for t in targets
            if min(t["width"], t["height"]) < 24 and t.get("spaced") is not True
        ],
    )
    flag("keyboard", "keyboard_operable", False, "not keyboard operable")
    flag("focus", "visible_focus", False, "no visible focus")
    flag("labels_names", "labels_and_names", False, "inputs or controls lack labels or accessible names")
    flag("focus_not_obscured", "focus_not_obscured", False, "focused element can be hidden by other content")
    flag("no_color_only", "color_only_meaning", True, "meaning is carried by color alone")
    flag("reflow", "reflow_320", False, "does not reflow at 320 px")
    flag("text_resize", "text_resize_200", False, "breaks at 200% text size")
    flag("reduced_motion", "reduced_motion", False, "ignores reduced motion")
    states = spec.get("states")
    missing = sorted(REQUIRED_STATES - set(states or ()))
    verdict("states", None if states is None else [f"missing states: {', '.join(missing)}"] if missing else [])
    removed = spec.get("removed_functions")
    verdict("critical_functions", None if removed is None else [f"removed: {name}" for name in removed])
    if ux_type in SCALE_CAP:
        body, largest = spec.get("body_px"), spec.get("max_font_px")
        cap = SCALE_CAP[ux_type]
        verdict(
            "no_poster_scale",
            None
            if not body or not largest
            else [f"poster scale: {largest}px is over {cap:g}x the {body}px body"]
            if largest > body * cap
            else [],
        )
    status = "fail" if failures else "incomplete" if not_checked else "pass"
    return {"ux_type": ux_type, "status": status, "failures": failures, "not_checked": not_checked}


# ---------------------------------------------------------------- DesignProgram

_TYPE_RATIO = {1: 1.5, 2: 1.25, 3: 1.125}


def _px(value: float) -> dict:
    return {"$value": {"value": value, "unit": "px"}}


def _solve_lightness(chroma: float, hue: float, backgrounds: list, ratio: float, darker: bool) -> str:
    """Hex of the color nearest the middle lightness that meets `ratio` against every background."""
    steps = range(60, -1, -1) if darker else range(40, 101)
    for step in steps:
        rgb = parse_color(to_hex(oklch_to_srgb((step / 100, chroma, hue))))[:3]
        if all(contrast_ratio(rgb, parse_color(bg)) >= ratio for bg in backgrounds):
            return to_hex(rgb)
    return "#000000" if darker else "#ffffff"


def build_program(brief: dict) -> dict:
    """Deterministic scaffold from a small brief. The concept itself is supplied by the caller."""
    concept = str(brief.get("concept") or "").strip()
    ux_type = brief.get("ux_type")
    warnings = []
    if ux_type is None:
        guess = classify(concept)
        ux_type = guess["ux_type"]
        if guess["uncertain"]:
            warnings.append(f"ux_type guessed as {ux_type}; pass it explicitly to be sure")
    _check_type(ux_type)
    scheme = brief.get("scheme", "light")
    if scheme not in ("light", "dark"):
        raise AAError("scheme must be 'light' or 'dark'")
    precision = brief.get("precision", {1: 0.6, 2: 0.85, 3: 1.0}[ux_type])
    if not isinstance(precision, (int, float)) or not 0 <= precision <= 1:
        raise AAError("precision must be between 0 (organic) and 1 (optical/CAD)")
    hue = float(brief.get("hue", 250)) % 360
    if not concept:
        warnings.append("no concept given: this is a neutral scaffold, not an art direction")

    light = scheme == "light"
    ground = to_hex(oklch_to_srgb((0.98 if light else 0.17, 0.006, hue)))
    surface = to_hex(oklch_to_srgb((0.95 if light else 0.22, 0.01, hue)))
    grounds = [ground, surface]
    colors = {
        "ground": ground,
        "surface": surface,
        "text": _solve_lightness(0.02, hue, grounds, 7.0, light),
        "muted": _solve_lightness(0.02, hue, grounds, 4.5, light),
        "accent": _solve_lightness(0.13, hue, grounds, 4.5, light),
        "border": _solve_lightness(0.02, hue, grounds, 3.0, light),
    }
    pairs = []
    for name, need in (("text", 4.5), ("muted", 4.5), ("accent", 4.5), ("border", 3.0)):
        for back in ("ground", "surface"):
            pairs.append(
                {
                    "fg": name,
                    "bg": back,
                    "required": need,
                    "wcag22_ratio": round(contrast_ratio(parse_color(colors[name]), parse_color(colors[back])), 2),
                    "apca_lc_complementary": round(apca_lc(parse_color(colors[name]), parse_color(colors[back])), 1),
                }
            )

    body, ratio = 16, _TYPE_RATIO[ux_type]
    steps = {"small": -1, "body": 0, "heading": 2, "display": 5 if ux_type == 1 else 3}
    sizes = {name: round(body * ratio**n, 1) for name, n in steps.items()}
    if ux_type in SCALE_CAP:
        sizes["display"] = min(sizes["display"], body * SCALE_CAP[ux_type])
    sizes["small"] = max(sizes["small"], 12)
    tokens = {
        "color": {"$type": "color", **{name: {"$value": value} for name, value in colors.items()}},
        "font_size": {"$type": "dimension", **{name: _px(value) for name, value in sizes.items()}},
        "space": {"$type": "dimension", **{str(n): _px(n * 4) for n in (1, 2, 3, 4, 6, 8, 12)}},
        "radius": {"$type": "dimension", "control": _px(4), "container": _px(8)},
    }
    invariants = list(brief.get("invariants") or ["color tokens", "type scale", f"precision {precision:g}"])
    return {
        "concept": concept,
        "medium": brief.get("medium", "screen"),
        "ux_type": ux_type,
        "scheme": scheme,
        "precision": precision,
        "rough_allowed": precision < ROUGH_BELOW and ux_type != 3,
        "composition": {1: "one dominant element", 2: "one dominant answer, operable detail below",
                        3: "aligned, scannable, comparison kept adjacent"}[ux_type],
        "materiality": brief.get("materiality") or "take it from the subject; none assumed",
        "invariants": invariants,
        "pieces": [{"name": str(n), "invariants": list(invariants)} for n in brief.get("pieces") or []],
        "tokens": tokens,
        "contrast_pairs": pairs,
        "warnings": warnings,
    }


def validate_program(program: dict) -> list[str]:
    ux_type = _check_type(program.get("ux_type"))
    tokens, problems = _resolve(program.get("tokens", {}))
    if problems:
        return problems
    body = tokens.get("font_size.body")
    if ux_type in SCALE_CAP and body:
        limit = body["value"]["value"] * SCALE_CAP[ux_type]
        for name, token in tokens.items():
            if name.startswith("font_size.") and token["value"]["value"] > limit:
                problems.append(f"poster scale: {name} exceeds {limit:g}px for type {ux_type}")
    if program.get("rough_allowed") and (program.get("precision", 1) >= ROUGH_BELOW or ux_type == 3):
        problems.append("rough perturbation is not allowed at this precision or type")
    for pair in program.get("contrast_pairs", []):
        fg, bg = tokens.get(f"color.{pair['fg']}"), tokens.get(f"color.{pair['bg']}")
        if not fg or not bg:
            problems.append(f"contrast pair names a missing color: {pair['fg']}/{pair['bg']}")
        elif contrast_ratio(parse_color(fg["value"]), parse_color(bg["value"])) < pair["required"]:
            problems.append(f"contrast: {pair['fg']} on {pair['bg']} is under {pair['required']}:1")
    for piece in program.get("pieces", []):
        lost = [i for i in program.get("invariants", []) if i not in piece.get("invariants", [])]
        if lost:
            problems.append(f"piece {piece.get('name')!r} drops invariants: {', '.join(lost)}")
    return problems


# ---------------------------------------------------------------- CLI


def _load_json(path: str) -> dict:
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise AAError(f"cannot read {path}: {exc.strerror}", EXIT_IO) from None
    except (ValueError, RecursionError) as exc:
        raise AAError(f"{path} is not valid JSON: {exc}", EXIT_USAGE) from None
    if not isinstance(data, dict):
        raise AAError(f"{path} must contain a JSON object", EXIT_USAGE)
    return data


def _cmd_program(args) -> dict:
    brief = _load_json(args.brief_json) if args.brief_json else {}
    for key, value in (("concept", args.brief), ("ux_type", args.type), ("scheme", args.scheme), ("hue", args.hue)):
        if value is not None:
            brief[key] = value
    program = build_program(brief)
    program["problems"] = validate_program(program)
    return program


def _cmd_contract(args) -> dict:
    if args.type:
        return ux_contract(args.type)
    if not args.brief:
        raise AAError("give --type or --brief", EXIT_USAGE)
    found = classify(args.brief)
    return {**ux_contract(found["ux_type"]), "classification": found}


def _cmd_contrast(args) -> dict:
    return contrast_report(args.fg, args.bg, args.size, args.bold, "non_text" if args.non_text else "text")


def _cmd_color(args) -> dict:
    rgb = parse_color(args.color)
    lch = srgb_to_oklch(rgb)
    return {"hex": to_hex(rgb), "alpha": rgb[3], "oklch": [round(lch[0], 4), round(lch[1], 4), round(lch[2], 2)]}


def _cmd_validate(args) -> dict:
    spec = _load_json(args.spec)
    try:
        return validate_interface(spec)
    except (AttributeError, KeyError, TypeError) as exc:
        raise AAError(f"malformed interface spec: {exc}", EXIT_USAGE) from None


def _cmd_tokens(args) -> dict:
    problems = validate_tokens(_load_json(args.file))
    return {"valid": not problems, "problems": problems}


def register(subparsers, common) -> None:
    design = subparsers.add_parser("design", help="art direction, tokens, contrast, UX contract")
    leaves = design.add_subparsers(dest="design_command", required=True)

    def leaf(name, handler, help_text):
        parser = leaves.add_parser(name, parents=[common], help=help_text)
        parser.set_defaults(handler=handler)
        return parser

    p = leaf("program", _cmd_program, "build a DesignProgram")
    p.add_argument("--brief", help="concept in a few words")
    p.add_argument("--brief-json", help="JSON brief file")
    p.add_argument("--type", type=int, choices=(1, 2, 3))
    p.add_argument("--scheme", choices=("light", "dark"))
    p.add_argument("--hue", type=float)
    p = leaf("contract", _cmd_contract, "functional UX contract")
    p.add_argument("--type", type=int, choices=(1, 2, 3))
    p.add_argument("--brief")
    p = leaf("contrast", _cmd_contrast, "WCAG 2.2 ratio plus complementary APCA")
    p.add_argument("fg")
    p.add_argument("bg")
    p.add_argument("--size", type=float, default=16.0, help="text size in CSS px")
    p.add_argument("--bold", action="store_true")
    p.add_argument("--non-text", action="store_true")
    leaf("color", _cmd_color, "convert a color to OKLCH").add_argument("color")
    leaf("validate", _cmd_validate, "check an interface spec against the contract").add_argument("spec")
    leaf("tokens", _cmd_tokens, "validate DTCG-style tokens").add_argument("file")
