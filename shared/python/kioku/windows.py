"""Phone-friendly top-level windows.

iOS has no window manager: a QDialog or the browser's QMainWindow appears
at its desktop size with no title bar, so it can be wider than the screen
and has no way to close it. Every top-level window except the main window
and popups is therefore made to fill the screen and given a title bar with a
Close button. Message boxes and small dialogs (a login, a text prompt) keep
their own buttons and are shown as a bordered card in the middle of the
screen, as tall as their content.

Add-ons can opt a window out of parts of this (GitHub issue #32), with
properties set on the window, before or after it is shown:

- ``kioku_hide_titlebar``: no title bar. The add-on gives its own way back.
- ``kioku_edge_to_edge``: the window's contents reach the screen's edges,
  under the status bar, the home indicator or gesture bar and, in
  landscape, the notch. The add-on pads them itself: by ``safe_area(w)``,
  or in its web views by the CSS properties ``--kioku-safe-top``,
  ``-right``, ``-bottom`` and ``-left`` (which follow a rotation). With
  the title bar shown, the top stays below it.
"""

from __future__ import annotations

import sys
from typing import Any

from PyQt6 import sip
from PyQt6.QtCore import QEvent, QMargins, QObject, QPointF, QRect, QRectF, QSignalBlocker, QSize, Qt, QTimer
from PyQt6.QtGui import QGuiApplication, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QAbstractScrollArea,
    QBoxLayout,
    QAbstractSpinBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QTabBar,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from kioku import touchscroll

BAR_HEIGHT = 44
BAR_PROPERTY = "kiokuTitleBar"
BORDER_PROPERTY = "kiokuPopupBorder"
# gap between a card-style window and the screen edges
CARD_MARGIN = 8
WINDOW_TYPES = (Qt.WindowType.Window, Qt.WindowType.Dialog, Qt.WindowType.Sheet)
# set by add-ons (see above)
HIDE_TITLE_BAR = "kioku_hide_titlebar"
EDGE_TO_EDGE = "kioku_edge_to_edge"
OPTIONS = (HIDE_TITLE_BAR, EDGE_TO_EDGE)
# a window that fills the screen: its own contents margins
OWN_MARGINS = "kiokuMargins"
SAFE_AREA_SCRIPT = "kioku-safe-area"
SAFE_AREA_HOOKED = "kiokuSafeAreaHooked"
SIDES = ("top", "right", "bottom", "left")
# a number field _number_keyboard gave a keyboard with a minus key
SIGNED_KEYBOARD = "kiokuSignedKeyboard"


