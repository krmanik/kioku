"""kioku.touchscroll in read-only text (Check Media's report): a finger's
drag scrolls instead of selecting. Text that can be edited is left to Qt."""

from __future__ import annotations

import pytest
from PyQt6.QtGui import QTextOption
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit, QVBoxLayout, QWidget
from test_touchscroll import Finger, app

from kioku import touchscroll


@pytest.fixture(params=[QPlainTextEdit, QTextEdit])
def text(request, monkeypatch):
    monkeypatch.setattr(touchscroll, "_time", touchscroll._time)
    w = request.param()
    w.setReadOnly(True)
    w.setPlainText("\n".join(f"a file name {i}.jpg" for i in range(300)))
    w.setWordWrapMode(QTextOption.WrapMode.NoWrap)
    w.resize(300, 400)
    w.show()
    assert touchscroll.adopt(w) is touchscroll.adopt(w) is not None
    app.processEvents()
    yield w
    w.close()
    w.deleteLater()


def scrolled(w) -> int:
    step = w.fontMetrics().lineSpacing() if isinstance(w, QPlainTextEdit) else 1
    return w.verticalScrollBar().value() * step


def test_drag_scrolls_with_the_finger_and_selects_nothing(text) -> None:
    finger = Finger(text)
    finger.down(300)
    finger.move(100)
    QTest.qWait(50)
    assert 170 <= scrolled(text) <= 210
    finger.up()
    assert not text.textCursor().hasSelection()


def test_flick_reaches_the_end_and_stays_there(text) -> None:
    bar = text.verticalScrollBar()
    bar.setValue(bar.maximum() - 2)
    finger = Finger(text)
    finger.down(300)
    finger.move(100)
    finger.up(after=5)
    QTest.qWait(300)
    assert bar.value() == bar.maximum()


def test_hold_then_drag_selects(text) -> None:
    finger = Finger(text)
    finger.down(100)
    QTest.qWait(touchscroll.HOLD_MS + 100)
    finger.move(200)
    finger.up()
    assert text.textCursor().hasSelection()
    assert text.verticalScrollBar().value() == 0


def test_hold_on_a_selection_keeps_it_for_the_menu(text, monkeypatch) -> None:
    menus = []
    monkeypatch.setattr(touchscroll.TouchScroll, "_open_menu", lambda self, *at: menus.append(at))
    text.selectAll()
    finger = Finger(text)
    finger.down(100)
    QTest.qWait(touchscroll.HOLD_MS + 100)
    finger.up()
    QTest.qWait(20)
    assert len(menus) == 1 and text.textCursor().hasSelection()


@pytest.mark.parametrize("change", ["editable", "short"])
def test_text_to_edit_or_with_nothing_to_scroll_is_left_to_qt(text, change) -> None:
    if change == "editable":
        text.setReadOnly(False)
    else:
        text.setPlainText("one\ntwo\nthree\nfour\nfive")
    app.processEvents()
    finger = Finger(text)
    finger.down(5)
    finger.move(60)
    finger.up()
    assert text.textCursor().hasSelection()


def test_a_mouse_selects(text) -> None:
    mouse = Finger(text, None)
    mouse.down(100)
    mouse.move(200)
    mouse.up()
    assert text.textCursor().hasSelection()


def test_long_text_in_a_scrolling_page_scrolls_itself(text) -> None:
    page = QWidget()
    QVBoxLayout(page).addWidget(text)
    assert touchscroll._scrolls_itself(text)
    assert touchscroll._page_at(text.viewport()) is None
    text.setParent(None)
