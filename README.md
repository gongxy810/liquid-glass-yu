**English** | [简体中文](README.zh-CN.md)

# Liquid Glass Yu

A flat, see-through **glass theme for PyQt6 desktop apps**, made for Windows 11. It is one importable module (`theme_liquid_glass.py`) with no app logic, plus a design specification ([design_system/liquid_glass_yu.md](design_system/liquid_glass_yu.md)).

It was extracted from a floating desktop monitor and is meant for small always-on-top tools: monitors, pop-up notifications, side panels and settings dialogs.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB) ![PyQt6](https://img.shields.io/badge/PyQt6-6.5%2B-41CD52) ![Windows 11](https://img.shields.io/badge/Windows-11-0078D4)

## Display

> Rendered with `examples/demo.py` from made-up sample data: a fictional server (*Northwind Options*), channels, members (Alex, Maya, Sam, Jordan) and example contracts. No real account or trade is shown. The gradient behind the glass stands in for a desktop wallpaper.

**Dark · blurple accent**

<img src="assets/liquid_glass_yu_dark.webp" alt="Liquid Glass Yu, dark mode, blurple accent" width="860">

**Light · aurora accent** (the highlight border, glow and ENTRY / ALERT badges follow the accent)

<img src="assets/liquid_glass_yu_light.webp" alt="Liquid Glass Yu, light mode, aurora accent" width="860">

**Dark · emerald accent**

<img src="assets/liquid_glass_yu_dark_emerald.webp" alt="Liquid Glass Yu, dark mode, emerald accent" width="860">

- **Panel (left):** window glass, search and capsule button, and cards in each state. The **ENTRY** card has the accent highlight; **TRIM** is amber and **STOP OUT** rose glass; an ordinary card is a plain veil; **CLOSED** is grey and dimmed.
- **Pop-up stack (right):** a highlighted **ALERT** pop-up on top, then a closed (grey) one and an info one, spaced 8 px apart without overlapping. Below them are all six status badges.

## Design ideas

- **One glass, two modes.** Light and dark share the same structure; only the colour scale changes.
- **The compositor gives depth; paint stays flat.** Native acrylic blur does the blurring. Painted layers are translucent fills with a 1 px hairline: no gradients, sheen or drop shadows.
- **Highlights follow your theme colour.** Entry and strong-alert highlights (border, inner glow, light bar, tinted glass, badge) come from the current accent. Meaning colours stay fixed: TRIM amber, STOP OUT rose, CLOSED grey.
- **Status never relies on colour alone:** every state also has a text badge.

## Palette and states (summary)

| | Dark | Light |
| --- | --- | --- |
| Text / muted / subtle | `#F1F5F9` / `#CBD5E1` / `#94A3B8` | `#0B1220` / `#334155` / `#475569` |
| Window glass over blur / without blur | `#10141E` @ 0.16 / 0.94 | `#F8FAFC` @ 0.45 / 0.94 |
| Card veil / border | white @ 0.047 / 0.078 | white @ 0.55, ink @ 0.08 |
| Tinted card fill / border | tint @ 0.14 / 0.42 | tint @ 0.10 / 0.40 |

| State | Colour | Highlight |
| --- | --- | --- |
| `entry`, `strong` | current accent (`blurple`, `aurora`, `emerald`, `twilight`, `rose`, `amber` or any hex) | yes (2 px border + inner glow) |
| `trim` | `#F59E0B` | no |
| `stop` | `#F43F5E` | no |
| `info` | `#06B6D4` | no |
| `closed` | `#64748B`, dimmed | no |

Radii: window 12 (8 with native blur), card 12, row 9, control 10, badge 6. Spacing: window 12, card 10, gap 8, rows 6. The full specification, including the Web / CSS mapping, is in [design_system/liquid_glass_yu.md](design_system/liquid_glass_yu.md).

## Install

Copy `theme_liquid_glass.py` into your project (it only needs PyQt6):

```bash
pip install PyQt6
```

## Usage

```python
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget
import theme_liquid_glass as lg

app = QApplication([])
app.setFont(lg.ui_font())

window = QWidget()
lg.prepare_glass_window(window)              # frameless, translucent, no drop shadow
root = QVBoxLayout(window)

panel = lg.GlassFrame(theme="dark", fills_window=True)
layout = QVBoxLayout(panel)
layout.addWidget(lg.GlassFrame(theme="dark", status="entry", accent="aurora"))  # accent highlight
layout.addWidget(lg.GlassFrame(theme="dark", status="trim"))                    # amber glass
layout.addWidget(lg.StatusBadge("closed"))
root.addWidget(panel)

window.resize(420, 300)
window.show()
lg.apply_native_blur(window, "dark")         # after show(): needs a native window handle
app.exec()
```

Other helpers:

- `paint_glass(painter, rect, radius, theme, tint=None, blurred=False, surface="window"|"card")`
- `paint_highlight(painter, rect, radius, lg.highlight_color(accent))`
- `paint_light_bar`, `paint_status_badge`, `dimmed(color, theme)`
- `status_style(kind, accent)` returns colour and text colours, with the accent resolved.
- `button_qss(theme, accent)`, `input_qss(theme, accent)`
- `css_variables(theme, accent)` returns the same tokens as `--lg-*` CSS variables for a Web front end.

Try the demo:

```bash
python examples/demo.py --theme dark --accent emerald
python examples/demo.py --theme light --accent aurora --save preview.png
```

## Windows native blur: notes

- `apply_native_blur` uses the compositor accent policy (acrylic blur-behind) and Windows 11 rounded corners. It is the effect that works on frameless translucent (layered) Qt windows. **Mica** (`apply_mica`) applies only to normal framed windows.
- **No outer shadows.** A system drop shadow, or a transparent margin painted around the window, makes the rectangular blur show outside the rounded glass. `prepare_glass_window` sets `NoDropShadowWindowHint`; paint glows *inside* the shape (`paint_highlight` does).
- When the blur is active, the outer radius becomes the system's 8 px (`outer_radius`), so painted glass and the blur line up.
- While a window is dragged, call `set_moving(window, True)` (plain blur, smoother), then `False`.
- On other systems, in remote sessions, under `QT_QPA_PLATFORM=offscreen` or with effects off, every blur call returns `False` and the glass falls back to a 0.94 solid base. Nothing breaks.
- `SetWindowCompositionAttribute` is an undocumented Windows API that has been stable for years but could change in a future Windows build.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests run offscreen and cover:

- tokens, and accent-following highlights versus fixed state colours;
- painting, widgets, and the safe no-op of the blur calls;
- the demo scene, and that every image the READMEs reference exists.

## Risk & privacy

- This is a UI theme only. It does not collect, send or store any data and makes no network requests.
- The native blur calls only change how your own window is drawn. They use Windows APIs (`dwmapi`, `user32`), one of which is undocumented. Test on your target Windows versions.
- All screenshots and demo text are fictional. Do not commit screenshots of real accounts, tokens, server / channel / user IDs or trades when you use this theme in your own project.
- Provided as-is, without warranty (see [LICENSE](LICENSE)).

## License

[MIT](LICENSE) © 2026 gongxy810. You may use, copy, modify and redistribute this theme, including in commercial and closed-source projects, as long as the copyright and licence notice are kept.