class KeyboardButton(QPushButton):
    """Closes the on-screen keyboard: a keyboard with an arrow under it, as
    on the key iPad keyboards have for this."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFlat(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedSize(BAR_HEIGHT, BAR_HEIGHT - 8)
        self.setAccessibleName("Hide keyboard")

    def paintEvent(self, evt: Any) -> None:
        super().paintEvent(evt)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = self.palette().buttonText().color()
        p.setPen(QPen(color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.translate(self.width() / 2, self.height() / 2)
        p.drawRoundedRect(QRectF(-12, -10, 24, 14), 2.5, 2.5)
        for y in (-6.5, -3):
            for x in (-7.5, -2.5, 2.5, 7.5):
                p.drawPoint(QPointF(x, y))
        p.drawLine(QPointF(-5, 0.8), QPointF(5, 0.8))
        p.drawPolyline(QPolygonF([QPointF(-4, 7.5), QPointF(0, 10.5), QPointF(4, 7.5)]))


class TitleLabel(QLabel):
    """The window's title, its end cut off with an ellipsis where the bar's
    buttons leave too little room for it (a QLabel cuts both ends)."""

    _full = ""

    def set_title(self, text: str) -> None:
        self._full = text
        self._elide()

    def resizeEvent(self, evt: Any) -> None:
        super().resizeEvent(evt)
        self._elide()

    def _elide(self) -> None:
        width = self.contentsRect().width()
        self.setText(self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight, width))


class TitleBar(QWidget):
    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setObjectName(BAR_PROPERTY)
        self.setAutoFillBackground(True)
        self._window = window

        close = QPushButton("‹ " + _back_label(), self)
        close.setFlat(True)
        close.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(lambda: _back(window))
        font = close.font()
        font.setBold(True)
        close.setFont(font)

        self._title = TitleLabel(self)
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        font = self._title.font()
        font.setBold(True)
        self._title.setFont(font)

        # right side: optional action button, else a spacer that keeps the
        # title centred
        self._right = QWidget(self)
        self._side = close.sizeHint().width()
        self._right.setFixedWidth(self._side)
        QHBoxLayout(self._right).setContentsMargins(0, 0, 0, 0)
        self.keyboard_button: KeyboardButton | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.addWidget(close)
        layout.addWidget(self._title, 1)
        layout.addWidget(self._right)
        self.update_title()

    def add_action(self, text: str, callback: Any) -> QPushButton:
        button = QPushButton(text, self._right)
        button.setFlat(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(callback)
        self._right.layout().addWidget(button)
        button.show()  # a layout leaves hidden widgets out of its size
        self._fit_right()
        return button

    def _fit_right(self) -> None:
        layout = self._right.layout()
        layout.invalidate()
        self._right.setFixedWidth(max(self._side, layout.sizeHint().width()))

    def show_keyboard_button(self, shown: bool) -> None:
        """The button that closes the on-screen keyboard, while it is open."""
        button = self.keyboard_button
        if button is None:
            if not shown:
                return
            button = self.keyboard_button = KeyboardButton(self._right)
            button.clicked.connect(lambda: _keyboard_closer()())
            self._right.layout().addWidget(button, 0, Qt.AlignmentFlag.AlignRight)
        if button.isHidden() == shown:
            button.setVisible(shown)
            self._fit_right()

    def update_title(self) -> None:
        self._title.set_title(self._window.windowTitle())

    def place(self, safe: QMargins) -> None:
        # in landscape, Back and the title keep clear of the notch
        self.layout().setContentsMargins(8 + safe.left(), 0, 8 + safe.right(), 0)
        self.setGeometry(0, safe.top(), self._window.width(), BAR_HEIGHT)
        self.raise_()

    def paintEvent(self, evt: Any) -> None:
        super().paintEvent(evt)
        p = QPainter(self)
        p.setPen(self.palette().mid().color())
        p.drawLine(0, self.height() - 1, self.width(), self.height() - 1)


class PopupBorder(QWidget):
    """A thin frame around a card-style window, which has no window frame of
    its own and would blend into the screen behind it."""

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setObjectName(BORDER_PROPERTY)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.place()
        self.show()

    def place(self) -> None:
        self.setGeometry(self.parentWidget().rect())
        self.raise_()

    def paintEvent(self, evt: Any) -> None:
        p = QPainter(self)
        p.setPen(self.palette().mid().color())
        p.drawRect(self.rect().adjusted(0, 0, -1, -1))


def _back_label() -> str:
    try:
        from aqt.utils import tr

        return tr.actions_back()
    except Exception:
        return "Back"


def _safe_area(w: QWidget) -> QMargins:
    handle = w.windowHandle()
    if handle is not None and hasattr(handle, "safeAreaMargins"):
        return handle.safeAreaMargins()
    import aqt

    # the main window fills the screen and has no margins of its own
    rect, inner = aqt.mw.rect(), aqt.mw.contentsRect()
    return QMargins(
        inner.left(),
        inner.top(),
        rect.right() - inner.right(),
        rect.bottom() - inner.bottom(),
    )


def _fit_children(w: QWidget, avail: QRect) -> None:
    """Desktop dialogs are laid out for a wide screen: children pinned to a
    minimum size, combo boxes as wide as their longest entry, long one-line
    labels. Relax those so the window fits the phone."""
    narrow = avail.width()
    for child in [w] + w.findChildren(QWidget):
        if child.minimumWidth() > narrow:
            child.setMinimumWidth(0)
        if child.minimumHeight() > avail.height():
            child.setMinimumHeight(0)
        if isinstance(child, QTabWidget):
            _fit_tabs(child, narrow)
        if isinstance(child, QComboBox):
            child.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            child.setMinimumContentsLength(8)
        elif (
            isinstance(child, QDialogButtonBox)
            and child.orientation() == Qt.Orientation.Horizontal
            and child.sizeHint().width() > narrow - 32
        ):
            # a row of long labels ("Download from AnkiWeb") would be clipped
            child.setOrientation(Qt.Orientation.Vertical)
            # Qt makes a vertical box expand vertically: in the card preview
            # it took the space under the web view, which kept its 300 px
            # size hint and cut off the answer (an image occlusion card's
            # Back Extra and Toggle Masks under the picture)
            child.setSizePolicy(child.sizePolicy().horizontalPolicy(), QSizePolicy.Policy.Fixed)
        elif (
            isinstance(child, QLabel)
            and not child.wordWrap()
            and child.pixmap().isNull()
            and child.sizeHint().width() > narrow * 0.6
        ):
            child.setWordWrap(True)
    _scroll_tall_dialog(w, avail)
    layout = w.layout()
    if layout is not None and layout.totalMinimumSize().width() > narrow:
        # still too wide: let the window be narrower than its layout wants
        layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)


TAB_STRIP = "kiokuTabStrip"


class TabStrip(QScrollArea):
    """A copy of a tab widget's tabs in a strip that scrolls sideways with a
    swipe. Qt's own tab bar scrolls only with two small arrow buttons, and
    can't be put in a scroll area: the tab widget places it itself."""

    def __init__(self, tabs: QTabWidget) -> None:
        super().__init__(tabs.parentWidget())
        self.setObjectName(TAB_STRIP)
        self._tabs = tabs
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        bar = self._bar = QTabBar()
        bar.setUsesScrollButtons(False)
        bar.setExpanding(False)
        bar.setElideMode(Qt.TextElideMode.ElideNone)
        bar.setDocumentMode(tabs.documentMode())
        self.setWidget(bar)
        # a drag scrolls; a tap still reaches the tab under it
        touchscroll.scroll_page(self)
        bar.currentChanged.connect(self._bar_changed)
        tabs.currentChanged.connect(self._tabs_changed)

    def update_tabs(self) -> None:
        tabs, bar = self._tabs, self._bar
        bar.blockSignals(True)
        while bar.count():
            bar.removeTab(0)
        for i in range(tabs.count()):
            bar.addTab(tabs.tabIcon(i), tabs.tabText(i))
            bar.setTabVisible(i, tabs.isTabVisible(i))
        bar.setCurrentIndex(tabs.currentIndex())
        bar.blockSignals(False)
        bar.setFixedSize(bar.sizeHint())
        self.setFixedHeight(bar.height())
        self._show_current()

    def _bar_changed(self, index: int) -> None:
        self._tabs.setCurrentIndex(index)
        self._show_current()

    def _tabs_changed(self, index: int) -> None:
        if self._bar.currentIndex() != index:
            self._bar.setCurrentIndex(index)

    def _show_current(self) -> None:
        rect = self._bar.tabRect(self._bar.currentIndex())
        if rect.isValid():
            self.ensureVisible(rect.center().x(), rect.center().y(), rect.width() // 2 + 24, 0)


def _fit_tabs(tabs: QTabWidget, narrow: int) -> None:
    """Tabs wider than the screen (Preferences has eight) get a strip that
    scrolls with a swipe in place of Qt's tab bar; Qt's again when they fit
    (landscape)."""
    parent = tabs.parentWidget()
    if parent is None:
        return
    strip = next(
        (
            c
            for c in parent.findChildren(
                TabStrip, TAB_STRIP, Qt.FindChildOption.FindDirectChildrenOnly
            )
            if c._tabs is tabs
        ),
        None,
    )
    _scroll_pages(tabs)
    fits = tabs.tabBar().sizeHint().width() <= narrow - 2 * CARD_MARGIN
    if strip is None:
        box = parent.layout()
        if fits or not isinstance(box, QBoxLayout) or box.indexOf(tabs) < 0:
            return
        strip = TabStrip(tabs)
        box.insertWidget(box.indexOf(tabs), strip)
    tabs.tabBar().setVisible(fits)
    strip.setVisible(not fits)
    strip.update_tabs()


SCROLL_PAGE = "kiokuScrollPage"


def _scroll_pages(tabs: QTabWidget) -> None:
    """Tab pages are laid out for a desktop's height: on a phone in
    landscape, or with a larger user interface size, Qt squeezed their
    rows on top of each other. Each page scrolls instead, with a drag (also
    sideways, if a page can't get as narrow as the screen)."""
    current = tabs.currentIndex()
    blocker = QSignalBlocker(tabs)
    for i in range(tabs.count()):
        page = tabs.widget(i)
        if isinstance(page, QAbstractScrollArea) or page.objectName() == SCROLL_PAGE:
            continue
        scroll = _scroll_area()
        icon, text, visible = tabs.tabIcon(i), tabs.tabText(i), tabs.isTabVisible(i)
        tabs.removeTab(i)
        scroll.setWidget(page)
        tabs.insertTab(i, scroll, icon, text)
        tabs.setTabVisible(i, visible)
    tabs.setCurrentIndex(current)
    del blocker


def _scroll_area() -> QScrollArea:
    scroll = QScrollArea()
    scroll.setObjectName(SCROLL_PAGE)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    for policy in (scroll.setHorizontalScrollBarPolicy, scroll.setVerticalScrollBarPolicy):
        policy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    touchscroll.scroll_page(scroll)
    return scroll


def _show_focus(w: QWidget) -> None:
    """The keyboard took room: scroll the page to the field it types in."""
    if sip.isdeleted(w):
        return
    field = w.focusWidget()
    for area in w.findChildren(QScrollArea, SCROLL_PAGE):
        if field is not None and area.isAncestorOf(field):
            area.ensureWidgetVisible(field)


class _TallContents(QWidget):
    """Scrolls up and down only: as narrow as the screen, like the windows
    _fit_children leaves without a size constraint."""

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())


