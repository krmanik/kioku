"""kioku.reviewredraw (GitHub issue #41): while the Edit window covers the
review screen, a change to the note does not redraw the card (and replay its
audio) after every keystroke; the card is redrawn once the window closes."""

from __future__ import annotations

import os
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from aqt.qt import QApplication, QMainWindow, QWidget
from aqt.reviewer import RefreshNeeded, Reviewer

from kioku import reviewredraw
from kioku.windows import OWN_MARGINS

app = QApplication.instance() or QApplication([])


def _setup(monkeypatch):  # type: ignore[no-untyped-def]
    redraws: list[RefreshNeeded | None] = []

    def original(self) -> None:  # type: ignore[no-untyped-def]
        redraws.append(self._refresh_needed)
        self._refresh_needed = None

    monkeypatch.setattr(Reviewer, "refresh_if_needed", original)
    monkeypatch.setattr(Reviewer, "op_executed", Reviewer.op_executed)
    monkeypatch.setattr(reviewredraw, "gui_hooks", types.SimpleNamespace(main_window_did_init=[]))
    # no web view yet: the window in front is the visible one
    monkeypatch.setattr(reviewredraw.webengine, "front_window", lambda: None)
    reviewredraw.apply()
    mw = QMainWindow()
    mw.state = "review"
    reviewer = Reviewer.__new__(Reviewer)
    reviewer.mw = mw
    mw.reviewer = reviewer
    mw.show()
    return mw, reviewer, redraws


def _editor() -> QWidget:
    w = QWidget()
    w.setProperty(OWN_MARGINS, (0, 0, 0, 0))  # windows.py made it fill the screen
    w.show()
    return w


def test_note_change_waits_for_the_window_over_the_review_screen(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw, reviewer, redraws = _setup(monkeypatch)
    watcher = reviewredraw._Watcher(mw)
    editor = _editor()
    for _ in range(3):  # a keystroke each
        reviewer._refresh_needed = RefreshNeeded.NOTE_TEXT
        reviewer.refresh_if_needed()
    assert redraws == []
    editor.hide()
    watcher.refresh()
    assert redraws == [RefreshNeeded.NOTE_TEXT]
    watcher.refresh()
    assert redraws == [RefreshNeeded.NOTE_TEXT, None]  # nothing left to redraw
    app.removeEventFilter(watcher)
    mw.hide()


def test_other_refreshes_and_an_uncovered_screen_are_unchanged(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw, reviewer, redraws = _setup(monkeypatch)
    reviewer._refresh_needed = RefreshNeeded.NOTE_TEXT
    reviewer.refresh_if_needed()
    assert redraws == [RefreshNeeded.NOTE_TEXT]
    editor = _editor()
    reviewer._refresh_needed = RefreshNeeded.QUEUES  # e.g. the card was rescheduled
    reviewer.refresh_if_needed()
    assert redraws[-1] is RefreshNeeded.QUEUES
    small = QWidget()  # a message box or small dialog: not adopted to fill the screen
    editor.hide()
    small.show()
    reviewer._refresh_needed = RefreshNeeded.NOTE_TEXT
    reviewer.refresh_if_needed()
    assert redraws[-1] is RefreshNeeded.NOTE_TEXT
    small.hide()
    mw.hide()


def test_a_save_after_the_window_closed_redraws_without_the_focus(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """The editor saves its note again as it closes; Qt's focus can still be
    in the closed window, which Anki takes for another window in front."""
    mw, reviewer, redraws = _setup(monkeypatch)
    changes = types.SimpleNamespace(study_queues=False, note_text=True, card=True)
    editor = _editor()
    assert reviewer.op_executed(changes, None, focused=True)  # waits
    assert redraws == []
    editor.hide()
    assert not reviewer.op_executed(changes, None, focused=False)
    assert redraws == [RefreshNeeded.NOTE_TEXT]
    mw.hide()


def test_a_window_behind_the_review_screen_covers_nothing(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """An add-on's window shown at start-up (AnkiHub's login) can stay
    visible behind the main window."""
    mw, reviewer, redraws = _setup(monkeypatch)
    login = _editor()
    monkeypatch.setattr(reviewredraw.webengine, "front_window", lambda: mw)
    reviewer._refresh_needed = RefreshNeeded.NOTE_TEXT
    reviewer.refresh_if_needed()
    assert redraws == [RefreshNeeded.NOTE_TEXT]
    monkeypatch.setattr(reviewredraw.webengine, "front_window", lambda: login)
    reviewer._refresh_needed = RefreshNeeded.NOTE_TEXT
    reviewer.refresh_if_needed()
    assert redraws == [RefreshNeeded.NOTE_TEXT]  # waits
    login.hide()
    mw.hide()
