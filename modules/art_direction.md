# Art direction

Load this for anything made to be looked at. Load `ui_functional.md` too when someone has to operate it.

## Method

1. Take the look from the subject: its material, place, time, mood. Name the plain-prompt default for this piece, then move away from it for a reason the brief supports. The opposite of the default is not a reason.
2. Let one strong decision lead. Keep the rest in its service.
3. Choose composition, type, color, materiality and output medium. State what stays the same across pieces.
4. Choose a precision level and keep it consistent.
5. When a convention serves the job best, use it and say why.

## DesignProgram

`aa design program --brief "..." [--type 1|2|3] [--scheme light|dark] [--hue 0-360] --json`
`--brief-json FILE` also accepts `precision`, `medium`, `materiality`, `invariants`, `pieces`.

The command builds a scaffold: palette, type scale, spacing, radius, invariants and contrast pairs. It does not invent a concept. You supply that.

- Tokens follow the DTCG shape (`$type`, `$value`, `{group.name}` aliases). Supported types: `color`, `dimension`, `number`, `fontFamily`. Check a file with `aa design tokens FILE`. This is a subset, not a full DTCG implementation.
- Build ramps in OKLCH when even perceptual steps matter. `aa design color "#3366cc"` converts. Out-of-gamut colors lose chroma, not lightness or hue.
- Multi-piece work: every piece carries the same invariants.
- A 70/20/10 color split, one accent and a fixed radius scale are useful constraints, not rules for every piece.

## Precision

`0.0` is organic, `1.0` is optical or CAD. Hand perturbation is allowed only below `0.4`, only for methods made by hand (print, paint, cut paper, stamp, chalk), and never on operational interfaces. Clean methods stay clean.

## Finish

A new subject with a default finish still looks generic: smooth gradients, soft glow, identical tiles, even spacing, one default font. Make the finish belong to the method. Remove decoration that has no job.

The parts the work needs (text to read, thing to press, shape to recognize) stay whole, uncovered and legible.

## Contrast

`aa design contrast FG BG [--size PX] [--bold] [--non-text]`

WCAG 2.2 decides pass or fail. APCA is shown as complementary analysis only. It is not WCAG 2.2 conformance and never overrides a failure.

## Check before showing

`aa check file.svg [--min-text 0.6] [--strict]`

- Static mode (stdlib) estimates text geometry. It reports contrast only where the background is computable; otherwise the text is listed as `unverified`.
- Raster mode runs only when Pillow and a renderer (`resvg_py`, `rsvg-convert` or `cairosvg`) exist. It renders and measures pixels. Add `--out DIR` to keep the full and icon renders.
- If the result says `degraded` or `rendered: false`, say that no render happened. Do not describe the image as visually verified.
- A pass is not an art judgment. Open the renders and look at them. Text drawn as paths is not checked.
