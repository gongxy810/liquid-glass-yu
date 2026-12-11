"""Liquid Glass Yu: a flat, see-through glass theme for PyQt6 desktop apps (Windows 11 first).

One module, no app logic. Import what you need:

    from theme_liquid_glass import (pal, glass_layers, paint_glass, paint_highlight,
                                    GlassFrame, StatusBadge, prepare_glass_window, apply_native_blur)

Design rules (see design_system/liquid_glass_yu.md):
* One glass language for both modes; light and dark only swap the colour scale.
* The compositor (native acrylic) carries blur and depth; painted layers stay flat and
  translucent, with a 1px hairline. No gradients, sheen or drop shadows on glass.
* Status is shown with tinted glass + a light bar: entry / strong = highlighted border
  with an inner glow, TRIM = amber, STOP OUT = rose, closed / expired = grey and dimmed.
"""
from __future__ import annotations

import ctypes
import sys

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QFrame, QWidget

__all__ = [
    "VERSION", "PALETTE", "GLASS_LAYERS", "ACCENTS", "STATUS_STYLES", "RADIUS", "SPACING",
    "UI_FONT_FAMILIES", "MONO_FONT_FAMILIES", "pal", "glass_layers", "accent_colors", "status_style",
    "rgba", "with_alpha", "mix", "accent_text", "highlight_color", "ACCENT_FOLLOW", "ui_font", "paint_glass", "paint_highlight", "paint_light_bar",
    "paint_status_badge", "dimmed", "GlassFrame", "StatusBadge", "css_variables",
    "button_qss", "input_qss", "prepare_glass_window", "apply_native_blur", "apply_mica",
    "set_moving", "is_blurred", "outer_radius", "blur_supported",
]

VERSION = "1.0.0"

# ------------------------------------------------------------------ type & geometry
UI_FONT_FAMILIES = ["Segoe UI Variable Text", "Segoe UI Variable Display", "Segoe UI",
                    "Microsoft YaHei UI", "PingFang SC", "Noto Sans", "sans-serif"]
MONO_FONT_FAMILIES = ["Cascadia Mono", "Consolas", "Menlo", "monospace"]

RADIUS = {
    "window": 12.0,     # outer glass (falls back to NATIVE_RADIUS when the native blur is on)
    "card": 12.0,       # cards, containers
    "row": 9.0,         # rows inside a card
    "control": 10.0,    # inputs, capsule buttons
    "badge": 6.0,       # status badges / chips
}
NATIVE_RADIUS = 8.0     # Windows 11 system corner radius (logical px)

SPACING = {
    "window_padding": 12,   # glass edge -> content
    "card_padding": 10,     # card edge -> content
    "card_gap": 8,          # between cards / stacked pop-ups
    "row_gap": 6,           # between rows in a list
    "inline_gap": 6,        # icon <-> text, chip <-> chip
    "bar_width": 3,         # light bar on the left of a tinted card
    "bar_inset": 5,
}

# ------------------------------------------------------------------ colour
ACCENTS = {   # key -> (primary, secondary)
    "blurple": ("#5865F2", "#7C5CFF"),
    "aurora": ("#06B6D4", "#3B82F6"),
    "emerald": ("#10B981", "#14B8A6"),
    "twilight": ("#8B5CF6", "#C026D3"),
    "rose": ("#F43F5E", "#EC4899"),
    "amber": ("#F59E0B", "#F97316"),
}
DEFAULT_ACCENT = "blurple"
LIVE_GREEN = "#22C55E"

PALETTE = {
    "dark": {
        "text": "#F1F5F9", "muted": "#CBD5E1", "subtle": "#94A3B8",
        "control": "rgba(255, 255, 255, 0.05)", "control_hover": "rgba(255, 255, 255, 0.11)",
        "control_border": "rgba(255, 255, 255, 0.09)",
        "popup": "#161B27", "dialog": "#10141E", "input": "rgba(255, 255, 255, 0.05)",
        "shadow": "rgba(0, 0, 0, 0.59)", "glyph": "#F1F5F9",
    },
    "light": {
        "text": "#0B1220", "muted": "#334155", "subtle": "#475569",
        "control": "rgba(255, 255, 255, 0.60)", "control_hover": "rgba(255, 255, 255, 0.88)",
        "control_border": "rgba(15, 23, 42, 0.10)",
        "popup": "#FFFFFF", "dialog": "#F8FAFC", "input": "rgba(255, 255, 255, 0.75)",
        "shadow": "rgba(15, 23, 42, 0.24)", "glyph": "#334155",
    },
}

