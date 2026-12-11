# Liquid Glass Yu: design specification

Version 1.0.0. Every value here is defined in `theme_liquid_glass.py`; if the two ever disagree, the code is the reference.

## 1. Principles

1. **One glass, two modes.** Light and dark use the same structure (window glass, card veils, hairlines, tinted status glass). Only the colour scale changes.
2. **The compositor gives depth; paint stays flat.** On Windows 11, native acrylic blur provides the blur and the depth. The painted layers are flat, translucent fills with a 1 px hairline. Glass has no gradients, sheen, rims or drop shadows.
3. **Status is colour on glass, not decoration.** A status tints the card's glass, adds a 3 px light bar on the left and, where it matters, a highlighted border. Closed or expired content is grey and dimmed rather than removed.
4. **Calm by default, loud only when it counts.** Only `entry` and `strong` get the glowing border. Everything else stays at card level.

## 2. Colour

### 2.1 Text and controls (`PALETTE`)

| Token | Dark | Light | Use |
| --- | --- | --- | --- |
| `text` | `#F1F5F9` | `#0B1220` | primary text |
| `muted` | `#CBD5E1` | `#334155` | secondary text, message body in pop-ups |
| `subtle` | `#94A3B8` | `#475569` | meta (channel, time), placeholders, the grey that closed content is dimmed toward |
| `control` | `rgba(255,255,255,.05)` | `rgba(255,255,255,.60)` | button and capsule fill |
| `control_hover` | `rgba(255,255,255,.11)` | `rgba(255,255,255,.88)` | hover fill |
| `control_border` | `rgba(255,255,255,.09)` | `rgba(15,23,42,.10)` | 1 px control border |
| `input` | `rgba(255,255,255,.05)` | `rgba(255,255,255,.75)` | text fields |
| `popup` / `dialog` | `#161B27` / `#10141E` | `#FFFFFF` / `#F8FAFC` | solid surfaces (menus, dialogs with no blur) |

### 2.2 Glass layers (`GLASS_LAYERS`)

| Layer | Dark (RGBA) | Light (RGBA) | Notes |
| --- | --- | --- | --- |
| window base | `16,20,30` | `248,250,252` | alpha **0.16 / 0.45** over the native blur, **0.94** without it |
| hairline | `255,255,255,26` | `15,23,42,26` | outermost 1 px edge |
| card | `255,255,255,12` | `255,255,255,140` | sub-card veil |
| card hover | `255,255,255,20` | `255,255,255,200` | |
| card border | `255,255,255,20` | `15,23,42,20` | |
| tinted card | tint × **0.14** fill, × **0.42** border | tint × **0.10** fill, × **0.40** border | +0.04 fill on hover |

Compositor tint under the blur (`BLUR_TINTS`, ARGB): dark `8C 10 14 1E`, light `70 F5 F8 FF`.

### 2.3 Accents (`ACCENTS`)

`blurple #5865F2 / #7C5CFF` (default) · `aurora #06B6D4 / #3B82F6` · `emerald #10B981 / #14B8A6` · `twilight #8B5CF6 / #C026D3` · `rose #F43F5E / #EC4899` · `amber #F59E0B / #F97316`. The primary colour drives focus rings, primary buttons and header highlights.

### 2.4 Status styles (`STATUS_STYLES`)

| Kind | Colour | Text (light / dark) | Highlight border | Typical use |
| --- | --- | --- | --- | --- |
| `entry` | **current accent** | derived (`accent_text`) | yes | pinned opening signal |
| `strong` | **current accent** | derived (`accent_text`) | yes | keyword hit, pinned pop-up |
| `trim` | `#F59E0B` | `#92400E` / `#FCD34D` | no | partial take-profit |
| `stop` | `#F43F5E` | `#9F1239` / `#FDA4AF` | no | stop out / exit |
| `info` | `#06B6D4` | `#155E75` / `#A5F3FC` | no | ordinary notice |
| `closed` | `#64748B` | `#334155` / `#CBD5E1` | no | closed or expired; content dimmed with `dim = 0.55` |

**Accent-following highlights.** `entry` and `strong` have `color = ACCENT_FOLLOW`. `status_style(kind, accent)` resolves them to the accent's primary colour (`highlight_color`) and derives the text colours: mixed 62 % toward white on dark glass, 45 % toward black on light glass. The highlight border, inner glow, light bar, tinted glass and badge therefore all follow the user's theme colour; nothing is hard-coded red. `trim`, `stop`, `info` and `closed` keep fixed meaning colours. An app-level warning, such as "connection lost", should also keep its own amber, so warnings never blend into the accent.

## 3. Shape and spacing