def _scroll_tall_dialog(w: QWidget, avail: QRect) -> None:
    """A dialog whose contents need more height than the screen has (the
    filtered deck dialog on a landscape iPad, more of them on a landscape
    phone): Qt made its window that tall, its buttons past the screen's
    bottom. The contents above the buttons scroll instead."""
    layout = w.layout()
    if (
        not isinstance(w, QDialog)
        or isinstance(w, QMessageBox)
        or not isinstance(layout, QVBoxLayout)
        or w.findChild(QScrollArea, SCROLL_PAGE, Qt.FindChildOption.FindDirectChildrenOnly)
        # a page's native view isn't clipped by the scroll area
        or any(_is_web_view(c) for c in w.findChildren(QWidget))
    ):
        return
    safe = _safe_area(w)
    room = avail.height() - safe.top() - safe.bottom() - BAR_HEIGHT
    if layout.minimumSize().height() <= room:
        return
    buttons = next(
        (
            i
            for i in range(layout.count())
            if isinstance(layout.itemAt(i).widget(), QDialogButtonBox)
        ),
        -1,
    )
    if buttons < 1:
        return
    page = _TallContents()
    box = QVBoxLayout(page)
    box.setContentsMargins(0, 0, 0, 0)
    box.setSpacing(layout.spacing())
    for _ in range(buttons):
        stretch = layout.stretch(0)
        item = layout.takeAt(0)
        if item.widget() is not None:
            box.addWidget(item.widget(), stretch, item.alignment())
        elif item.layout() is not None:
            inner = item.layout()
            inner.setParent(None)
            box.addLayout(inner, stretch)
        else:
            box.addItem(item)
    scroll = _scroll_area()
    scroll.setWidget(page)
    layout.insertWidget(0, scroll, 1)


def _is_small_dialog(w: QWidget, avail: QRect) -> bool:
    """A dialog with its own buttons and little content (the AnkiWeb login,
    a rename prompt). Filling the screen spreads it out: its text at the
    top, its buttons at the bottom. Lists, text areas and web pages make
    use of the space, so dialogs with those still fill the screen."""
    if sip.isdeleted(w) or not isinstance(w, QDialog) or w.findChild(QDialogButtonBox) is None:
        return False
    for child in w.findChildren(QWidget):
        if (isinstance(child, QAbstractScrollArea) and not isinstance(child, TabStrip)) or any(
            c.__name__ == "QWebEngineView" for c in type(child).__mro__
        ):
            return False
    return _card_size(w, avail).height() <= avail.height() * 0.7


def _add_cancel(w: QWidget) -> None:
    """Anki's progress window has no buttons (on the desktop, its window's
    close button cancels a sync or Check Media), so it filled the screen and
    flashed on every sync. With a Cancel button it is a small card."""
    layout = w.layout()
    if layout is None:
        return
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, w)
    buttons.rejected.connect(w.close)
    layout.addWidget(buttons)