# Painted glass layers (RGBA). window_alpha: {blurred: alpha}.
GLASS_LAYERS = {
    "dark": {
        "base": (16, 20, 30, 255),                  # #10141E
        "window_alpha": {True: 0.16, False: 0.94},  # over the native blur / without blur
        "hairline": (255, 255, 255, 26),            # 0.10, outermost edge
        "card": (255, 255, 255, 12),                # 0.045
        "card_hover": (255, 255, 255, 20),          # 0.08
        "card_border": (255, 255, 255, 20),
        "row": (255, 255, 255, 12),
        "button": (255, 255, 255, 13), "button_hover": (255, 255, 255, 28),
        "button_border": (255, 255, 255, 23),
        "tint_fill": 0.14, "tint_border": 0.42,
    },
    "light": {
        "base": (248, 250, 252, 255),               # #F8FAFC
        "window_alpha": {True: 0.45, False: 0.94},
        "hairline": (15, 23, 42, 26),
        "card": (255, 255, 255, 140),               # 0.55
        "card_hover": (255, 255, 255, 200),         # 0.78
        "card_border": (15, 23, 42, 20),
        "row": (15, 23, 42, 10),
        "button": (255, 255, 255, 153), "button_hover": (255, 255, 255, 225),
        "button_border": (15, 23, 42, 26),
        "tint_fill": 0.10, "tint_border": 0.40,
    },
}

# Compositor tint under the native blur (A, R, G, B).
BLUR_TINTS = {"dark": (0x8C, 16, 20, 30), "light": (0x70, 245, 248, 255)}

# Status styles: colour (bar / badge / border), text colours per mode, highlight flag.
# color None = follow the current accent (entry / strong highlights are never hard-coded red);
# TRIM / STOP OUT / CLOSED keep fixed semantic colours so states never get confused.
ACCENT_FOLLOW = None
STATUS_STYLES = {
    "entry":  {"label": "ENTRY",    "color": ACCENT_FOLLOW, "highlight": True},
    "strong": {"label": "ALERT",    "color": ACCENT_FOLLOW, "highlight": True},
    "trim":   {"label": "TRIM",     "color": "#F59E0B", "text_light": "#92400E", "text_dark": "#FCD34D", "highlight": False},
    "stop":   {"label": "STOP OUT", "color": "#F43F5E", "text_light": "#9F1239", "text_dark": "#FDA4AF", "highlight": False},
    "info":   {"label": "INFO",     "color": "#06B6D4", "text_light": "#155E75", "text_dark": "#A5F3FC", "highlight": False},
    "closed": {"label": "CLOSED",   "color": "#64748B", "text_light": "#334155", "text_dark": "#CBD5E1", "highlight": False,
               "dim": 0.55},   # closed / expired: grey accent and dimmed content
}


def _mode(theme) -> str:
    return "light" if theme == "light" else "dark"


def pal(theme) -> dict:
    return PALETTE[_mode(theme)]


def glass_layers(theme) -> dict:
    return GLASS_LAYERS[_mode(theme)]


def accent_colors(key=None) -> tuple:
    return ACCENTS.get(key or DEFAULT_ACCENT, ACCENTS[DEFAULT_ACCENT])


def mix(a, b, t: float) -> QColor:
    """Blend colour a toward b by t (0..1)."""
    ca, cb = QColor(a), QColor(b)
    return QColor(round(ca.red() + (cb.red() - ca.red()) * t), round(ca.green() + (cb.green() - ca.green()) * t),
                  round(ca.blue() + (cb.blue() - ca.blue()) * t))


def accent_text(accent, theme) -> str:
    """Readable text colour derived from an accent: lighter on dark glass, deeper on light glass."""
    return (mix(accent, "#FFFFFF", 0.62) if _mode(theme) == "dark" else mix(accent, "#000000", 0.45)).name().upper()


def highlight_color(accent=None) -> str:
    """Colour of highlight borders, inner glow and highlight badges: the accent's primary."""
    if accent and accent in ACCENTS:
        return accent_colors(accent)[0]
    if accent and QColor(accent).isValid():
        return QColor(accent).name().upper()
    return accent_colors(None)[0]


def status_style(kind, accent=None) -> dict:
    """Status style with accent-following colours resolved (entry / strong -> current accent)."""
    style = dict(STATUS_STYLES.get(kind, STATUS_STYLES["info"]))
    if style["color"] is ACCENT_FOLLOW:
        color = highlight_color(accent)
        style.update(color=color, text_light=accent_text(color, "light"), text_dark=accent_text(color, "dark"))
    return style


