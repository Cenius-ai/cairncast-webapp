# CairnCast — design source of truth

CairnCast is a terminal product (archetype: **cli**), so the surface is the
terminal itself: system monospace, aligned columns, box-free separators made of
`-`, and one accent. This file is the committed token set; every rendered
surface (stdout table, detail read-out, help text, docs) consumes it.

## Style

* **Family:** calm-precise. Quiet, exact, low-chrome; the alignment carries the
  meaning.
* **Density:** compact — one blank line between a message and its body, no
  vertical padding inside the table.
* **Signature:** aligned columns; a single accent for the primary status
  signal; never a colour-only signal.

## Palette (terminal dark, neutral ramp built for it)

| Token | Value | Use |
| --- | --- | --- |
| `--cc-accent` | `oklch(0.58 0.12 150)` | primary status signal (the rated/mean footer, the `saved`/`deleted` confirmation) |
| `--cc-accent-hex` | `#3d8e53` | the same accent in any non-CSS context (chart colours, native chrome, docs swatches) |
| `--cc-fg` | `oklch(0.93 0.006 150)` | primary text |
| `--cc-fg-muted` | `oklch(0.72 0.008 150)` | column rules, hints, secondary labels |
| `--cc-bg` | `oklch(0.16 0.008 150)` | terminal-dark background |
| `--cc-surface` | `oklch(0.21 0.008 150)` | raised surface (dialogs, sheets in any future surface) |
| `--cc-danger` | `oklch(0.62 0.15 25)` | destructive confirmation (`delete`) |
| `--cc-ok` | `oklch(0.66 0.11 150)` | success confirmation |
| `--cc-rule` | `oklch(0.42 0.006 150)` | the `----` separator under the table header |

Neutral ramp for the dark surface (7 steps, 150° hue at trace chroma):
`oklch(0.16 0.008 150)` → `oklch(0.21 0.008 150)` → `oklch(0.28 0.008 150)` →
`oklch(0.36 0.007 150)` → `oklch(0.46 0.007 150)` → `oklch(0.62 0.006 150)` →
`oklch(0.93 0.006 150)`.

Contrast: body text `oklch(0.93 …)` on `oklch(0.16 …)` is ≈14:1; the muted
`oklch(0.72 …)` on the same background is ≈8:1 — both well past 4.5:1.

## Type

| Token | Value |
| --- | --- |
| `--cc-font` | `ui-monospace, "SF Mono", "Cascadia Mono", Menlo, Consolas, "Liberation Mono", monospace` |
| `--cc-size-body` | 14 px / 1.45 |
| `--cc-size-label` | 12 px (the `direction` / `created` label column) |
| `--cc-size-title` | 15 px, weight 600 |

Mono / mono: labels and values are the same family, distinguished by the fixed
10-character label column, never by a second face.

## Spacing (one scale)

| Token | Value |
| --- | --- |
| `--cc-space-1` | 2 ch (column gutter) |
| `--cc-space-2` | 4 ch |
| `--cc-space-3` | one blank line (block separator) |

Nothing in between is allowed; the table uses a 2-ch gutter, detail rows a
1-ch gutter aligned to a 10-ch label column, and blocks are separated by one
blank line.

## Shape language

Monospace, no chrome, box-free: separators are hyphen rules of exactly the
column width (`----`, `------------------------`), never box drawing or borders.
The same rule line is the only separator on every surface.

## Colour policy (deliberate)

`cairncast` emits **no ANSI escape codes at all**, on a TTY or otherwise. The
accent exists to mark the primary status signal in any ANSI-aware surface and
in the project's documentation; the shipped plain-text renderer encodes the
same hierarchy with position and alignment instead (footer line after a blank
line, em dash for unrated), so meaning never depends on colour and piped output
is byte-identical to what the terminal shows.
