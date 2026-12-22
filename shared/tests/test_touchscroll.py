"""kioku.touchscroll: in lists a finger's drag scrolls, a tap selects, hold and
drag selects a range, hold and release opens the context menu. A real mouse
keeps the desktop's behaviour."""

from __future__ import annotations

import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtGui import QInputDevice, QMouseEvent, QPointingDevice, QStandardItem, QStandardItemModel
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QAbstractItemView, QApplication, QTableView

from kioku import touchscroll

app = QApplication.instance() or QApplication([])

FINGER = QPointingDevice(
    "finger", 7, QInputDevice.DeviceType.TouchScreen, QPointingDevice.PointerType.Finger,
    QInputDevice.Capability.Position, 1, 0,
)
T = QEvent.Type


class Finger:
    def __init__(self, view: QTableView, device=FINGER) -> None:
        self.view, self.device, self.now, self.at = view, device, 1000, QPointF()

    def _send(self, kind: QEvent.Type, buttons: Qt.MouseButton) -> None:
        button = Qt.MouseButton.NoButton if kind == T.MouseMove else Qt.MouseButton.LeftButton
        where = QPointF(self.view.viewport().mapToGlobal(self.at.toPoint()))
        args = (kind, self.at, where, button, buttons, Qt.KeyboardModifier.NoModifier)
        evt = QMouseEvent(*args, self.device) if self.device else QMouseEvent(*args)
        touchscroll._time = lambda _evt: self.now  # PyQt events have no setTimestamp
        QApplication.sendEvent(self.view.viewport(), evt)

    def down(self, y: float) -> None:
        self.at = QPointF(50, y)
        self._send(T.MouseButtonPress, Qt.MouseButton.LeftButton)

    def move(self, y: float, steps: int = 10) -> None:
        start = self.at.y()
        for i in range(1, steps + 1):
            self.now += 16
            self.at = QPointF(50, start + (y - start) * i / steps)
            self._send(T.MouseMove, Qt.MouseButton.LeftButton)

    def up(self, after: int = 200) -> None:
        self.now += after
        self._send(T.MouseButtonRelease, Qt.MouseButton.NoButton)


@pytest.fixture
def view(monkeypatch):
    # PyQt aborts Python on an exception in an event filter, unless a hook takes it
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args))
    monkeypatch.setattr(touchscroll, "_time", touchscroll._time)  # put back after
    v = QTableView()
    model = QStandardItemModel(500, 1, v)
    for i in range(500):
        model.setItem(i, 0, QStandardItem(str(i)))
    v.setModel(model)
    v.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    v.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    v.menus = []
    v.customContextMenuRequested.connect(v.menus.append)
    v.resize(300, 400)
    touchscroll.fit_rows(v)
    v.show()
    assert touchscroll.adopt(v) is touchscroll.adopt(v)
    app.processEvents()
    yield v
    touchscroll.set_mouse_is_touch(False)
    v.close()
    v.deleteLater()
    app.processEvents()
    assert errors == []


def rows(v: QTableView) -> list[int]:
    return sorted(i.row() for i in v.selectionModel().selectedRows())


def test_drag_scrolls_and_selects_nothing(view) -> None:
    f = Finger(view)
    f.down(300)
    f.move(100)
    QTest.qWait(50)  # the scroller moves the list once per frame
    assert 170 <= view.verticalScrollBar().value() <= 200
    f.up()
    QTest.qWait(50)
    assert rows(view) == [] and view.menus == []


def test_flick_goes_on_and_a_touch_stops_it(view) -> None:
    f = Finger(view)
    f.down(300)
    f.move(100, steps=5)
    f.up(after=5)
    bar = view.verticalScrollBar()
    at = bar.value()
    QTest.qWait(150)
    assert bar.value() > at + 50
    f.down(200)
    f.up(after=30)
    at = bar.value()
    QTest.qWait(100)
    assert bar.value() == at
    assert rows(view) == []


def test_tap_selects_one_row(view) -> None:
    f = Finger(view)
    f.down(3 * touchscroll.ROW_HEIGHT + 5)
    f.move(3 * touchscroll.ROW_HEIGHT + 9, steps=1)
    assert rows(view) == []
    f.up()
    assert rows(view) == [3]
    QTest.qWait(touchscroll.HOLD_MS + 100)
    assert view.menus == []


def test_hold_and_drag_selects_a_range(view) -> None:
    f = Finger(view)
    f.down(touchscroll.ROW_HEIGHT + 5)
    QTest.qWait(touchscroll.HOLD_MS + 100)
    assert rows(view) == [1]
    f.move(4 * touchscroll.ROW_HEIGHT + 5)
    f.up()
    QTest.qWait(50)
    assert rows(view) == [1, 2, 3, 4]
    assert view.verticalScrollBar().value() == 0 and view.menus == []
    # hold on the selection: the menu is for all of it
    f.down(2 * touchscroll.ROW_HEIGHT + 5)
    QTest.qWait(touchscroll.HOLD_MS + 100)
    f.up()
    QTest.qWait(50)
    assert rows(view) == [1, 2, 3, 4] and len(view.menus) == 1
    # a tap ends it
    f.down(2 * touchscroll.ROW_HEIGHT + 5)
    f.up()
    assert rows(view) == [2]


def test_hold_and_release_opens_the_menu(view) -> None:
    f = Finger(view)
    f.down(2 * touchscroll.ROW_HEIGHT + 5)
    QTest.qWait(touchscroll.HOLD_MS + 100)
    f.up()
    QTest.qWait(50)
    assert rows(view) == [2] and len(view.menus) == 1


def test_mouse_selects_as_on_the_desktop(view) -> None:
    f = Finger(view, device=None)
    f.down(5)
    assert rows(view) == [0]
    f.move(3 * touchscroll.ROW_HEIGHT + 5)
    f.up()
    assert rows(view) == [0, 1, 2, 3] and view.verticalScrollBar().value() == 0
    # Termux: touches come as a mouse
    touchscroll.set_mouse_is_touch(True)
    f.down(300)
    f.move(100)
    QTest.qWait(50)
    f.up()
    assert rows(view) == [0, 1, 2, 3] and view.verticalScrollBar().value() > 150


def test_header_keeps_its_drags(view) -> None:
    assert touchscroll.adopt(view.horizontalHeader()) is None
