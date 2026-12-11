"""Import / token / painting tests. Offscreen: no window is shown and no native blur is applied."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter
from PyQt6.QtWidgets import QApplication, QWidget

import theme_liquid_glass as lg

APP = QApplication.instance() or QApplication([])


class TestTokens(unittest.TestCase):
    def test_public_api_exists(self):
        for name in lg.__all__:
            self.assertTrue(hasattr(lg, name), name)

    def test_both_modes_share_keys(self):
        self.assertEqual(set(lg.PALETTE["dark"]), set(lg.PALETTE["light"]))
        self.assertEqual(set(lg.GLASS_LAYERS["dark"]), set(lg.GLASS_LAYERS["light"]))
        self.assertIs(lg.pal("anything-else"), lg.PALETTE["dark"])
        self.assertIs(lg.glass_layers("light"), lg.GLASS_LAYERS["light"])

    def test_glass_is_translucent_over_blur_and_solid_without(self):
        for mode in ("dark", "light"):
            alpha = lg.GLASS_LAYERS[mode]["window_alpha"]
            self.assertLess(alpha[True], 0.5)
            self.assertGreater(alpha[False], 0.9)

    def test_status_styles(self):
        for kind in ("entry", "strong", "trim", "stop", "info", "closed"):
            style = lg.status_style(kind)
            for key in ("label", "color", "text_light", "text_dark", "highlight"):
                self.assertIn(key, style)
            self.assertTrue(QColor(style["color"]).isValid())
        self.assertTrue(lg.status_style("entry")["highlight"])
        self.assertTrue(lg.status_style("strong")["highlight"])
        self.assertIn("dim", lg.status_style("closed"))
        self.assertEqual(lg.status_style("unknown"), lg.STATUS_STYLES["info"])

    def test_highlight_follows_accent(self):
        for key, (primary, _secondary) in lg.ACCENTS.items():
            for kind in ("entry", "strong"):
                style = lg.status_style(kind, key)
                self.assertEqual(style["color"], primary.upper())
                self.assertNotEqual(style["text_dark"], style["text_light"])
        self.assertEqual(lg.status_style("strong", "#123ABC")["color"], "#123ABC")
        self.assertEqual(lg.status_style("strong")["color"], lg.ACCENTS[lg.DEFAULT_ACCENT][0])
        self.assertNotIn("#EF4444", {lg.status_style("strong", k)["color"] for k in ("blurple", "aurora", "emerald")})

    def test_semantic_states_do_not_follow_accent(self):
        for kind, color in (("trim", "#F59E0B"), ("stop", "#F43F5E"), ("closed", "#64748B")):
            for key in lg.ACCENTS:
                self.assertEqual(lg.status_style(kind, key)["color"], color)

    def test_accent_text_contrast(self):
        for key, (primary, _s) in lg.ACCENTS.items():
            dark, light = QColor(lg.accent_text(primary, "dark")), QColor(lg.accent_text(primary, "light"))
            self.assertGreater(dark.lightness(), QColor(primary).lightness())
            self.assertLess(light.lightness(), QColor(primary).lightness())

    def test_dimmed_moves_toward_grey(self):
        red, grey = QColor("#EF4444"), QColor(lg.pal("dark")["subtle"])
        out = lg.dimmed("#EF4444", "dark", 1.0)
        self.assertEqual(out.rgb(), grey.rgb())
        half = lg.dimmed("#EF4444", "dark", 0.5)
        self.assertLess(half.red(), red.red())

    def test_rgba_and_css_variables(self):
        self.assertEqual(lg.rgba("#FF0000", 0.5), "rgba(255, 0, 0, 0.5)")
        css = lg.css_variables("light", "aurora")
        self.assertEqual(css["--lg-accent"], "#06B6D4")
        self.assertEqual(css["--lg-highlight"], "#06B6D4")
        self.assertEqual(css["--lg-status-entry"], "#06B6D4")
        self.assertEqual(css["--lg-radius-card"], "12px")
        self.assertIn("--lg-status-trim", css)
        self.assertTrue(css["--lg-window"].startswith("rgba("))

    def test_qss_helpers(self):
        for theme in ("dark", "light"):
            self.assertIn("border-radius", lg.button_qss(theme))
            self.assertIn(":focus", lg.input_qss(theme))


class TestPainting(unittest.TestCase):
    def paint(self, fn, size=(80, 40)):
        img = QImage(*size, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        fn(p, QRectF(0.5, 0.5, size[0] - 1, size[1] - 1))
        p.end()
        return img

    def test_window_glass_alpha_depends_on_blur(self):
        a = self.paint(lambda p, r: lg.paint_glass(p, r, 12, "dark", blurred=True)).pixelColor(40, 20).alpha()
        b = self.paint(lambda p, r: lg.paint_glass(p, r, 12, "dark", blurred=False)).pixelColor(40, 20).alpha()
        self.assertLess(a, b)

    def test_rounded_corner_is_clear(self):
        img = self.paint(lambda p, r: lg.paint_glass(p, r, 12, "light"))
        self.assertEqual(img.pixelColor(0, 0).alpha(), 0)

    def test_highlight_stays_inside(self):
        img = self.paint(lambda p, r: lg.paint_highlight(p, r, 12, "#EF4444"))
        self.assertGreater(img.pixelColor(40, 1).alpha(), 0)     # border drawn at the edge
        self.assertEqual(img.pixelColor(40, 20).alpha(), 0)      # centre untouched

    def test_badge_and_bar(self):
        img = self.paint(lambda p, r: lg.paint_status_badge(p, r, "trim"))
        self.assertEqual(img.pixelColor(4, 20).name(), QColor("#F59E0B").name())
        img = self.paint(lambda p, r: lg.paint_light_bar(p, r, "#22C55E"))
        self.assertGreater(img.pixelColor(6, 20).alpha(), 0)


class TestWidgets(unittest.TestCase):
    def test_glass_frame_renders_every_status(self):
        for theme in ("dark", "light"):
            for status in (None, "entry", "strong", "trim", "stop", "info", "closed"):
                f = lg.GlassFrame(theme=theme, status=status)
                f.resize(120, 50)
                self.assertFalse(f.grab().isNull())
                f.deleteLater()

    def test_glass_frame_highlight_uses_accent(self):
        for accent, primary in (("emerald", "#10B981"), ("aurora", "#06B6D4")):
            f = lg.GlassFrame(theme="dark", status="strong", accent=accent)
            f.resize(120, 50)
            edge = f.grab().toImage().pixelColor(60, 1)
            self.assertLess(abs(edge.hue() - QColor(primary).hue()), 12)
            f.deleteLater()

    def test_readme_assets_exist(self):
        import re
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("README.md", "README.zh-CN.md"):
            text = open(os.path.join(root, name), encoding="utf-8").read()
            refs = re.findall(r'(assets/[\w.-]+\.(?:webp|png))', text)
            self.assertTrue(refs, name)
            for ref in refs:
                self.assertTrue(os.path.isfile(os.path.join(root, ref)), ref)

    def test_status_badge_size(self):
        b = lg.StatusBadge("stop")
        self.assertEqual(b.text, "STOP OUT")
        self.assertGreater(b.width(), b.height())

    def test_native_blur_is_safe_offscreen(self):
        w = QWidget()
        lg.prepare_glass_window(w)
        self.assertTrue(w.windowFlags() & Qt.WindowType.FramelessWindowHint)
        self.assertTrue(w.windowFlags() & Qt.WindowType.NoDropShadowWindowHint)
        self.assertTrue(w.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        self.assertFalse(lg.blur_supported())
        self.assertFalse(lg.apply_native_blur(w, "dark"))
        self.assertFalse(lg.apply_mica(w))
        self.assertFalse(lg.is_blurred(w))
        self.assertEqual(lg.outer_radius(w, 12.0), 12.0)
        lg.set_moving(w, True)    # no-op, no error
        w.setProperty(lg.BLUR_PROPERTY, True)
        self.assertEqual(lg.outer_radius(w, 12.0), lg.NATIVE_RADIUS)
        w.deleteLater()


class TestDemo(unittest.TestCase):
    def test_demo_scene_builds_and_uses_fictional_data_only(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples"))
        import demo
        for theme in ("dark", "light"):
            w = demo.scene(theme)
            self.assertFalse(w.grab().isNull())
            w.deleteLater()
        text = " ".join(" ".join(map(str, row)) for row in demo.CARDS + demo.TOASTS)
        self.assertNotRegex(text, r"\d{15,}")   # no snowflake-style IDs


if __name__ == "__main__":
    unittest.main()
