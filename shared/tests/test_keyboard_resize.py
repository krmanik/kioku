"""Android before 15: the keyboard's adjustResize shrinks Qt's available
geometry. Windows keep their size without the keyboard (kioku.windows._rest),
or their surfaces flashed black beside the editor (GitHub issue #4)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from aqt.qt import QApplication, QRect, QWidget, sip

from kioku import windows

app = QApplication.instance() or QApplication([])

REST = QRect(0, 0, 411, 842)


@pytest.fixture
def android(monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    monkeypatch.setattr(windows.sys, "platform", "android")
    monkeypatch.setattr(windows, "_rest", QRect(REST))
    screen = {"avail": QRect(REST)}
    monkeypatch.setattr(windows, "_screen_available", lambda: QRect(screen["avail"]))
    return screen


def test_keyboard_shrink_keeps_the_rest_geometry(android) -> None:  # type: ignore[no-untyped-def]
    android["avail"] = QRect(0, 0, 411, 529)  # the keyboard took the bottom
    assert windows._keyboard_shrunk(android["avail"])
    assert windows._available() == REST


def test_other_changes_are_followed(android) -> None:  # type: ignore[no-untyped-def]
    for avail in (QRect(0, 0, 842, 411), QRect(0, 20, 411, 500), QRect(0, 0, 411, 900)):
        android["avail"] = avail
        assert not windows._keyboard_shrunk(avail)
        assert windows._available() == avail


def test_fill_is_not_the_available_geometry(android) -> None:  # type: ignore[no-untyped-def]
    # Qt resizes maximized windows, and windows exactly as large as the
    # available geometry, along with it
    w = QWidget()
    w.show()
    windows._fill(w, REST)
    assert w.geometry() != REST
    assert w.geometry().adjusted(0, 0, 0, -1) == REST
    assert windows._overhang(w) == 1
    handle = w.windowHandle()
    assert handle is not None and not handle.windowStates() & windows.Qt.WindowState.WindowMaximized
    w.close()


@pytest.fixture
def ios_keyboard(monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    """iPhone 15 Pro Max: 430 x 932 points, keyboard 415 tall."""
    monkeypatch.setattr(windows.sys, "platform", "ios")
    monkeypatch.setattr(windows, "_screen_available", lambda: QRect(0, 0, 430, 932))
    frame = {"rect": (0.0, 517.0, 430.0, 415.0)}
    monkeypatch.setattr(windows, "_platform_keyboard", lambda: frame["rect"])
    return frame


def test_ios_window_contents_end_at_the_keyboard(ios_keyboard, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # the Add window's editor stayed under the keyboard and WebKit scrolled
    # the page, its toolbar off the top (TestFlight feedback): Qt's own
    # keyboard rectangle is empty while a page's field has the keyboard
    import aqt

    w = QWidget()
    w.setGeometry(0, 0, 430, 932)
    monkeypatch.setattr(aqt, "mw", QWidget(), raising=False)
    assert windows.keyboard_overlap(w) == 415
    assert windows._above_keyboard(QRect(0, 0, 430, 932)) == QRect(0, 0, 430, 517)
    ios_keyboard["rect"] = None  # hidden
    assert windows.keyboard_overlap(w) == 0
    ios_keyboard["rect"] = (0.0, 877.0, 430.0, 55.0)  # hardware keyboard's bar
    assert windows.keyboard_overlap(w) == 55
    ios_keyboard["rect"] = (40.0, 500.0, 320.0, 300.0)  # floating (iPad)
    assert windows.keyboard_overlap(w) == 0


def test_ios_main_window_keeps_webkits_handling(ios_keyboard, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt

    mw = QWidget()
    mw.setGeometry(0, 0, 430, 932)
    monkeypatch.setattr(aqt, "mw", mw, raising=False)
    assert windows.keyboard_overlap(mw) == 0


def _delete(*objects) -> None:  # type: ignore[no-untyped-def]
    """Now, not when Python exits: PyQt's clean-up then crashed at times."""
    for obj in objects:
        sip.delete(obj)


