"""kioku.windows: the scrolling tab pages (Preferences) and tall dialogs
under a finger. A tap may close its window: with Qt's own gesture
(QScroller.grabGesture) that ended the app (TestFlight 0.2.15)."""

from __future__ import annotations

import os
import subprocess
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QEvent, QPointF, QRect, Qt
from PyQt6.QtGui import QInputDevice, QMouseEvent, QPointingDevice
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGroupBox,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from kioku import touchscroll, windows

app = QApplication.instance() or QApplication([])

FINGER = QPointingDevice(
    "finger", 7, QInputDevice.DeviceType.TouchScreen, QPointingDevice.PointerType.Finger,
    QInputDevice.Capability.Position, 1, 0,
)
T = QEvent.Type


class Finger:
    """Touches a window as Qt's platform plugin does: through its QWindow."""

    def __init__(self, window: QWidget, device=FINGER) -> None:
        self.window, self.device, self.at, self.now = window, device, QPointF(), 1000

    def _send(self, kind: QEvent.Type, buttons: Qt.MouseButton) -> None:
        handle = self.window.windowHandle()
        button = Qt.MouseButton.NoButton if kind == T.MouseMove else Qt.MouseButton.LeftButton
        where = QPointF(self.window.mapToGlobal(self.at.toPoint()))
        args = (kind, self.at, where, button, buttons, Qt.KeyboardModifier.NoModifier)
        touchscroll._time = lambda _evt: self.now
        QApplication.sendEvent(handle, QMouseEvent(*args, self.device) if self.device else QMouseEvent(*args))

    def down(self, w: QWidget) -> None:
        self.at = QPointF(w.mapTo(self.window, w.rect().center()))
        self._send(T.MouseButtonPress, Qt.MouseButton.LeftButton)

    def move(self, dx: float, dy: float, steps: int = 10) -> None:
        start = self.at
        for i in range(1, steps + 1):
            self.now += 16
            self.at = QPointF(start.x() + dx * i / steps, start.y() + dy * i / steps)
            self._send(T.MouseMove, Qt.MouseButton.LeftButton)
        QTest.qWait(50)  # QScroller moves the page on a timer

    def up(self) -> None:
        self.now += 200
        self._send(T.MouseButtonRelease, Qt.MouseButton.NoButton)

    def tap(self, w: QWidget) -> None:
        self.down(w)
        self.up()


class Page:
    def __init__(self) -> None:
        self.dialog = QDialog()
        self.tabs = QTabWidget()
        QVBoxLayout(self.dialog).addWidget(self.tabs)
        page = QWidget()
        box = QVBoxLayout(page)
        self.button, self.edit = QPushButton("button"), QLineEdit()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        filler = QFrame()
        filler.setMinimumHeight(1500)
        for w in (self.button, self.edit, self.slider, filler):
            box.addWidget(w)
        self.tabs.addTab(page, "one")
        self.tabs.addTab(QWidget(), "two")
        self.clicks: list[int] = []
        self.button.clicked.connect(lambda: self.clicks.append(1))
        windows._scroll_pages(self.tabs)
        self.dialog.resize(400, 500)
        self.dialog.show()
        app.processEvents()
        self.area = self.tabs.widget(0)
        self.bar = self.area.verticalScrollBar()


@pytest.fixture
def page(monkeypatch):
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args))
    monkeypatch.setattr(touchscroll, "_time", touchscroll._time)
    p = Page()
    assert p.bar.maximum() > 0
    yield p
    p.dialog.close()
    p.dialog.deleteLater()
    app.processEvents()
    assert errors == []


CLOSES = """
import ctypes, os, signal, sys
sys.path += {path!r}  # desktop PyQt6 first (conftest)
import conftest
sys.modules["kioku_platform"] = conftest.FakePlatform()
libc = ctypes.CDLL(None)
libc.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
for s in (signal.SIGSEGV, signal.SIGBUS, signal.SIGABRT):  # no crash dialog
    libc.signal(s, ctypes.cast(libc._exit, ctypes.c_void_p))
import test_page_touch as t
from PyQt6 import sip
for i in range(20):
    p = t.Page()
    p.button.clicked.connect(lambda _=False, d=p.dialog: sip.delete(d))
    finger = t.Finger(p.dialog)
    finger.down(p.button)
    finger.up()
    assert p.clicks == [1], p.clicks
    t.app.processEvents()
print("survived")
"""


def test_a_tap_may_free_its_window() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    code = CLOSES.format(path=[here, os.path.join(here, "..", "python")])
    # a crash would end pytest: in a process of its own
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                       env=dict(os.environ, MallocScribble="1"))
    assert p.returncode == 0 and "survived" in p.stdout, f"exit {p.returncode}: {p.stderr[-600:]}"


