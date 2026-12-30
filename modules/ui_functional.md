# Functional UX contract

Load this for any interface. Creative choices never remove function.

## Classify first

| Type | What it is | Scale |
|---|---|---|
| 1 expressive/editorial | posters, covers, campaigns, editorial pages | poster scale allowed |
| 2 hybrid | apps, products, stores, landing pages with tasks | largest text at most 3x body |
| 3 operational/high density | dashboards, admin, tables, monitoring | largest text at most 2x body, no poster scale |

The 3x and 2x caps are project defaults, not standards. When signals are mixed, use the more operational type. When unsure, ask or use type 2.

`aa design contract --type 3` or `--brief "..."`.

## Three zones

- **Innovation:** what may change freely for this type, such as information hierarchy and data representation.
- **Adaptive:** what may change with a reason and without relearning, such as navigation, layout, grouping.
- **Invariable:** hard constraints. No creative score outweighs them.

Invariable: contrast (1.4.3, 1.4.11), keyboard (2.1.1), visible focus (2.4.7), focus not obscured (2.4.11), labels and accessible names (3.3.2, 4.1.2), targets at least 24x24 CSS px or spaced (2.5.8), no color-only meaning (1.4.1), reflow at 320 px (1.4.10, data tables excepted), 200% text (1.4.4), reduced motion, all states (default, hover, focus, active, disabled, loading, error, empty), and no user task removed for the look.

The reference is WCAG 2.2. This list is a subset of it, not a conformance claim.

## Method

1. Name the one question the user opens the screen to answer. Shape the page around that answer.
2. Keep tables, cards and panels when comparison or operation needs them. Do not delete them to look different.
3. Buttons look pressable. Small text stays readable. Texture goes behind data, never through it.

## Four questions against decorative oddity

For each unusual element, answer yes to all four or remove it:

1. Does it help the user's main task?
2. Is every function still as easy to find and operate?
3. Are contrast, keyboard use and non-color cues intact?
4. Would the conventional option lose real information?

## Validate

Write what is true about the interface, then `aa design validate spec.json`:

```json
{"ux_type": 3,
 "text_pairs": [{"fg": "#1a1a1a", "bg": "#ffffff", "size_px": 14},
                {"fg": "#767676", "bg": "#ffffff", "usage": "non_text"}],
 "labels_and_names": true, "focus_not_obscured": true,
 "targets": [{"name": "save", "width": 32, "height": 32}],
 "states": ["default","hover","focus","active","disabled","loading","error","empty"],
 "keyboard_operable": true, "visible_focus": true, "color_only_meaning": false,
 "reflow_320": true, "text_resize_200": true, "reduced_motion": true,
 "body_px": 14, "max_font_px": 24, "removed_functions": []}
```

Use real JSON booleans; `"false"`, `0` or `null` count as `not_checked`. A `usage: non_text` pair is needed to cover 1.4.11.

Status is `pass`, `fail` or `incomplete`. Undeclared items are `not_checked`, never passed.

The command audits what you declare. It does not open the interface. Real conformance needs keyboard and screen-reader testing on the running product.
