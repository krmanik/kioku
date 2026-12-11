"""The on-screen keyboard's frame, from UIKit.

Qt's QInputMethod.keyboardRectangle() stays empty while a page's text
field has the keyboard (WebKit, not Qt, is UIKit's first responder), so
kioku.windows could not keep a window's contents above it: the editor's
web view stayed under the keyboard and WebKit scrolled the whole page to
show the caret, the editor's toolbar off the top with it (TestFlight
feedback). UIKit reports every keyboard to all observers."""

from __future__ import annotations

import logging
from typing import Any, Callable

from rubicon.objc import Block, ObjCClass, ObjCInstance, at
from rubicon.objc.runtime import objc_id

from .webview import prop

logger = logging.getLogger(__name__)

CHANGE = "UIKeyboardWillChangeFrameNotification"
HIDE = "UIKeyboardWillHideNotification"
END_FRAME = "UIKeyboardFrameEndUserInfoKey"

# (x, y, width, height) in screen points, None while hidden
_frame: tuple[float, float, float, float] | None = None
_listeners: list[Callable[[], None]] = []
_blocks: list[Any] = []
_observers: list[Any] = []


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
