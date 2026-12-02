"""Appearance and page scrolling on the native Qt shell."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import QPoint, QRect, Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import (QApplication, QCheckBox, QLabel, QStyle,
                                   QStyleOptionSlider, QWidget)
    from app.storage import load_settings, save_settings
    from app.ui import MainWindow
    QT_AVAILABLE = True
except ImportError:
    QT_AVAILABLE = False


@unittest.skipUnless(QT_AVAILABLE, 'PySide6 is required for desktop UI tests')
class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])
        cls.application.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.data = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch('app.theme.high_contrast', return_value=False))
        self.enterContext(mock.patch('app.ui.high_contrast', return_value=False))

    def open_window(self):
        window = MainWindow(data_dir=self.data, autoload=False)
        window.resize(1320, 520)
        window.show()
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.close)
        return window

    def test_old_artwork_preference_keeps_both_overview_backgrounds(self):
        save_settings({'theme': 'light', 'font_scale': 1.15, 'artwork': False}, self.data)
        window = self.open_window()
        self.assertEqual(window.brand.text(), 'Antigravity\n中文助手')
        self.assertFalse(any('你的译文，由你决定。' in label.text()
                             for label in window.sidebar.findChildren(QLabel)))
        self.assertFalse(any(box.text() == '显示日夜插画'
                             for box in window.findChildren(QCheckBox)))
        self.assertEqual(window.font_combo.currentData(), 1.15)
        # This strip is in the exposed artwork, between the cards and scrollbar.
        strip = QRect(window.width() - 84, 100, 24, 64)
        samples = []
        for theme in ('light', 'dark'):
            window.theme_combo.setCurrentIndex(window.theme_combo.findData(theme))
            self.application.processEvents()
            image = window.grab(strip).toImage()
            pixels = {image.pixel(x, y) for x in range(0, image.width(), 4)
                      for y in range(0, image.height(), 4)}
            self.assertGreater(len(pixels), 2, 'overview artwork missing for ' + theme)
            samples.append(image)
        self.assertNotEqual(samples[0], samples[1])
        saved = load_settings(self.data)
        self.assertNotIn('artwork', saved)
        self.assertEqual(saved['font_scale'], 1.15)
        self.assertEqual(saved['theme'], 'dark')

    def test_page_scrollbars_paint_and_respond_to_drag_and_wheel(self):
        window = self.open_window()
        for page, theme in ((0, 'dark'), (3, 'light')):
            with self.subTest(page=page, theme=theme):
                window.theme_combo.setCurrentIndex(window.theme_combo.findData(theme))
                window.navigate(page)
                self.application.processEvents()
                area = window.pages.currentWidget()
                bar = area.verticalScrollBar()
                self.assertTrue(bar.isVisible())
                option = QStyleOptionSlider()
                bar.initStyleOption(option)
                def center(control):
                    return bar.style().subControlRect(QStyle.ComplexControl.CC_ScrollBar,
                                                       option, control, bar).center()
                handle = center(QStyle.SubControl.SC_ScrollBarSlider)
                track = center(QStyle.SubControl.SC_ScrollBarAddPage)
                # Rendering without the parent background exposes any bleed-through.
                surface = QPixmap(bar.size())
                surface.fill(Qt.GlobalColor.transparent)
                bar.render(surface, renderFlags=QWidget.RenderFlag.DrawChildren)
                image = surface.toImage()
                thumb_color, track_color = image.pixelColor(handle), image.pixelColor(track)
                self.assertEqual(thumb_color.alpha(), 255)
                self.assertEqual(track_color.alpha(), 255)
                self.assertNotEqual(thumb_color, track_color)

                end = handle + QPoint(0, 70)
                QTest.mousePress(bar, Qt.MouseButton.LeftButton, pos=handle)
                try:
                    self.assertTrue(bar.isSliderDown())
                    QTest.mouseMove(bar, end)
                    dragged = bar.value()
                    self.assertGreater(dragged, bar.minimum())
                    self.assertEqual(area.widget().y(), -dragged)
                finally:
                    QTest.mouseRelease(bar, Qt.MouseButton.LeftButton, pos=end)
                self.assertFalse(bar.isSliderDown())
                viewport = area.viewport()
                # The right margin targets the page instead of a nested text editor.
                wheel_pos = viewport.mapTo(window, QPoint(viewport.width() - 5, 100))
                QTest.wheelEvent(window.windowHandle(), wheel_pos, QPoint(0, 120))
                self.assertLess(bar.value(), dragged)
                self.assertEqual(area.widget().y(), -bar.value())

    def test_wheel_over_font_selector_scrolls_help_but_click_and_keys_select(self):
        window = self.open_window()
        window.navigate(3)
        area = window.pages.currentWidget()
        bar = area.verticalScrollBar()
        combo = window.font_combo
        for focused in (False, True):
            with self.subTest(focused=focused):
                (combo if focused else window.nav_buttons[3]).setFocus()
                area.ensureWidgetVisible(combo)
                self.application.processEvents()
                self.assertEqual(combo.hasFocus(), focused)
                pos = combo.mapTo(window, combo.rect().center())
                self.assertIs(window.childAt(pos), combo)
                before = bar.value()
                QTest.wheelEvent(window.windowHandle(), pos, QPoint(0, -120))
                self.assertEqual(combo.currentData(), 1.0)
                self.assertGreater(bar.value(), before)

        area.ensureWidgetVisible(combo)
        QTest.mouseClick(combo, Qt.MouseButton.LeftButton)
        view = combo.view()
        self.assertTrue(view.isVisible())
        option = combo.model().index(combo.findData(1.15), 0)
        pos = view.visualRect(option).center()
        QTest.mouseMove(view.viewport(), pos)
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=pos)
        self.assertEqual(combo.currentData(), 1.15)
        QTest.keyClick(combo, Qt.Key.Key_Up)
        self.assertEqual(combo.currentData(), 1.0)
