"""The on-screen keyboard's frame, from UIKit.

Qt's QInputMethod.keyboardRectangle() stays empty while a page's text
field has the keyboard (WebKit, not Qt, is UIKit's first responder), so
kioku.windows could not keep a window's contents above it: the editor's
web view stayed under the keyboard and WebKit scrolled the whole page to
show the caret, the editor's toolbar off the top with it (TestFlight
feedback). UIKit reports every keyboard to all observers."""

from __future__ import annotations

import logging
from ctypes import c_bool
from typing import Any, Callable

from rubicon.objc import Block, ObjCClass, ObjCInstance, at
from rubicon.objc.runtime import objc_id, send_message

from .webview import _content_view, _views, prop

logger = logging.getLogger(__name__)

CHANGE = "UIKeyboardWillChangeFrameNotification"
HIDE = "UIKeyboardWillHideNotification"
END_FRAME = "UIKeyboardFrameEndUserInfoKey"
# UIUserInterfaceIdiom
IDIOM_PHONE = 0
# from the keyboard's last change until every page is in place: UIKit's
# keyboard animation (250 ms, 500 at most) and WebKit's scrolling after it
SETTLE_MS = 700

# (x, y, width, height) in screen points, None while hidden
_frame: tuple[float, float, float, float] | None = None
_listeners: list[Callable[[], None]] = []
_blocks: list[Any] = []
_observers: list[Any] = []
_timer: Any = None


def frame() -> tuple[float, float, float, float] | None:
    return _frame


def update(name: str, end: tuple[float, float, float, float] | None) -> None:
    """Take a notification's keyboard frame and tell the listeners."""
    global _frame
    _frame = None if name == HIDE or end is None or end[2] <= 0 or end[3] <= 0 else end
    for listener in list(_listeners):
        try:
            listener()
        except Exception:
            logger.exception("keyboard listener")
    _check_scroll_later()


def _settled() -> None:
    for view in list(_views.values()):
        if prop(view.webview, "window") is not None:
            view.keep_scroll_in_range()


def _check_scroll_later() -> None:
    """Once the windows have their new size and WebKit has scrolled to the
    caret: no page may stay scrolled out of its view. With a hardware keyboard
    the keyboard's frame changes often (its bar comes and goes with the
    focus), and the Edit window's page stayed scrolled up, its toolbar gone
    and blank below (TestFlight, iPad)."""
    global _timer
    from PyQt6.QtCore import QTimer

    if _timer is None:
        _timer = QTimer()
        _timer.setSingleShot(True)
        _timer.setInterval(SETTLE_MS)
        _timer.timeout.connect(_settled)
    _timer.start()


def _note(notification: Any) -> None:
    try:
        note = ObjCInstance(notification)
        name = str(prop(note, "name"))
        end = None
        info = prop(note, "userInfo")
        value = info.objectForKey_(at(END_FRAME)) if info is not None else None
        if value is not None:
            rect = value.CGRectValue
            end = (rect.origin.x, rect.origin.y, rect.size.width, rect.size.height)
        update(name, end)
    except Exception:
        logger.exception("keyboard notification")


def is_phone() -> bool:
    device = prop(ObjCClass("UIDevice"), "currentDevice")
    return prop(device, "userInterfaceIdiom") == IDIOM_PHONE


def close() -> None:
    """Close the keyboard: a page's field loses the focus, as with the check
    mark in WebKit's bar; for Qt's own fields as the Done bar does."""
    for view in list(_views.values()):
        if view.typing_focus():
            content = _content_view(view.webview)
            send_message(content, "resignFirstResponder", restype=c_bool, argtypes=[])
            return
    from PyQt6.QtGui import QGuiApplication

    im = QGuiApplication.inputMethod()
    if im is not None:
        im.hide()


def watch(listener: Callable[[], None]) -> None:
    """Call listener (on the main thread) whenever the keyboard's frame
    changes or it hides."""
    _listeners.append(listener)
    if _observers:
        return
    center = prop(ObjCClass("NSNotificationCenter"), "defaultCenter")
    queue = prop(ObjCClass("NSOperationQueue"), "mainQueue")
    block = Block(_note, None, objc_id)
    _blocks.append(block)
    for name in (CHANGE, HIDE):
        _observers.append(
            center.addObserverForName_object_queue_usingBlock_(at(name), None, queue, block)
        )
