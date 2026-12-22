"""One-finger scrolling in Qt's lists and tables (Browse's cards, its
sidebar, the note type and add-on lists).

Qt turns a touch it finds no use for into mouse events, and to a list a
mouse drag means "select the rows it passes": scrolling Browse with a
finger selected every row under it, and loaded each into the editor, which
made the drag stutter. Lists here behave as they do in phone apps:

- a drag scrolls, and goes on after a flick; nothing is selected
- a tap selects the row
- hold, then drag selects a range (or drags a deck in the sidebar)
- hold and let go opens the context menu, which needs a right click
  otherwise

A real mouse or trackpad keeps the desktop's behaviour, unless every
pointer is a finger (mouse_is_touch: the Termux app, whose X server gets
touches as a mouse).

QScroller's own gesture (QScroller.grabGesture) isn't used: it delays the
press by a time and scrolls after it too, so it has no hold, and Qt refuses
it in lists whose rows can be dragged. Its motion (flick, slowing down) is.
"""

from __future__ import annotations

import time
from typing import Any

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QObject, QPointF, QRectF, QSizeF, Qt, QTimer
from PyQt6.QtGui import QContextMenuEvent, QInputDevice, QMouseEvent
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QScroller,
    QScrollerProperties,
)

# a finger that moves less than this is tapping or holding
SLOP = 10
HOLD_MS = 450
# rows of the browser's table: Anki's 22 px are too low for a fingertip
ROW_HEIGHT = 34

_Input = QScroller.Input
_State = QScroller.State
_Metric = QScrollerProperties.ScrollMetric

_mouse_is_touch = False


class _Bars(QObject):
    """What the QScroller scrolls: the view's two scroll bars. The view
    itself would refuse where its rows can be dragged."""

    def __init__(self, view: QAbstractItemView) -> None:
        super().__init__(view)
        self._view = view

    def event(self, evt: QEvent | None) -> bool:
        if evt is None:
            return False
        kind = evt.type()
        if kind == QEvent.Type.ScrollPrepare:
            h, v = self._view.horizontalScrollBar(), self._view.verticalScrollBar()
            evt.setViewportSize(QSizeF(self._view.viewport().size()))  # type: ignore[attr-defined]
            evt.setContentPosRange(QRectF(0, 0, h.maximum(), v.maximum()))  # type: ignore[attr-defined]
            evt.setContentPos(QPointF(h.value(), v.value()))  # type: ignore[attr-defined]
            evt.accept()
            return True
        if kind == QEvent.Type.Scroll:
            pos = evt.contentPos()  # type: ignore[attr-defined]
            self._view.horizontalScrollBar().setValue(round(pos.x()))
            self._view.verticalScrollBar().setValue(round(pos.y()))
            return True
        return super().event(evt)


