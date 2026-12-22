"""kioku.touchscroll in the kinds of lists Anki and add-ons use: a combo box's
popup, check boxes, trees that open on a double tap, rows with a sliding drag
of their own (the Fields dialog)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QEvent, QPointF, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
)

from kioku import touchscroll
from test_touchscroll import Finger

app = QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(touchscroll, "_time", touchscroll._time)


def tap(view, y: float, kind=None) -> None:
    f = Finger(view)
    if kind is None:
        f.down(y)
    else:
        f.at = QPointF(50, y)
        f._send(kind, Qt.MouseButton.LeftButton)
    f.up(after=30)


def test_combo_popup_scrolls_and_a_tap_chooses() -> None:
    combo = QComboBox()
    combo.addItems([f"deck {i}" for i in range(200)])
    combo.setMaxVisibleItems(8)
    combo.show()
    combo.showPopup()
    app.processEvents()
    view = combo.view()
    touchscroll.adopt(view)
    QTest.qWait(QApplication.doubleClickInterval() + 50)  # Qt ignores a release right after opening
    f = Finger(view)
    f.down(90)
    f.move(20)
    QTest.qWait(50)
    assert view.verticalScrollBar().value() > 0
    f.up()
    QTest.qWait(50)
    assert view.isVisible() and combo.currentIndex() == 0
    want = view.indexAt(QPointF(50, 30).toPoint()).row()
    assert want > 0
    tap(view, 30)
    QTest.qWait(50)
    assert combo.currentIndex() == want and not view.isVisible()
    combo.close()


def test_check_boxes_toggle_with_a_tap_only() -> None:
    lst = QListWidget()
    for i in range(100):
        item = QListWidgetItem(f"add-on {i}")
        item.setCheckState(Qt.CheckState.Unchecked)
        lst.addItem(item)
    lst.resize(200, 200)
    lst.show()
    touchscroll.adopt(lst)
    rect = lst.visualItemRect(lst.item(1))
    f = Finger(lst)
    f.at = QPointF(10, rect.center().y())
    f._send(QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton)
    f.up(after=30)
    assert lst.item(1).checkState() == Qt.CheckState.Checked
    f.down(150)
    f.move(40)
    f.up()
    assert [i for i in range(100) if lst.item(i).checkState() == Qt.CheckState.Checked] == [1]
    lst.close()


def test_double_tap_and_single_tap_signals() -> None:
    tree = QTreeWidget()
    top = QTreeWidgetItem(tree, ["deck"])
    QTreeWidgetItem(top, ["child"])
    clicked, double = [], []
    tree.itemClicked.connect(lambda *_: clicked.append(1))
    tree.itemDoubleClicked.connect(lambda *_: double.append(1))
    tree.resize(200, 200)
    tree.show()
    touchscroll.adopt(tree)
    tap(tree, 8)
    assert clicked == [1] and double == [] and not top.isExpanded()
    tap(tree, 8, QEvent.Type.MouseButtonDblClick)
    assert double == [1] and top.isExpanded()
    tree.close()


def test_rows_that_move_scroll_until_held() -> None:
    lst = QListWidget()
    lst.addItems([f"field {i}" for i in range(100)])
    lst.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
    lst.resize(200, 200)
    lst.show()
    touchscroll.adopt(lst)
    started = []
    lst.startDrag = lambda actions: started.append(1)
    f = Finger(lst)
    f.down(150)
    f.move(30)
    QTest.qWait(50)
    f.up()
    assert lst.verticalScrollBar().value() > 0 and not started
    lst.close()


def test_list_hidden_during_a_touch() -> None:
    lst = QListWidget()
    lst.addItems(["a", "b", "c"])
    lst.show()
    touchscroll.adopt(lst)
    f = Finger(lst)
    f.down(5)
    lst.hide()
    QTest.qWait(touchscroll.HOLD_MS + 100)
    assert lst.selectedItems() == []
    lst.close()