def rgba(color, alpha: float) -> str:
    """QSS / CSS rgba() string from any colour and an alpha 0..1."""
    c = QColor(color)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {round(float(alpha), 3)})"


def with_alpha(color, alpha: float) -> QColor:
    c = QColor(*color) if isinstance(color, tuple) else QColor(color)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def _qcolor(value) -> QColor:
    return QColor(*value) if isinstance(value, tuple) else QColor(value)


def ui_font(point_size=9.5, weight=QFont.Weight.Normal, mono=False) -> QFont:
    font = QFont()
    font.setFamilies(MONO_FONT_FAMILIES if mono else UI_FONT_FAMILIES)
    font.setPointSizeF(point_size)
    font.setWeight(weight)
    return font


# ------------------------------------------------------------------ painting
def paint_glass(painter: QPainter, rect: QRectF, radius: float, theme: str, tint=None,
                blurred: bool = False, surface: str = "window", hover: bool = False):
    """One flat glass layer.
    surface="window": outer glass (theme base + 1px hairline); `blurred` = a native blur is
    behind, so it stays see-through. surface="card": a faint veil with a 1px border, brighter
    on hover; `tint` turns it into coloured glass with a clear 1px border."""
    g = glass_layers(theme)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    if surface == "window":
        fill, edge = with_alpha(g["base"], g["window_alpha"][bool(blurred)]), _qcolor(g["hairline"])
    elif tint is not None:
        fill = with_alpha(QColor(tint).getRgb(), g["tint_fill"] + (0.04 if hover else 0.0))
        edge = with_alpha(QColor(tint).getRgb(), g["tint_border"])
    else:
        fill, edge = _qcolor(g["card_hover"] if hover else g["card"]), _qcolor(g["card_border"])
    painter.fillPath(path, fill)
    painter.setPen(QPen(edge, 1.0))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(rect, radius, radius)
    painter.restore()


def paint_highlight(painter: QPainter, rect: QRectF, radius: float, color):
    """Highlighted signal border: 2px edge + soft inner glow, painted *inside* the shape so it
    never needs a drop shadow (outer shadows break the native blur)."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for inset, width, alpha in ((5.0, 6.0, 40), (3.0, 3.0, 90), (1.0, 2.0, 255)):
        glow = QColor(color)
        glow.setAlpha(alpha)
        painter.setPen(QPen(glow, width))
        r = max(1.0, radius - inset + 1)
        painter.drawRoundedRect(rect.adjusted(inset, inset, -inset, -inset), r, r)
    painter.restore()


def paint_light_bar(painter: QPainter, rect: QRectF, color):
    """Rounded vertical light bar on the left of a tinted card."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    inset, width = SPACING["bar_inset"], SPACING["bar_width"]
    bar = QRectF(rect.left() + inset, rect.top() + 10, width, max(8.0, rect.height() - 20))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawRoundedRect(bar, width / 2, width / 2)
    painter.restore()


def paint_status_badge(painter: QPainter, rect: QRectF, kind: str, text: str | None = None, font: QFont | None = None,
                       accent=None):
    """Solid rounded chip with white bold text, e.g. TRIM / STOP OUT / CLOSED."""
    style = status_style(kind, accent)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(style["color"]))
    painter.drawRoundedRect(rect, RADIUS["badge"], RADIUS["badge"])
    painter.setPen(QColor("#FFFFFF"))
    painter.setFont(font or ui_font(8, QFont.Weight.Bold))
    painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), text or style["label"])
    painter.restore()


def dimmed(color, theme: str, amount: float = 0.55) -> QColor:
    """Closed / expired content: blend a colour toward the mode's subtle grey."""
    base, grey = QColor(color), QColor(pal(theme)["subtle"])
    a = max(0.0, min(1.0, amount))
    return QColor(round(base.red() * (1 - a) + grey.red() * a), round(base.green() * (1 - a) + grey.green() * a),
                  round(base.blue() * (1 - a) + grey.blue() * a), base.alpha())


