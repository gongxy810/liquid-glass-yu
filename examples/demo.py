"""Liquid Glass Yu demo: a monitor-style panel and a pop-up stack built only from
theme_liquid_glass. All text is fictional sample data.

    python examples/demo.py                 # live window (native blur on Windows 11)
    python examples/demo.py --theme light --accent aurora
    python examples/demo.py --save out.png  # render the dark + light gallery to a PNG
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import theme_liquid_glass as lg

ACCENT = "blurple"   # highlight colour follows this accent (see --accent)

CARDS = [   # (status, author, where, time, text)
    ("entry", "Alex", "#alpha-options", "09:35 ET", "@Alerts ENTRY SPX 6050p @ 3.40, small size"),
    ("trim", "Alex", "#alpha-options", "09:52 ET", "TRIM 1/2 SPX 6050p @ 5.10, runners to 6040"),
    ("stop", "Maya", "#spx-0dte-flow", "10:40 ET", "STOP OUT QQQ 520c @ 0.80, flat for the day"),
    (None, "Sam", "#general-chat", "10:12 ET", "IWM 225c looking strong into the close"),
    ("closed", "Jordan", "#swing-ideas", "Yesterday", "NVDA 140c idea expired, no fill"),
]
TOASTS = [
    ("strong", "#alpha-options", "Alex", "ENTRY SPX 6050p @ 3.40"),
    ("closed", "#spx-0dte-flow", "Maya", "STOP OUT QQQ 520c · closes in 30s"),
    ("info", "#general-chat", "Sam", "IWM 225c volume picking up"),
]


def label(text, theme, size=9.5, weight=QFont.Weight.Normal, color="text", mono=False):
    w = QLabel(text)
    w.setFont(lg.ui_font(size, weight, mono=mono))
    c = lg.pal(theme)[color] if color in lg.pal(theme) else color
    w.setStyleSheet(f"color: {c}; background: transparent;")
    return w


def card(theme, status, author, where, time, text):
    frame = lg.GlassFrame(theme=theme, status=status, accent=ACCENT)
    box = QVBoxLayout(frame)
    pad = lg.SPACING["card_padding"]
    box.setContentsMargins(pad + 8, pad, pad + 4, pad)
    box.setSpacing(4)
    head = QHBoxLayout()
    head.setSpacing(lg.SPACING["inline_gap"])
    style = lg.status_style(status, ACCENT) if status else None
    if status and status != "entry":
        head.addWidget(lg.StatusBadge(status, accent=ACCENT))
    head.addWidget(label(author, theme, 9.5, QFont.Weight.DemiBold))
    head.addWidget(label(where, theme, 8.5, color="subtle"))
    head.addStretch()
    head.addWidget(label(time, theme, 8.5, color="subtle", mono=True))
    box.addLayout(head)
    ink = style["text_" + ("light" if theme == "light" else "dark")] if style and status != "closed" else lg.pal(theme)["text"]
    if status == "closed":
        ink = lg.dimmed(lg.pal(theme)["text"], theme).name()
    body = label(text, theme, 10, QFont.Weight.DemiBold if status not in (None, "closed") else QFont.Weight.Normal, color=ink)
    box.addWidget(body)
    return frame


def panel(theme):
    root = lg.GlassFrame(theme=theme, fills_window=True)
    root.setFixedWidth(430)
    box = QVBoxLayout(root)
    m = lg.SPACING["window_padding"]
    box.setContentsMargins(m + 2, m, m + 2, m + 2)
    box.setSpacing(lg.SPACING["card_gap"])
    top = QHBoxLayout()
    top.addWidget(label("Signal Monitor", theme, 12, QFont.Weight.Bold))
    top.addStretch()
    top.addWidget(lg.StatusBadge("info", "LIVE"))
    box.addLayout(top)
    filters = QHBoxLayout()
    search = QLineEdit()
    search.setPlaceholderText("Filter ticker / keyword")
    search.setStyleSheet(lg.input_qss(theme))
    only = QPushButton("Signals only")
    only.setStyleSheet(lg.button_qss(theme))
    filters.addWidget(search, 1)
    filters.addWidget(only)
    box.addLayout(filters)
    for row in CARDS:
        box.addWidget(card(theme, *row))
    return root


def toast(theme, status, where, author, text):
    frame = lg.GlassFrame(theme=theme, status=status, accent=ACCENT)
    frame.setFixedSize(340, 70)
    box = QVBoxLayout(frame)
    box.setContentsMargins(20, 10, 12, 10)
    head = QHBoxLayout()
    head.addWidget(label(f"Northwind Options · {where}", theme, 9, QFont.Weight.DemiBold))
    head.addStretch()
    head.addWidget(label("×", theme, 11, color="subtle"))
    box.addLayout(head)
    line = QHBoxLayout()
    line.setSpacing(6)
    line.addWidget(label(author, theme, 9, QFont.Weight.Bold, color=lg.status_style(status, ACCENT)["color"]))
    line.addWidget(label(text, theme, 9, color="muted"), 1)
    box.addLayout(line)
    return frame


def scene(theme):
    w = QWidget()
    w.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
    row = QHBoxLayout(w)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(28)
    row.addWidget(panel(theme), 0, Qt.AlignmentFlag.AlignTop)
    stack = QVBoxLayout()
    stack.setSpacing(lg.SPACING["card_gap"])
    for t in TOASTS:
        stack.addWidget(toast(theme, *t))
    badges = QHBoxLayout()
    badges.setSpacing(lg.SPACING["inline_gap"])
    for kind in ("entry", "strong", "trim", "stop", "info", "closed"):
        badges.addWidget(lg.StatusBadge(kind, accent=ACCENT))
    badges.addStretch()
    stack.addSpacing(10)
    stack.addLayout(badges)
    stack.addStretch()
    row.addLayout(stack)
    return w


def backdrop(size, theme):
    """Stand-in for a desktop wallpaper behind the glass (only for saved images)."""
    pm = QPixmap(size)
    p = QPainter(pm)
    g = QLinearGradient(0, 0, size.width(), size.height())
    stops = ("#0F172A", "#1E1B4B", "#0C4A6E") if theme == "dark" else ("#E0F2FE", "#EDE9FE", "#FCE7F3")
    for at, col in zip((0, 0.55, 1), stops):
        g.setColorAt(at, QColor(col))
    p.fillRect(pm.rect(), g)
    for cx, cy, r, col in ((0.2, 0.25, 0.45, "#6366F1"), (0.85, 0.8, 0.5, "#06B6D4")):
        rg = QRadialGradient(QPointF(size.width() * cx, size.height() * cy), size.width() * r)
        c = QColor(col)
        c.setAlpha(90 if theme == "dark" else 60)
        rg.setColorAt(0, c)
        c.setAlpha(0)
        rg.setColorAt(1, c)
        p.fillRect(pm.rect(), rg)
    p.end()
    return pm


def render(theme, scale=2.0, pad=32) -> QPixmap:
    w = scene(theme)
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
    w.show()
    QApplication.processEvents()
    shot = w.grab()
    lw, lh = shot.width() / shot.devicePixelRatio(), shot.height() / shot.devicePixelRatio()
    out = backdrop(QSize(int((lw + 2 * pad) * scale), int((lh + 2 * pad) * scale)), theme)
    out.setDevicePixelRatio(scale)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawPixmap(QRectF(pad, pad, lw, lh), shot, QRectF(shot.rect()))
    p.end()
    w.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", choices=("dark", "light"), default="dark")
    ap.add_argument("--accent", choices=sorted(lg.ACCENTS), default="blurple")
    ap.add_argument("--save", help="write a PNG/WebP of the scene instead of opening a window")
    args = ap.parse_args()
    global ACCENT
    ACCENT = args.accent
    app = QApplication(sys.argv)
    app.setFont(lg.ui_font())
    if args.save:
        render(args.theme).save(args.save)
        return 0
    w = scene(args.theme)
    lg.prepare_glass_window(w)
    w.show()
    lg.apply_native_blur(w, args.theme)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