| Token | Value | Token | Value |
| --- | --- | --- | --- |
| `RADIUS.window` | 12 px (8 px with native blur) | `SPACING.window_padding` | 12 |
| `RADIUS.card` | 12 px | `SPACING.card_padding` | 10 |
| `RADIUS.row` | 9 px | `SPACING.card_gap` | 8 (also between stacked pop-ups) |
| `RADIUS.control` | 10 px | `SPACING.row_gap` | 6 |
| `RADIUS.badge` | 6 px | `SPACING.inline_gap` | 6 |
| `NATIVE_RADIUS` | 8 px | `SPACING.bar_width` / `bar_inset` | 3 / 5 |

Type: Segoe UI Variable, falling back to Segoe UI, Microsoft YaHei UI, PingFang SC and Noto Sans; base size 9.5 pt. Times and numbers use Cascadia Mono, falling back to Consolas.

## 4. Material and layering

From back to front:

1. **Desktop:** the wallpaper and other windows.
2. **Native blur** (`apply_native_blur`): acrylic with the `BLUR_TINTS` colour and Windows 11 rounded corners.
3. **Window glass** (`paint_glass(surface="window")`): a thin base colour and hairline, using `NATIVE_RADIUS` while blurred.
4. **Cards** (`paint_glass(surface="card")`): a veil and border, or tinted glass for a status.
5. **Accents:** the light bar (`paint_light_bar`) and, for `entry` / `strong`, the highlight (`paint_highlight`: three inset strokes at 2 / 3 / 6 px with alpha 255 / 90 / 40).
6. **Content:** text, badges (`paint_status_badge`) and controls.

Rules:

- **No outer shadows on glass windows.** A system drop shadow, or a transparent margin painted around the window, makes the rectangular blur show outside the rounded glass. Use `prepare_glass_window()`, which sets `NoDropShadowWindowHint`, and paint any glow *inside* the shape.
- **Without blur** (other OS, remote desktop, effects off), the window base goes to 0.94 alpha so text stays readable. Nothing else changes.
- **While dragging**, `set_moving(widget, True)` switches to plain blur, because acrylic can lag. Switch back with `False`.
- **Mica** (`apply_mica`) applies only to normal framed windows. Frameless translucent (layered) windows ignore it; use acrylic for those.

## 5. Desktop ↔ Web / CSS mapping

`css_variables(theme, accent)` returns the tokens as CSS custom properties:

```css
:root[data-theme="dark"] {
  --lg-text: #F1F5F9;  --lg-muted: #CBD5E1;  --lg-subtle: #94A3B8;
  --lg-window: rgba(16, 20, 30, 0.161);   --lg-window-solid: rgba(16, 20, 30, 0.941);
  --lg-hairline: rgba(255, 255, 255, 0.102); --lg-card: rgba(255, 255, 255, 0.047);
  --lg-card-border: rgba(255, 255, 255, 0.078);
  --lg-accent: #5865F2;  --lg-radius-card: 12px;  --lg-card-gap: 8px;
  --lg-status-trim: #F59E0B;  /* … */
  --lg-backdrop-blur: blur(30px) saturate(140%);
}
.lg-window { background: var(--lg-window); backdrop-filter: var(--lg-backdrop-blur);
             border: 1px solid var(--lg-hairline); border-radius: var(--lg-radius-window); }
.lg-card   { background: var(--lg-card); border: 1px solid var(--lg-card-border);
             border-radius: var(--lg-radius-card); }
.lg-card[data-status="trim"] {
  background: color-mix(in srgb, var(--lg-status-trim) 14%, transparent);
  border-color: color-mix(in srgb, var(--lg-status-trim) 42%, transparent);
  box-shadow: inset 3px 0 0 var(--lg-status-trim);
}
.lg-card[data-status="entry"] { box-shadow: inset 0 0 0 2px var(--lg-accent), inset 0 0 8px var(--lg-accent); }
.lg-card[data-status="closed"] { opacity: .72; filter: saturate(.4); }
```

| Desktop (Qt) | Web |
| --- | --- |
| native acrylic (`apply_native_blur`) | `backdrop-filter: blur() saturate()` |
| `paint_glass(surface="window")` | `.lg-window` |
| `paint_glass(surface="card", tint=…)` | `.lg-card[data-status]` with `color-mix` |
| `paint_highlight` | inset `box-shadow` (never an outer one) |
| `dimmed()` / `closed.dim` | `opacity` + `saturate()` |

## 6. Accessibility

- Body text on glass meets WCAG AA (4.5:1) in both modes against the solid fallback base. Over very bright wallpapers in light mode, keep the light tint (`BLUR_TINTS.light` ≈ 0.44 alpha).
- Status is never shown by colour alone: every status has a text badge (`TRIM`, `STOP OUT`, `CLOSED` …).
- Pop-ups never take focus (`WindowDoesNotAcceptFocus`, `WA_ShowWithoutActivating`).
