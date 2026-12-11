"""Editing the current card during review (GitHub issue #41).

Anki redraws the card on the review screen after its note changes, but only
while the main window has the focus: on desktop the Edit window has it while
the user types, and the card (with its audio) is redrawn once, when the
focus comes back. Here taps and typing go to native web views, so Qt's focus
stays on the main window (see patches._current_window), and Anki redrew the
card after every keystroke in the editor, playing its audio each time.

While a window covers the main screen (every window but message boxes and
small dialogs fills the screen, see windows.py), the redraw waits until the
window closes. Once nothing covers it, the review screen is the one in
front: a change saved as the window closes (the editor saves its note then)
redraws the card even when Qt's focus is still in the closed window.
"""

from __future__ import annotations

from typing import Any

import aqt
from aqt import gui_hooks
from aqt.qt import QApplication, QEvent, QObject, QTimer, QWidget, sip
from aqt.reviewer import RefreshNeeded, Reviewer

from . import webengine
from .windows import OWN_MARGINS


def covering_window(mw: QWidget) -> QWidget | None:
    """The window in front of the main window, if it fills the screen. A
    window can stay visible behind the main window (an add-on's login
    window shown at start-up), which covers nothing."""
    front = webengine.front_window()
    if front is None:  # no web view yet: any visible one
        windows = [w for w in QApplication.topLevelWidgets() if w is not mw and w.isVisible()]
    else:
        windows = [] if front is mw else [front]
    return next((w for w in windows if w.property(OWN_MARGINS) is not None), None)


def _redraw_waits(reviewer: Reviewer) -> bool:
    return reviewer._refresh_needed is RefreshNeeded.NOTE_TEXT and covering_window(reviewer.mw) is not None


class _Watcher(QObject):
    """Redraws the card when the last window over the main screen closes."""

    def __init__(self, mw: Any) -> None:
        super().__init__(mw)
        self.mw = mw
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj: QObject | None, evt: QEvent | None) -> bool:
        if (
            evt is not None
            and evt.type() == QEvent.Type.Hide
            and isinstance(obj, QWidget)
            and obj.isWindow()
            and obj is not self.mw
        ):
            QTimer.singleShot(0, self.refresh)
        return False

    def refresh(self) -> None:
        mw = self.mw
        if sip.isdeleted(mw) or mw.state != "review" or covering_window(mw) is not None:
            return
        mw.reviewer.refresh_if_needed()


def apply() -> None:
    original = Reviewer.refresh_if_needed
    original_op_executed = Reviewer.op_executed

    def refresh_if_needed(self: Reviewer) -> None:
        if _redraw_waits(self):
            return
        original(self)

    def op_executed(self: Reviewer, changes: Any, handler: object | None, focused: bool) -> bool:
        return original_op_executed(self, changes, handler, covering_window(self.mw) is None)

    Reviewer.refresh_if_needed = refresh_if_needed  # type: ignore[method-assign]
    Reviewer.op_executed = op_executed  # type: ignore[method-assign]
    gui_hooks.main_window_did_init.append(lambda: _Watcher(aqt.mw))