# ------------------------------------------------------------------ widgets
class GlassFrame(QFrame):
    """Rounded glass card. status = None | "entry" | "strong" | "trim" | "stop" | "info" | "closed".
    Tinted statuses get coloured glass and a light bar; highlighted ones an inner glow border;
    "closed" is grey and the frame's opacity is lowered (dimmed)."""

    def __init__(self, parent=None, theme="dark", status=None, radius=None, fills_window=False, bar=True, accent=None):
        super().__init__(parent)
        self.setObjectName("LiquidGlassFrame")
        self.setStyleSheet("QFrame#LiquidGlassFrame { background: transparent; border: none; }")
        self.theme, self.status, self.bar, self.accent = theme, status, bar, accent
        self.radius = RADIUS["window" if fills_window else "card"] if radius is None else radius
        self.fills_window = fills_window
        self.hovered = False

    def set_status(self, status):
        self.status = status
        self.update()

    def set_theme(self, theme, accent=None):
        self.theme = theme
        if accent is not None:
            self.accent = accent
        self.update()

    def enterEvent(self, event):
        self.hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = outer_radius(self, self.radius) if self.fills_window else self.radius
        style = status_style(self.status, self.accent) if self.status else None
        if style and style.get("dim"):
            painter.setOpacity(1.0 - style["dim"] * 0.5)
        tint = style["color"] if style else None
        paint_glass(painter, rect, radius, self.theme, tint=tint, blurred=is_blurred(self),
                    surface="window" if self.fills_window else "card", hover=self.hovered)
        if style:
            if self.bar:
                paint_light_bar(painter, rect, style["color"])
            if style.get("highlight"):
                paint_highlight(painter, rect, radius, style["color"])
        painter.end()


class StatusBadge(QWidget):
    """Small solid status chip (TRIM / STOP OUT / CLOSED ...)."""

    def __init__(self, kind="info", text=None, parent=None, accent=None):
        super().__init__(parent)
        self.kind, self.accent, self.text = kind, accent, text or status_style(kind)["label"]
        self.setFont(ui_font(8, QFont.Weight.Bold))
        fm = self.fontMetrics()
        self.setFixedSize(fm.horizontalAdvance(self.text) + 16, fm.height() + 6)

    def paintEvent(self, event):
        painter = QPainter(self)
        paint_status_badge(painter, QRectF(self.rect()), self.kind, self.text, self.font(), self.accent)
        painter.end()


# ------------------------------------------------------------------ QSS / CSS
def button_qss(theme, accent=None) -> str:
    p, (primary, _secondary) = pal(theme), accent_colors(accent)
    return (f"QPushButton {{ color: {p['text']}; background: {p['control']}; border: 1px solid {p['control_border']};"
            f" border-radius: {int(RADIUS['control'])}px; padding: 5px 14px; }}"
            f" QPushButton:hover {{ background: {p['control_hover']}; }}"
            f" QPushButton:default, QPushButton[primary=\"true\"] {{ color: #FFFFFF; background: {primary}; border: none; }}")


def input_qss(theme, accent=None) -> str:
    p, (primary, _secondary) = pal(theme), accent_colors(accent)
    return (f"QLineEdit, QComboBox, QSpinBox {{ color: {p['text']}; background: {p['input']};"
            f" border: 1px solid {p['control_border']}; border-radius: {int(RADIUS['control'])}px; padding: 4px 10px; }}"
            f" QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 1px solid {primary}; }}")


def css_variables(theme, accent=None) -> dict:
    """The same tokens as CSS custom properties, for a Web / Electron / Tauri front end."""
    p, g, (primary, secondary) = pal(theme), glass_layers(theme), accent_colors(accent)
    def css(value):
        if isinstance(value, tuple):
            r, gg, b, a = value
            return f"rgba({r}, {gg}, {b}, {round(a / 255, 3)})"
        return value
    out = {
        "--lg-text": p["text"], "--lg-muted": p["muted"], "--lg-subtle": p["subtle"],
        "--lg-control": p["control"], "--lg-control-hover": p["control_hover"],
        "--lg-control-border": p["control_border"], "--lg-input": p["input"],
        "--lg-window": css(g["base"][:3] + (round(g["window_alpha"][True] * 255),)),
        "--lg-window-solid": css(g["base"][:3] + (round(g["window_alpha"][False] * 255),)),
        "--lg-hairline": css(g["hairline"]), "--lg-card": css(g["card"]),
        "--lg-card-hover": css(g["card_hover"]), "--lg-card-border": css(g["card_border"]),
        "--lg-accent": primary, "--lg-accent-2": secondary,
        "--lg-backdrop-blur": "blur(30px) saturate(140%)",
    }
    for name, value in RADIUS.items():
        out[f"--lg-radius-{name}"] = f"{int(value)}px"
    for name, value in SPACING.items():
        out[f"--lg-{name.replace('_', '-')}"] = f"{value}px"
    for kind in STATUS_STYLES:
        out[f"--lg-status-{kind}"] = status_style(kind, accent)["color"]
    out["--lg-highlight"] = highlight_color(accent)
    return out