def _card_size(w: QWidget, avail: QRect) -> QSize:
    width = min(avail.width() - 2 * CARD_MARGIN, max(w.sizeHint().width(), 480))
    layout = w.layout()
    height = -1
    if layout is not None and layout.hasHeightForWidth():
        height = layout.totalHeightForWidth(width)
    if height <= 0:
        height = w.sizeHint().height()
    return QSize(width, min(height, avail.height() - 2 * CARD_MARGIN))


# Android 9 and 10: the activity's adjustResize shrinks Qt's available
# geometry to the part above the on-screen keyboard while it is open (Android
# 11 to 14 use adjustPan, KiokuActivity.onWindowAttributesChanged; Android 15
# draws edge to edge: both leave it alone). Following it resized the
# windows, and a window's Android surface shows black until Qt draws its next
# frame: the Add and Edit windows flashed black beside their editor (whose
# web view Android draws itself) each time the keyboard opened or closed
# (GitHub issue #4). Windows keep the size they have without the keyboard
# (_rest); keyboard_overlap keeps their contents above it, as on Android 15.
_rest: QRect | None = None


def _screen_available() -> QRect:
    screen = QGuiApplication.primaryScreen()
    return screen.availableGeometry() if screen is not None else QRect(0, 0, 400, 800)


def _keyboard_shrunk(avail: QRect) -> bool:
    """Whether avail is _rest with its bottom cut off, as the keyboard does."""
    rest = _rest
    return (
        sys.platform == "android"
        and rest is not None
        and avail.topLeft() == rest.topLeft()
        and avail.width() == rest.width()
        and avail.height() < rest.height()
    )


def _keyboard_visible() -> bool:
    im = QGuiApplication.inputMethod()
    return im is not None and im.isVisible()


def _available() -> QRect:
    avail = _screen_available()
    if _rest is not None and _keyboard_shrunk(avail):
        return QRect(_rest)
    return avail


def _platform_keyboard() -> tuple[float, float, float, float] | None:
    import kioku_platform

    frame = getattr(kioku_platform, "keyboard_frame", None)
    return frame() if frame is not None else None


def _keyboard_closer() -> Any:
    """What closes the on-screen keyboard; None where the keyboard has a
    key or gesture for it (all but the iPhone)."""
    import kioku_platform

    closer = getattr(kioku_platform, "keyboard_closer", None)
    return closer() if closer is not None else None


def closes_keyboard(w: QWidget) -> bool:
    """Whether the window's title bar has a button for that."""
    bar = WindowManager._bar(w)
    return bar is not None and not bar.isHidden() and _keyboard_closer() is not None


def _keyboard_rect() -> QRectF | None:
    """The on-screen keyboard in screen coordinates, None while hidden. On
    iOS from UIKit (kioku_platform.keyboard_frame): Qt's rectangle stays
    empty while a page's field has the keyboard."""
    if sys.platform == "ios":
        frame = _platform_keyboard()
        return QRectF(*frame) if frame is not None else None
    im = QGuiApplication.inputMethod()
    kbd = im.keyboardRectangle() if im is not None and im.isVisible() else None
    if kbd is None or kbd.isEmpty():
        return None
    screen = QGuiApplication.primaryScreen()
    if sys.platform == "android" and screen is not None:
        # Android reports it in device pixels
        ratio = screen.devicePixelRatio()
        kbd = QRectF(kbd.topLeft() / ratio, kbd.size() / ratio)
    return kbd


def _above_keyboard(avail: QRect) -> QRect:
    """The part of the screen the on-screen keyboard leaves free."""
    kbd = _keyboard_rect()
    if kbd is None or kbd.isEmpty():
        return avail
    top = int(kbd.top())
    # a floating keyboard covers only part of the width; leave cards alone
    if kbd.width() >= avail.width() * 0.9 and avail.top() < top < avail.bottom():
        return QRect(avail.x(), avail.y(), avail.width(), top - avail.y())
    return avail


def keyboard_overlap(w: QWidget) -> int:
    """How much of the window the on-screen keyboard covers. Qt on Android
    puts it into the window's safe area only for a moment (its insets come
    from the activity's adjustResize, then go back), so the Add window's
    buttons and tags ended up under the keyboard, after being laid out
    above it and back.

    iOS: the Add, Edit and Browse windows' editor stayed under the keyboard,
    and WebKit scrolled the whole page to show the caret, the editor's
    toolbar off the top with it (TestFlight feedback). With the window's
    contents above the keyboard, only the fields scroll. The main window
    keeps WebKit's own handling there (the reviewer's typing box)."""
    if sys.platform == "ios":
        import aqt

        if w is getattr(aqt, "mw", None):
            return 0
    elif sys.platform != "android":
        return 0
    avail = _available()
    free = _above_keyboard(avail)
    if free == avail:
        return 0
    return max(0, min(w.geometry().bottom(), avail.bottom()) - free.bottom())


def _keyboard_room(w: QWidget, margins: int) -> int:
    """How much of a window's bottom the keyboard's margin may take: what
    its contents leave above their minimum height. Qt makes a window's
    minimum height its layout's, margins included; with the whole keyboard
    as a margin that was more than a landscape iPad's height, and Qt grew
    the filtered deck dialog past the screen's bottom, its buttons with it.
    It stayed that tall after the keyboard closed (TestFlight). Contents
    that don't fit above the keyboard stay under it."""
    layout = w.layout()
    if layout is None:
        return 1 << 30
    height = min(w.height(), _available().height())
    return max(0, height - margins - layout.minimumSize().height())


def _overhang(w: QWidget) -> int:
    """The part of w below the available geometry (_fill's extra pixel)."""
    if sys.platform != "android":
        return 0
    return max(0, w.geometry().bottom() - _available().bottom())