def test_iphone_title_bar_closes_the_keyboard(ios_keyboard, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # GitHub issue #46: WebKit's bar above the keyboard is hidden where the
    # title bar has a button that closes it, while the keyboard is open
    import aqt
    import kioku_platform
    from aqt.qt import QDialog, QMargins

    from kioku.webengine import QWebEngineView

    closed = []
    monkeypatch.setattr(aqt, "mw", QWidget(), raising=False)
    monkeypatch.setattr(windows, "_safe_area", lambda w: QMargins(0, 59, 0, 34))
    monkeypatch.setattr(kioku_platform, "keyboard_closer", lambda: lambda: closed.append(1), raising=False)
    ios_keyboard["rect"] = None
    manager = windows.WindowManager(app)
    w = QDialog()
    view = QWebEngineView(w)
    try:
        assert view.page()._on_form_bar()  # no title bar yet
        w.setGeometry(0, 0, 430, 932)
        w.show()
        app.processEvents()
        bar = manager._bar(w)
        assert bar is not None and bar.keyboard_button is None
        assert not view.page()._on_form_bar()
        ios_keyboard["rect"] = (0.0, 585.0, 430.0, 347.0)
        manager._keyboard_changed()
        app.processEvents()
        button = bar.keyboard_button
        assert button is not None and button.isVisible()
        assert bar.rect().contains(button.mapTo(bar, button.rect().bottomRight()))
        button.click()
        assert closed == [1]
        ios_keyboard["rect"] = None
        manager._keyboard_changed()
        assert button.isHidden()
        ios_keyboard["rect"] = (0.0, 585.0, 430.0, 347.0)
        manager._keyboard_changed()
        assert not button.isHidden()
        # an add-on's window without the title bar keeps WebKit's bar
        w.setProperty(windows.HIDE_TITLE_BAR, True)
        app.processEvents()
        assert view.page()._on_form_bar()
    finally:
        app.removeEventFilter(manager)
        w.close()
        _delete(w, manager)


def test_title_keeps_its_start(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # Browse's title beside the Sidebar and keyboard buttons
    w = QWidget()
    w.setWindowTitle("Browse (1 of 1000 cards selected)")
    bar = windows.TitleBar(w)
    sidebar = bar.add_action("Sidebar", lambda: None)
    try:
        for width, whole in ((900, True), (300, False), (900, True)):
            w.resize(width, 400)
            w.show()
            bar.place(windows.QMargins())
            app.processEvents()
            title = bar._title.text()
            assert title.startswith("Browse") if whole else title.endswith("…")
            assert (title == w.windowTitle()) is whole
            assert sidebar.width() >= sidebar.sizeHint().width()
    finally:
        w.close()
        _delete(w)


def test_ipad_title_bar_has_no_keyboard_button(ios_keyboard, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import aqt
    import kioku_platform
    from aqt.qt import QDialog, QMargins

    monkeypatch.setattr(aqt, "mw", QWidget(), raising=False)
    monkeypatch.setattr(windows, "_safe_area", lambda w: QMargins())
    monkeypatch.setattr(kioku_platform, "keyboard_closer", lambda: None, raising=False)
    manager = windows.WindowManager(app)
    w = QDialog()
    try:
        w.setGeometry(0, 0, 430, 932)
        w.show()
        app.processEvents()
        manager._keyboard_changed()
        assert manager._bar(w).keyboard_button is None
        assert not windows.closes_keyboard(w)
    finally:
        app.removeEventFilter(manager)
        w.close()
        _delete(w, manager)


def test_ios_keyboard_doesnt_grow_a_window_past_the_screen(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    # TestFlight (iPad landscape): after a field of the filtered deck
    # dialog had the keyboard, the dialog's buttons were gone. Its layout
    # made the window's minimum height its contents plus the margins, the
    # keyboard's included, which is more than a landscape iPad's height:
    # Qt grew the window past the screen's bottom and it stayed that tall.
    # The keyboard's margin now leaves the contents their minimum height.
    import aqt
    from aqt.qt import QDialog, QDialogButtonBox, QMargins, QVBoxLayout

    screen = QRect(0, 0, 1194, 834)  # iPad Pro 11-inch, landscape
    frame = {"rect": None}
    monkeypatch.setattr(windows.sys, "platform", "ios")
    monkeypatch.setattr(windows, "_available", lambda: QRect(screen))
    monkeypatch.setattr(windows, "_screen_available", lambda: QRect(screen))
    monkeypatch.setattr(windows, "_safe_area", lambda w: QMargins(0, 24, 0, 20))
    monkeypatch.setattr(windows, "_platform_keyboard", lambda: frame["rect"])
    monkeypatch.setattr(aqt, "mw", QWidget(), raising=False)
    manager = windows.WindowManager(app)
    try:
        w = QDialog()
        layout = QVBoxLayout(w)
        parts = []
        for _ in range(5):
            part = QWidget()
            part.setMinimumHeight(120)
            layout.addWidget(part)
            parts.append(part)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, w)
        layout.addWidget(buttons)
        w.show()
        app.processEvents()
        assert w.size() == screen.size()
        frame["rect"] = (0.0, 480.0, 1194.0, 354.0)  # the keyboard opens
        manager._keyboard_changed()
        app.processEvents()
        assert w.height() <= screen.height()
        assert all(part.height() >= 120 for part in parts)  # not squeezed
        assert w.contentsMargins().bottom() > 20  # above the keyboard as far as they can
        frame["rect"] = None  # and closes
        manager._keyboard_changed()
        app.processEvents()
        assert w.size() == screen.size()
        assert buttons.geometry().bottom() < screen.height()
    finally:
        app.removeEventFilter(manager)
        for top in QApplication.topLevelWidgets():
            top.close()
        manager.deleteLater()


def test_negative_numbers_get_a_keyboard_with_minus() -> None:
    # Qt asks for a digits-only keyboard for every QSpinBox (Custom Study's
    # new card limit takes negative numbers, TestFlight feedback)
    from aqt.qt import QLineEdit, QSpinBox, Qt, QVBoxLayout

    H = Qt.InputMethodHint
    manager = windows.WindowManager(app)
    w = QWidget()
    try:
        layout = QVBoxLayout(w)
        other, spin = QLineEdit(), QSpinBox()
        layout.addWidget(other)
        layout.addWidget(spin)
        w.show()
        w.activateWindow()
        app.processEvents()

        def focused_hints(minimum: int):  # type: ignore[no-untyped-def]
            other.setFocus()
            spin.setMinimum(minimum)
            spin.setFocus()
            app.processEvents()
            assert spin.hasFocus()
            return spin.inputMethodHints()

        assert focused_hints(0) == H.ImhDigitsOnly
        assert focused_hints(-9999) == H.ImhFormattedNumbersOnly
        assert focused_hints(1) == H.ImhDigitsOnly
        # an add-on's own choice stays
        spin.setInputMethodHints(H.ImhPreferNumbers)
        assert focused_hints(-1) == H.ImhPreferNumbers
        assert focused_hints(1) == H.ImhPreferNumbers
    finally:
        app.removeEventFilter(manager)
        w.close()
        manager.deleteLater()


def test_no_webkit_call_that_ends_the_app() -> None:
    # WebKit ends the app (RELEASE_ASSERT) when these are called while it uses
    # asynchronous text interactions, on iOS 18 to 26.2 (0.2.15 crashed there
    # when a field of the Add window was tapped)
    import re
    from pathlib import Path

    folder = Path(__file__).parents[2] / "ios" / "python" / "kioku_platform"
    sources = {p.name: p.read_text() for p in folder.glob("*.py")}
    assert "formbar.py" in sources
    for name, text in sources.items():
        assert not re.search(r"""["']textInputTraits["']|\.textInputTraits\b""", text), name