# ------------------------------------------------------------------ native Windows blur
WCA_ACCENT_POLICY = 19
ACCENT_DISABLED = 0
ACCENT_ENABLE_BLURBEHIND = 3
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMWCP_ROUND = 2
DWMSBT_MAINWINDOW = 2          # Mica
BLUR_PROPERTY = "liquidGlassBlur"
THEME_PROPERTY = "liquidGlassTheme"


class _AccentPolicy(ctypes.Structure):
    _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]


class _CompositionData(ctypes.Structure):
    _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.c_void_p), ("SizeOfData", ctypes.c_size_t)]


def blur_supported() -> bool:
    """True only on Windows with the real "windows" Qt platform (not offscreen / minimal)."""
    if sys.platform != "win32":
        return False
    try:
        return QGuiApplication.platformName() == "windows"
    except Exception:
        return False


def _set_dwm_int(hwnd, attribute, value) -> bool:
    try:
        from ctypes import wintypes
        dwm = ctypes.WinDLL("dwmapi")
        dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        data = ctypes.c_int(value)
        return dwm.DwmSetWindowAttribute(hwnd, attribute, ctypes.byref(data), ctypes.sizeof(data)) == 0
    except Exception:
        return False


def _abgr(theme) -> int:
    a, r, g, b = BLUR_TINTS[_mode(theme)]
    return (a << 24) | (b << 16) | (g << 8) | r


def _set_accent(hwnd, state, theme) -> bool:
    try:
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        func = user32.SetWindowCompositionAttribute
        func.argtypes = [wintypes.HWND, ctypes.POINTER(_CompositionData)]   # 64-bit-safe HWND
        func.restype = wintypes.BOOL
    except (AttributeError, OSError):
        return False
    policy = _AccentPolicy(state, 0, _abgr(theme), 0)
    data = _CompositionData(WCA_ACCENT_POLICY, ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p),
                            ctypes.sizeof(policy))
    return bool(func(hwnd, ctypes.byref(data)))


def prepare_glass_window(widget, tool=False):
    """Window flags for a glass window: frameless, translucent, and *no* system drop shadow
    (an outer shadow or a painted shadow margin breaks the rounded native blur)."""
    flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
    if tool:
        flags |= Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint
    widget.setWindowFlags(widget.windowFlags() | flags)
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    widget.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
    return widget


def apply_native_blur(widget, theme="dark") -> bool:
    """Live acrylic blur + Windows 11 rounded corners behind a frameless translucent window.
    Call after the window has a native handle (e.g. after show()). Returns False silently when
    unsupported (other OS, offscreen tests, pre-Windows 11 without rounded corners)."""
    if not blur_supported():
        widget.setProperty(BLUR_PROPERTY, False)
        return False
    try:
        hwnd = int(widget.winId())
        ok = _set_accent(hwnd, ACCENT_ENABLE_ACRYLICBLURBEHIND, theme)
        if ok:
            ok = _set_dwm_int(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND)
            if not ok:   # no rounding -> a square blur would show outside the glass; turn it off
                _set_accent(hwnd, ACCENT_DISABLED, theme)
            else:
                _set_dwm_int(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if _mode(theme) == "dark" else 0)
        widget.setProperty(BLUR_PROPERTY, ok)
        widget.setProperty(THEME_PROPERTY, _mode(theme))
        return ok
    except Exception:
        widget.setProperty(BLUR_PROPERTY, False)
        return False


def apply_mica(widget, theme="dark") -> bool:
    """Mica system backdrop for a *normal* (framed, non-layered) window. It has no effect on
    frameless + translucent (layered) windows: use apply_native_blur for those."""
    if not blur_supported():
        return False
    try:
        hwnd = int(widget.winId())
        _set_dwm_int(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if _mode(theme) == "dark" else 0)
        return _set_dwm_int(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, DWMSBT_MAINWINDOW)
    except Exception:
        return False


def set_moving(widget, moving: bool):
    """Plain blur while the window is dragged (acrylic can lag), acrylic again afterwards."""
    if not blur_supported() or not widget.property(BLUR_PROPERTY):
        return
    try:
        state = ACCENT_ENABLE_BLURBEHIND if moving else ACCENT_ENABLE_ACRYLICBLURBEHIND
        _set_accent(int(widget.winId()), state, widget.property(THEME_PROPERTY) or "dark")
    except Exception:
        pass


def is_blurred(widget) -> bool:
    window = widget.window() if widget is not None else None
    return bool(window is not None and window.property(BLUR_PROPERTY))


def outer_radius(widget, default: float) -> float:
    """Radius for a shape that fills its window: the system corner radius when blurred."""
    return NATIVE_RADIUS if is_blurred(widget) else default