def _fill(w: QWidget, avail: QRect) -> None:
    """Make w fill avail. On Android, Qt resizes a window along with the
    available geometry when it is maximized (Qt for Android maximizes every
    top-level window that isn't a dialog) or exactly as large
    (QPlatformScreen::resizeMaximizedWindows), so the keyboard's adjustResize
    still resized it (see _rest): the window is made normal and one pixel
    taller, which is under the navigation bar or off the screen (_overhang
    keeps the contents above it)."""
    if sys.platform != "android":
        w.setGeometry(avail)
        return
    handle = w.windowHandle()
    if handle is not None and handle.windowStates() & Qt.WindowState.WindowMaximized:
        handle.setWindowStates(Qt.WindowState.WindowNoState)
    w.setGeometry(avail.adjusted(0, 0, 0, 1))


def _fill_main() -> None:
    """Android: the main window keeps its size while the keyboard is open,
    as the other windows do (_rest). Qt for Android maximizes it, so the
    keyboard's adjustResize resized it, and Android then showed its new
    surface above the window in front for a few frames: the Add and Edit
    windows flashed the main window's menu bar and black, with only their
    editor left (GitHub issue #4, Android before 15). Its pages see the
    keyboard's insets themselves (KiokuBridge keyboardInsets), as on
    Android 15, where the keyboard never resized windows."""
    import aqt

    mw = getattr(aqt, "mw", None)
    if sys.platform != "android" or mw is None or sip.isdeleted(mw) or not mw.isVisible():
        return
    if mw.isFullScreen():
        return
    _fill(mw, _available())


def _message_box_limit(screen: int) -> int:
    """The widest QMessageBox makes itself on a screen this wide
    (QMessageBoxPrivate::updateSize)."""
    return screen if screen <= 1024 else min(screen - 480, 1000)


def _center(w: QWidget, size: QSize, avail: QRect) -> None:
    area = _above_keyboard(avail)
    y = area.y() + (area.height() - size.height()) // 2
    w.setGeometry(
        avail.x() + (avail.width() - size.width()) // 2,
        max(avail.y() + CARD_MARGIN, y) if size.height() <= area.height() else area.bottom() - size.height(),
        size.width(),
        size.height(),
    )


def _option(w: QWidget, name: str) -> bool:
    return bool(w.property(name))


_web_view_types: dict[type, bool] = {}


def _is_web_view(w: QObject) -> bool:
    kind = type(w)
    known = _web_view_types.get(kind)
    if known is None:
        known = _web_view_types[kind] = any(c.__name__ == "QWebEngineView" for c in kind.__mro__)
    return known


def safe_area(w: QWidget) -> QMargins:
    """For add-ons: how far the contents of window w must keep from its
    edges to stay clear of the status bar, the notch and the home indicator
    or gesture bar. Kioku keeps a window out of these itself (all 0) unless
    it is edge to edge (kioku_edge_to_edge); its top is 0 then too while it
    has a title bar. Changes with a rotation: read it again when the window
    is resized."""
    own = w.property(OWN_MARGINS)
    if not _option(w, EDGE_TO_EDGE):
        return QMargins()
    if own is None:
        # not shown yet: it will fill the screen, as the main window does
        return _expected_safe_area(w)
    safe = _safe_area(w)
    current = w.contentsMargins()
    kept = (
        current.left() - own[0],
        current.top() - own[1],
        current.right() - own[2],
        current.bottom() - own[3] - _overhang(w),
    )
    return QMargins(
        max(0, safe.left() - kept[0]),
        max(0, safe.top() - kept[1]),
        max(0, safe.right() - kept[2]),
        # Android: the window's extra pixel below the screen counts as
        # safe area, and its margin is in place already (_overhang)
        max(0, safe.bottom() - _overhang(w) - kept[3]),
    )


def _expected_safe_area(w: QWidget) -> QMargins:
    import aqt

    mw = getattr(aqt, "mw", None)
    handle = mw.windowHandle() if mw is not None and not sip.isdeleted(mw) else None
    if handle is None or not hasattr(handle, "safeAreaMargins"):
        return QMargins()
    safe = QMargins(handle.safeAreaMargins())
    if not _option(w, HIDE_TITLE_BAR):
        safe.setTop(0)
    return safe


def _safe_area_js(m: QMargins) -> str:
    values = {"top": m.top(), "right": m.right(), "bottom": m.bottom(), "left": m.left()}
    props = "".join(f"s.setProperty('--kioku-safe-{side}','{values[side]}px');" for side in SIDES)
    # at document creation <html> may not exist yet, and its style
    # attribute from the markup would replace the properties: set them
    # again once it is parsed
    return (
        "(function(){function f(){var e=document.documentElement;if(!e)return;"
        f"var s=e.style;{props}}}f();"
        "document.addEventListener('DOMContentLoaded',f,{once:true});})();"
    )


def _publish_safe_area(w: QWidget, view: QWidget | None = None) -> None:
    """Give the web views of edge-to-edge window w its safe_area as CSS
    properties on <html>, also for pages they load later."""
    js = _safe_area_js(safe_area(w))
    w.setProperty(SAFE_AREA_HOOKED, True)
    views = [view] if view is not None else [c for c in w.findChildren(QWidget) if _is_web_view(c)]
    for v in views:
        if sip.isdeleted(v) or v.property(SAFE_AREA_SCRIPT) == js:
            continue
        v.setProperty(SAFE_AREA_SCRIPT, js)
        try:
            from PyQt6.QtWebEngineCore import QWebEngineScript

            page = v.page()
            scripts = page.scripts()
            for old in scripts.find(SAFE_AREA_SCRIPT):
                scripts.remove(old)
            script = QWebEngineScript()
            script.setName(SAFE_AREA_SCRIPT)
            script.setSourceCode(js)
            script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
            script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
            script.setRunsOnSubFrames(False)
            scripts.insert(script)
            page.runJavaScript(js)
            if not v.property(SAFE_AREA_HOOKED):
                # a page already loading misses both: user scripts apply
                # from the next load on, and it replaces the document
                v.setProperty(SAFE_AREA_HOOKED, True)
                page.loadFinished.connect(
                    lambda _ok, v=v: None
                    if sip.isdeleted(v)
                    else v.page().runJavaScript(v.property(SAFE_AREA_SCRIPT))
                )
        except Exception:
            import logging

            logging.getLogger("kioku.windows").exception("safe area for %r", v)