class TouchScroll(QObject):
    """Event filter on the viewport of one list."""

    # Qt may still call the filter after Python cleared the object's own
    # attributes (when Kioku quits)
    _view: QAbstractItemView | None = None
    _press: QMouseEvent | None = None
    _replaying = False

    def __init__(self, view: QAbstractItemView) -> None:
        super().__init__(view)
        self._view = view
        self._bars = _Bars(view)
        self._scroller = QScroller.scroller(self._bars)
        self._configure()
        self._press = None
        self._stopped = False  # the press stopped a list still moving
        self._dragging = False
        self._held = False
        self._passed = False  # the view has the press: it handles the moves
        self._replaying = False
        self._hold = QTimer(self)
        self._hold.setSingleShot(True)
        self._hold.setInterval(HOLD_MS)
        self._hold.timeout.connect(self._on_hold)
        view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.viewport().installEventFilter(self)

    def _configure(self) -> None:
        props = self._scroller.scrollerProperties()
        set_metric = props.setScrollMetric
        off = QScrollerProperties.OvershootPolicy.OvershootAlwaysOff
        set_metric(_Metric.HorizontalOvershootPolicy, off)
        set_metric(_Metric.VerticalOvershootPolicy, off)
        # metres; the scroller only hears of drags past SLOP
        set_metric(_Metric.DragStartDistance, 0.0)
        # mostly up and down: keep to it, or the columns wander sideways
        set_metric(_Metric.AxisLockThreshold, 0.7)
        # Qt's 0.5 m/s takes minutes through a collection of 20,000 cards
        set_metric(_Metric.MaximumVelocity, 1.5)
        set_metric(_Metric.FrameRate, QScrollerProperties.FrameRates.Fps60)
        self._scroller.setScrollerProperties(props)

    def eventFilter(self, obj: QObject | None, evt: QEvent | None) -> bool:
        if evt is None or self._view is None or self._replaying:
            return False
        kind = evt.type()
        if kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick):
            return self._on_press(evt)  # type: ignore[arg-type]
        if kind == QEvent.Type.Wheel:
            self._scroller.stop()
        elif self._press is None:
            pass
        elif kind == QEvent.Type.MouseMove:
            return self._on_move(evt)  # type: ignore[arg-type]
        elif kind == QEvent.Type.MouseButtonRelease:
            return self._on_release(evt)  # type: ignore[arg-type]
        elif kind == QEvent.Type.Hide:
            self._reset()
        return False

    def _on_press(self, evt: QMouseEvent) -> bool:
        self._reset()
        self._stopped = self._scroller.state() == _State.Scrolling
        if evt.button() != Qt.MouseButton.LeftButton or not is_touch(evt):
            self._scroller.stop()
            return False
        self._press = evt.clone()
        self._scroller.handleInput(_Input.InputPress, evt.position(), _time(evt))
        if not self._stopped:
            self._hold.start()
        evt.accept()
        return True

    def _on_move(self, evt: QMouseEvent) -> bool:
        assert self._press is not None
        if not evt.buttons():
            # the release went elsewhere (a drag and drop)
            self._reset()
            return False
        if not self._dragging:
            moved = evt.position() - self._press.position()
            if max(abs(moved.x()), abs(moved.y())) <= SLOP:
                return True
            self._hold.stop()
            self._dragging = True
            if self._held:
                self._pass_press()
        if self._passed:
            return False
        self._scroller.handleInput(_Input.InputMove, evt.position(), _time(evt))
        return True

    def _on_release(self, evt: QMouseEvent) -> bool:
        press = self._press
        assert press is not None
        held, dragged, passed = self._held, self._dragging, self._passed
        tapped = not dragged and not self._stopped
        self._scroller.handleInput(_Input.InputRelease, evt.position(), _time(evt))
        # before the view gets anything: a tap may close its window
        self._reset()
        # held on a row selected with others: they stay selected, for the menu
        if tapped and not held:
            self._send(press)
            passed = True
        if passed:
            self._send(evt)
        if held and not dragged:
            pos, where = press.position().toPoint(), press.globalPosition().toPoint()
            # after this event: the menu runs its own event loop
            QTimer.singleShot(0, lambda: self._open_menu(pos, where))
        return True

    def _on_hold(self) -> None:
        if self._press is None or self._dragging:
            return
        self._held = True
        # a press on one of several selected rows would leave only that one:
        # wait for what comes, a drag or the menu
        view = self._view
        selection = view.selectionModel()
        index = view.indexAt(self._press.position().toPoint())
        if (
            selection is not None
            and selection.isSelected(index)
            and len(selection.selectedRows()) > 1
        ):
            return
        self._pass_press()

    def _pass_press(self) -> None:
        if not self._passed and self._press is not None:
            self._passed = True
            self._scroller.stop()
            self._send(self._press)

    def _send(self, evt: QMouseEvent) -> None:
        if sip.isdeleted(self._view):
            return
        self._replaying = True
        try:
            QApplication.sendEvent(self._view.viewport(), evt)
        finally:
            if not sip.isdeleted(self):
                self._replaying = False

    def _open_menu(self, pos: Any, where: Any) -> None:
        if sip.isdeleted(self) or sip.isdeleted(self._view) or not self._view.isVisible():
            return
        QApplication.sendEvent(
            self._view.viewport(),
            QContextMenuEvent(QContextMenuEvent.Reason.Mouse, pos, where),
        )

    def _reset(self) -> None:
        self._hold.stop()
        self._press = None
        self._dragging = self._held = self._passed = False


def is_touch(evt: QMouseEvent) -> bool:
    # mouse events Qt makes from touches carry the touch screen as their device
    # (PyQt has no QMouseEvent.source())
    return _mouse_is_touch or evt.deviceType() in (
        QInputDevice.DeviceType.TouchScreen,
        QInputDevice.DeviceType.Stylus,
    )


def _time(evt: QMouseEvent) -> int:
    return evt.timestamp() or int(time.monotonic() * 1000)


def adopt(view: QObject) -> TouchScroll | None:
    """Give a list finger scrolling, once. Table headers keep their drags,
    which move and resize columns."""
    if not isinstance(view, QAbstractItemView) or isinstance(view, QHeaderView):
        return None
    known = view.findChild(TouchScroll, options=Qt.FindChildOption.FindDirectChildrenOnly)
    return known or TouchScroll(view)


def set_mouse_is_touch(on: bool) -> None:
    global _mouse_is_touch
    _mouse_is_touch = on


def fit_rows(table: Any) -> None:
    """Rows of a table (Browse) as high as a fingertip needs."""
    header = table.verticalHeader()
    if header.defaultSectionSize() < ROW_HEIGHT:
        header.setDefaultSectionSize(ROW_HEIGHT)