def test_tap_clicks_once(page) -> None:
    Finger(page.dialog).tap(page.button)
    assert page.clicks == [1]
    assert page.bar.value() == 0


def test_drag_scrolls_and_clicks_nothing(page) -> None:
    finger = Finger(page.dialog)
    finger.down(page.button)
    finger.move(0, -100)
    assert 80 <= page.bar.value() <= 100
    finger.up()
    assert page.clicks == [] and not page.button.isDown()


def test_drag_from_a_field_leaves_the_focus(page) -> None:
    """The focus would open the keyboard."""
    page.dialog.activateWindow()
    page.button.setFocus()
    finger = Finger(page.dialog)
    finger.down(page.edit)
    finger.move(0, -5)
    finger.move(0, -60)
    finger.up()
    assert page.bar.value() > 0
    assert page.dialog.focusWidget() is page.button


def test_tap_gives_a_field_the_focus(page) -> None:
    page.dialog.activateWindow()
    page.button.setFocus()
    Finger(page.dialog).tap(page.edit)
    assert page.dialog.focusWidget() is page.edit


def test_hold_then_drag_moves_a_slider(page) -> None:
    page.slider.setValue(50)
    finger = Finger(page.dialog)
    finger.down(page.slider)
    QTest.qWait(touchscroll.PAGE_HOLD_MS + 100)
    finger.move(80, 0)
    finger.up()
    assert page.slider.value() > 60
    assert page.bar.value() == 0


def test_a_mouse_is_left_alone(page) -> None:
    mouse = Finger(page.dialog, None)
    mouse.down(page.button)
    assert page.button.isDown()  # at once, not held back
    mouse.up()
    assert page.clicks == [1]


def test_tab_strip_scrolls_and_selects() -> None:
    dialog, tabs = QDialog(), QTabWidget()
    for i in range(9):
        tabs.addTab(QWidget(), f"a long tab name {i}")
    QVBoxLayout(dialog).addWidget(tabs)
    dialog.resize(400, 500)
    dialog.show()
    app.processEvents()
    windows._fit_tabs(tabs, 400)
    app.processEvents()
    strip = dialog.findChild(windows.TabStrip)
    finger = Finger(dialog)
    finger.down(strip)
    finger.move(-120, 0)
    finger.up()
    assert strip.horizontalScrollBar().value() >= 80
    assert tabs.currentIndex() == 0
    QTest.qWait(600)
    second = strip.widget().tabRect(2).center()
    finger.at = QPointF(strip.widget().mapTo(dialog, second))
    finger._send(T.MouseButtonPress, Qt.MouseButton.LeftButton)
    finger.up()
    assert tabs.currentIndex() == 2
    dialog.close()


# --- dialogs taller than the screen ---


def tall_dialog() -> tuple[QDialog, QDialogButtonBox, QLineEdit]:
    dialog = QDialog()
    box = QVBoxLayout(dialog)
    first = None
    for i in range(6):
        group = QGroupBox(f"group {i}")
        inner = QVBoxLayout(group)
        edit = QLineEdit()
        edit.setMinimumHeight(80)
        inner.addWidget(edit)
        first = first or edit
        box.addWidget(group)
    box.addStretch(1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    box.addWidget(buttons)
    return dialog, buttons, first


def test_tall_dialog_scrolls_above_its_buttons() -> None:
    dialog, buttons, first = tall_dialog()
    dialog.show()
    app.processEvents()
    assert dialog.layout().minimumSize().height() > 500
    for _ in range(2):  # fitted at each show and rotation: only one scroll area
        windows._fit_children(dialog, QRect(0, 0, 800, 400))
    dialog.setMinimumSize(0, 0)
    dialog.setGeometry(0, 0, 800, 400)
    app.processEvents()
    areas = dialog.findChildren(QScrollArea, windows.SCROLL_PAGE)
    assert len(areas) == 1 and areas[0].isAncestorOf(first)
    assert dialog.height() == 400
    assert buttons.mapTo(dialog, buttons.rect().bottomLeft()).y() < 400
    assert not areas[0].isAncestorOf(buttons)
    assert areas[0].verticalScrollBar().maximum() > 0
    first.setMinimumWidth(600)  # then turned to portrait: nothing is cut off
    dialog.setGeometry(0, 0, 400, 800)
    app.processEvents()
    assert areas[0].horizontalScrollBar().maximum() == 0
    dialog.close()


def test_dialog_that_fits_stays_as_it_is() -> None:
    dialog, _, _ = tall_dialog()
    dialog.show()
    windows._fit_children(dialog, QRect(0, 0, 800, 1400))
    assert dialog.findChildren(QScrollArea) == []
    dialog.close()