class WindowManager(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__(app)
        app.installEventFilter(self)
        global _rest
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            _rest = screen.availableGeometry()
            screen.availableGeometryChanged.connect(self._available_changed)
        # a shrink that no keyboard explains (split screen) is followed
        # after this long; the keyboard reports itself well before
        self._confirm = QTimer(self)
        self._confirm.setSingleShot(True)
        self._confirm.setInterval(1000)
        self._confirm.timeout.connect(self._confirm_shrink)
        im = QGuiApplication.inputMethod()
        if im is not None:
            # keep cards with a text field (the AnkiWeb login) above it, and
            # windows' contents (the Add window's buttons)
            for changed in (im.keyboardRectangleChanged, im.visibleChanged):
                changed.connect(self._recenter_cards)
                changed.connect(self._relayout_windows)
        if sys.platform == "ios":
            import kioku_platform

            watch = getattr(kioku_platform, "watch_keyboard", None)
            if watch is not None:
                watch(self._keyboard_changed)

    def eventFilter(self, obj: QObject | None, evt: QEvent | None) -> bool:
        if evt is None or not isinstance(obj, QWidget):
            return False
        kind = evt.type()
        if kind == QEvent.Type.Show and isinstance(obj, QAbstractItemView):
            touchscroll.adopt(obj)
        if kind == QEvent.Type.FocusIn and isinstance(obj, QSpinBox):
            _number_keyboard(obj)
        if kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            if evt.key() == Qt.Key.Key_Back:  # type: ignore[attr-defined]
                # Android's Back: unhandled, it finishes the activity and
                # quits Anki
                if kind == QEvent.Type.KeyRelease:
                    _go_back()
                return True
            return False
        if kind == QEvent.Type.Show and obj.isWindow():
            import aqt

            if self._manageable(obj):
                # before the window is first drawn: drawn at its desktop
                # size first, it then jumped to fill the screen (GitHub
                # issue #33). Again after its own show logic (e.g.
                # restoring geometry), which can follow this event.
                self._adopt(obj, early=True)
                QTimer.singleShot(0, lambda w=obj: self._adopt(w))
            elif obj is aqt.mw:
                # after loadProfile's raise_(): a message that came up while
                # the main window was hidden (a sync error while switching
                # profiles) was left under it, unseen but blocking every tap
                QTimer.singleShot(0, _raise_modal)
                QTimer.singleShot(0, _fill_main)
        elif kind == QEvent.Type.Resize and obj.isWindow():
            if obj.property(OWN_MARGINS) is not None:
                self._layout(obj)
            border = self._border(obj)
            if border is not None:
                border.place()
        elif kind == QEvent.Type.Show and _is_web_view(obj):
            # a web view an edge-to-edge window shows later
            window = obj.window()
            if window.property(OWN_MARGINS) is not None and (
                _option(window, EDGE_TO_EDGE) or window.property(SAFE_AREA_HOOKED)
            ):
                _publish_safe_area(window, obj)
        elif kind == QEvent.Type.WindowTitleChange:
            bar = self._bar(obj)
            if bar is not None:
                bar.update_title()
        elif kind == QEvent.Type.DynamicPropertyChange and obj.isWindow():
            name = bytes(evt.propertyName()).decode()  # type: ignore[attr-defined]
            if name in OPTIONS and obj.isVisible() and self._manageable(obj):
                self._adopt(obj)
            elif name in OPTIONS and self._manageable(obj) and (
                _option(obj, EDGE_TO_EDGE) or obj.property(SAFE_AREA_HOOKED)
            ):
                # before it is shown: a page it loads now has them from its
                # first paint
                _publish_safe_area(obj)
        return False

    def _manageable(self, w: QWidget) -> bool:
        import aqt

        if w is aqt.mw or isinstance(w, QMenu):
            return False
        return w.windowType() in WINDOW_TYPES

    @staticmethod
    def _bar(w: QWidget) -> TitleBar | None:
        bar = w.findChild(TitleBar, BAR_PROPERTY, Qt.FindChildOption.FindDirectChildrenOnly)
        return bar

    @staticmethod
    def _border(w: QWidget) -> PopupBorder | None:
        return w.findChild(PopupBorder, BORDER_PROPERTY, Qt.FindChildOption.FindDirectChildrenOnly)

    def _adopt(self, w: QWidget, early: bool = False) -> None:
        """Fit w to the screen. early: from its Show event, before Qt draws
        it; only for windows that fill the screen (message boxes and cards
        are sized by their contents, which they compute when shown)."""
        if sip.isdeleted(w) or not w.isVisible():
            return
        avail = _available()
        opted = any(_option(w, name) for name in OPTIONS)
        if early and w.property(OWN_MARGINS) is None and (
            isinstance(w, QMessageBox) or (not opted and _is_small_dialog(w, avail))
        ):
            return
        _fit_children(w, avail)
        if isinstance(w, QMessageBox):
            self._fit_message_box(w, avail)
            self._add_border(w)
            return
        if type(w).__name__ == "ProgressDialog" and w.findChild(QDialogButtonBox) is None:
            _add_cancel(w)
        if w.property(OWN_MARGINS) is None and not opted and _is_small_dialog(w, avail):
            w.setMinimumSize(0, 0)
            _center(w, _card_size(w, avail), avail)
            self._add_border(w)
            return
        if w.property(OWN_MARGINS) is None:
            # we add the safe area ourselves (Qt would merge it with our
            # margins by taking the larger, hiding the title bar)
            w.setAttribute(Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)
            # remember the window's own margins; ours are added on top
            m = w.contentsMargins()
            w.setProperty(OWN_MARGINS, (m.left(), m.top(), m.right(), m.bottom()))
            handle = w.windowHandle()
            if handle is not None and hasattr(handle, "safeAreaMarginsChanged"):
                # a rotation can change the safe area after the resize
                handle.safeAreaMarginsChanged.connect(lambda _m, w=w: self._layout_later(w))
        if self._bar(w) is None and not _option(w, HIDE_TITLE_BAR):
            bar = TitleBar(w)
            bar.show()
            adapt = ADAPTERS.get(type(w).__name__)
            if adapt is not None:
                adapt(w, bar)
        bar = self._bar(w)
        if bar is not None:
            bar.setHidden(_option(w, HIDE_TITLE_BAR))
        w.setMinimumSize(0, 0)
        _fill(w, avail)
        self._layout(w)

    def _layout(self, w: QWidget) -> None:
        """Margins = safe area + the window's own + the title bar. Qt merges
        user margins with the safe area by taking the larger of the two, so
        the safe area has to be included explicitly. An edge-to-edge window
        leaves the safe area to its contents (safe_area)."""
        own = w.property(OWN_MARGINS)
        if own is None:
            return
        safe = _safe_area(w)
        bar = self._bar(w)
        titled = bar is not None and not bar.isHidden()
        edge = _option(w, EDGE_TO_EDGE)
        keep = QMargins() if edge else QMargins(safe)
        if titled:
            keep.setTop(safe.top() + BAR_HEIGHT)
        top = keep.top() + own[1]
        below = own[3] + _overhang(w)
        kbd = min(keyboard_overlap(w), _keyboard_room(w, top + below))
        margins = (
            keep.left() + own[0],
            top,
            keep.right() + own[2],
            max(keep.bottom(), kbd) + below,
        )
        current = w.contentsMargins()
        if (current.left(), current.top(), current.right(), current.bottom()) != margins:
            w.setContentsMargins(*margins)
            if kbd > 0:
                QTimer.singleShot(0, lambda: _show_focus(w))
        if titled:
            bar.place(safe)
            bar.show_keyboard_button(keyboard_overlap(w) > 0 and closes_keyboard(w))
        if edge or w.property(SAFE_AREA_HOOKED):
            # zeros once it is no longer edge to edge
            _publish_safe_area(w)

    def _layout_later(self, w: QWidget) -> None:
        """After a safe area change. iOS also reports one while Qt creates
        the window's native view again (UIKit adds it to the screen); a
        layout then raises the title bar, whose creation makes Qt create
        the window once more, which reports the safe area again: an endless
        recursion that crashed Kioku (stack overflow, TestFlight 0.2.12)."""
        QTimer.singleShot(0, lambda: None if sip.isdeleted(w) else self._layout(w))

    def _keyboard_changed(self) -> None:
        self._recenter_cards()
        self._relayout_windows()

    def _relayout_windows(self) -> None:
        for w in QApplication.topLevelWidgets():
            if w.isVisible() and w.property(OWN_MARGINS) is not None:
                self._layout(w)

    def _add_border(self, w: QWidget) -> None:
        if self._border(w) is None:
            PopupBorder(w)

    @staticmethod
    def _fit_message_box(box: QMessageBox, avail: QRect) -> None:
        """QMessageBox sizes itself when shown and wraps its text at half
        the screen's width (a desktop rule), so long texts (the sync
        conflict) ran off the bottom. Widen the text label to the screen;
        the box then computes the height the wrapped text needs. On
        screens wider than 1024 points Qt keeps the box to the screen's
        width less 480 (600 on a landscape iPad 9th generation), so the
        label stays within that or its text runs past the box's edge."""
        label = box.findChild(QLabel, "qt_msgbox_label")
        if label is not None:
            extra = box.width() - label.width()
            limit = _message_box_limit(box.screen().availableGeometry().width())
            width = min(avail.width() - 2 * CARD_MARGIN, limit)
            label.setMinimumWidth(max(0, width - extra))
            box.setText(box.text())  # makes QMessageBox recompute its size
        height = min(box.height(), avail.height() - 2 * CARD_MARGIN)
        _center(box, QSize(box.width(), height), avail)

    def _recenter_cards(self) -> None:
        avail = _available()
        for w in QApplication.topLevelWidgets():
            if w.isVisible() and self._border(w) is not None:
                _center(w, w.size(), avail)

    def _available_changed(self, avail: QRect) -> None:
        global _rest
        if _keyboard_shrunk(avail):
            # the keyboard opening (Android before 15): windows keep their
            # size; check later in case it was something else
            if not _keyboard_visible():
                self._confirm.start()
            return
        self._confirm.stop()
        _rest = QRect(avail)
        self._refit_all()

    def _confirm_shrink(self) -> None:
        global _rest
        avail = _screen_available()
        if _keyboard_shrunk(avail) and not _keyboard_visible():
            _rest = avail
            self._refit_all()

    def _refit_all(self) -> None:
        _fill_main()
        for w in QApplication.topLevelWidgets():
            if w.isVisible() and self._manageable(w):
                self._adopt(w)


def _phone_width() -> bool:
    return _available().width() < 600


def adapt_browser(browser: Any, bar: TitleBar) -> None:
    """The sidebar takes half a phone screen: start hidden in portrait and
    give it a title bar button; when shown, let it cover most of the width."""
    from aqt.utils import tr

    dock = browser.sidebarDockWidget

    def toggle() -> None:
        show = not dock.isVisible()
        browser.showSidebar(show)
        if show and _phone_width():
            browser.resizeDocks(
                [dock], [int(_available().width() * 0.8)], Qt.Orientation.Horizontal
            )

    bar.add_action(tr.browsing_sidebar(), toggle)
    touchscroll.fit_rows(browser.form.tableView)
    if _keyboard_closer() is not None and bar.window().focusWidget() is not None:
        # Anki puts the cursor into the search box: on an iPhone that opened
        # the keyboard over half of the window each time (TestFlight)
        browser.form.tableView.setFocus()
    # the sidebar's edge (a few px wide) was too thin to drag with a finger
    browser.setStyleSheet(
        browser.styleSheet() + " QMainWindow::separator { width: 16px; height: 16px; }"
    )
    if _phone_width():
        browser.showSidebar(False)
        _wrap_search_row(browser)
        # the cards list and editor need 238px: beside the sidebar that made
        # the window wider than the screen, its Sidebar button went off the
        # edge and the sidebar couldn't be dragged wider
        browser.centralWidget().setMinimumWidth(1)


def _wrap_search_row(browser: Any) -> None:
    """Add-on buttons beside the search box (AMBOSS: Start Qbank session)
    ran past the screen's edge and squeezed the search box: give them a row
    of their own below it."""
    grid = browser.form.gridLayout
    extras = []
    for i in range(grid.count()):
        w = grid.itemAt(i).widget()
        row, col, _, _ = grid.getItemPosition(i)
        # column 0: the cards/notes switch, 1: the search box
        if w is not None and row == 0 and col > 1:
            extras.append(w)
    if not extras:
        return
    box = QHBoxLayout()
    for w in extras:
        grid.removeWidget(w)
        box.addWidget(w)
    grid.addLayout(box, 1, 0, 1, 2)


ADAPTERS = {"Browser": adapt_browser}

_manager: WindowManager | None = None


def _go_back() -> None:
    """Close the topmost popup or window; on the main window, leave the app
    running in the background like other Android apps."""
    import aqt

    w = (
        QApplication.activePopupWidget()
        or QApplication.activeModalWidget()
        or QApplication.activeWindow()
    )
    if w is None or w is aqt.mw:
        import kioku_platform

        move_to_back = getattr(kioku_platform, "move_to_back", None)
        if move_to_back is not None:
            move_to_back()
        return
    _back(w)


def _back(w: QWidget) -> None:
    """Back closes the window, except Anki's profile window: closing that
    quits Anki, which a phone app must not do (Switch Profile, then Back,
    ended the app). Reopen the last profile instead; at start-up, before
    any profile was opened, stay."""
    import aqt

    if type(w).__name__ != "ProfileManager":
        w.close()
        return
    mw = aqt.mw
    profiles = mw.pm.profiles()
    name = mw.pm.last_loaded_profile_name()
    if name in profiles:
        mw.profileForm.profiles.setCurrentRow(profiles.index(name))
        mw.onOpenProfile()


def _number_keyboard(spin: QSpinBox) -> None:
    """Qt asks for a digits-only keyboard for every QSpinBox. It has no minus
    key, so a number field that takes negative numbers (Custom Study's
    "Increase today's new card limit by") couldn't be given one (TestFlight
    feedback). The minimum can change while the dialog is open."""
    digits = Qt.InputMethodHint.ImhDigitsOnly
    signed = Qt.InputMethodHint.ImhFormattedNumbersOnly
    hints = spin.inputMethodHints()
    if spin.minimum() < 0:
        if hints & digits:
            spin.setInputMethodHints((hints & ~digits) | signed)
            spin.setProperty(SIGNED_KEYBOARD, True)
    elif spin.property(SIGNED_KEYBOARD):
        spin.setInputMethodHints((hints & ~signed) | digits)
        spin.setProperty(SIGNED_KEYBOARD, None)
    im = QGuiApplication.inputMethod()
    if im is not None and spin.inputMethodHints() != hints:
        # the field a window opens with was asked before it got the focus:
        # the iPhone's Done bar (kioku_platform.donebar) follows the hints
        im.update(Qt.InputMethodQuery.ImHints | Qt.InputMethodQuery.ImPlatformData)


class EnterKeyFilter(QObject):
    """Android: Qt reports a "Next" enter key for single-line fields that
    have another widget after them, so the keyboard shows Next and moves the
    focus instead of sending Return: Browse's search, prompts and the
    AnkiWeb login could not be submitted from the keyboard. Report "Done",
    which sends Return."""

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if (
            event.type() == QEvent.Type.InputMethodQuery
            and isinstance(obj, (QLineEdit, QComboBox, QAbstractSpinBox))
            and event.queries() & Qt.InputMethodQuery.ImEnterKeyType
        ):
            obj.event(event)
            event.setValue(
                Qt.InputMethodQuery.ImEnterKeyType, Qt.EnterKeyType.EnterKeyDone.value
            )
            return True
        return False


_enter_key_filter: EnterKeyFilter | None = None


def _raise_modal() -> None:
    modal = QApplication.activeModalWidget()
    if modal is not None:
        modal.raise_()


def install(app: QApplication) -> None:
    global _manager, _enter_key_filter
    _manager = WindowManager(app)
    if sys.platform == "android":
        _enter_key_filter = EnterKeyFilter(app)
        app.installEventFilter(_enter_key_filter)
