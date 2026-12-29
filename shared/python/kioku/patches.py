"""The places where Anki desktop assumes a desktop OS, adjusted for phones.

On iOS sys.platform is "ios" and on Android "android", so Anki takes its
Linux code paths. Most of them work unchanged; the ones below would load
libraries or start processes that do not exist here. What differs between
the platforms comes from kioku_platform.
"""

from __future__ import annotations

import logging
import os
import types

import kioku_platform as platform

logger = logging.getLogger("kioku.patches")

# Where Anki's update prompts send the user (Kioku RWKV too: a release has both
# apps)
KIOKU_RELEASES = "https://github.com/krmanik/kioku/releases/latest"


def apply() -> None:
    import aqt
    import aqt.theme
    import aqt.utils

    # setupGL() loads libGL.so.1 and configures Qt WebEngine's renderer;
    # neither exists here. (Its arguments change between releases: 26.09 added
    # the video driver.)
    aqt.setupGL = lambda *args, **kwargs: None

    # Linux dark mode detection runs dbus-send/gsettings
    aqt.theme.get_linux_dark_mode = _dark_mode

    # Other modules import these by name, so replace the code in place.
    aqt.utils.openFolder.__code__ = _open_folder.__code__
    aqt.utils.show_in_folder.__code__ = _show_in_folder.__code__
    # Desktop file dialogs return paths the app may not read (iOS) or
    # content:// URIs (Android); the platform pickers copy into the app.
    aqt.utils.getFile.__code__ = _get_file.__code__
    aqt.utils.getSaveFile.__code__ = _get_save_file.__code__
    # Taps go to the native web views, so Qt often has no focus widget (or
    # one in a window that has closed); Anki then takes changes made on the
    # main screen (e.g. collapsing a deck) for changes from another window,
    # dims the main screen and waits for a focus change to undo it.
    aqt.utils.current_window.__code__ = _current_window.__code__
    # Qt sizes a window to at most 2/3 of the screen, which cut tooltips
    # longer than that off on a phone
    aqt.utils._kioku_tooltip = types.FunctionType(
        aqt.utils.tooltip.__code__,
        aqt.utils.__dict__,
        "tooltip",
        aqt.utils.tooltip.__defaults__,
    )
    aqt.utils._kioku_fit_tooltip = _fit_tooltip
    aqt.utils.tooltip.__code__ = _tooltip.__code__

    from . import ankiconnect, backups, mediafolder, prefs

    prefs.install()
    backups.install()
    mediafolder.install()
    _patch_app()
    _patch_audio()
    _patch_profile_saving()
    _patch_ui_scale()
    _patch_bar_heights()
    _patch_bar_sizes()
    _patch_review_menu()
    _patch_browser_columns()
    _patch_full_screen()
    _patch_screen_edges()
    _patch_hide_bars()
    _patch_ankidroid_functions()
    _patch_pinch_zoom()
    _patch_review_redraw()
    _patch_menu_row_property()
    _patch_native_menu_bar()
    _patch_main_view_width()
    _patch_splitters()
    _patch_docks()
    _patch_update_check()
    _patch_timers()
    ankiconnect.install()
    _patch_type_answer()
    _patch_page_html()
    _patch_editor_media()
    _patch_combo_popup()
    _addon_platform()


def _dark_mode() -> bool:
    try:
        return platform.dark_mode()
    except Exception:
        logger.exception("dark mode detection")
        return False


def _open_folder(path: str) -> None:
    import kioku_platform

    kioku_platform.open_folder(path)


def _show_in_folder(path: str) -> None:
    import os

    import kioku_platform

    kioku_platform.open_folder(path if os.path.isdir(path) else os.path.dirname(path))


def _current_window():  # type: ignore[no-untyped-def]
    import aqt
    from aqt.qt import QApplication

    widget = QApplication.focusWidget()
    window = widget.window() if widget is not None else None
    if window is None or not window.isVisible():
        window = QApplication.activeModalWidget() or QApplication.activeWindow()
    if window is None or not window.isVisible():
        window = aqt.mw
    return window


def _get_file(parent, title, cb, filter="*", dir=None, key=None, multi=False):  # type: ignore[no-untyped-def]
    import kioku_platform

    paths = kioku_platform.pick_files(filter, multi, key)
    if not paths:
        return None
    result = paths if multi else paths[0]
    if cb:
        cb(result)
    return result


def _get_save_file(parent, title, dir_description, key, ext, fname=""):  # type: ignore[no-untyped-def]
    import os

    import kioku_platform
    from aqt.utils import askUser, tr

    name = fname or f"export{ext}"
    if not name.lower().endswith(ext):
        name += ext
    path = kioku_platform.save_path(name)
    if os.path.exists(path) and not askUser(
        tr.qt_misc_this_file_exists_are_you_sure(), parent
    ):
        return None
    return path


def _tooltip(msg, period=3000, parent=None, x_offset=0, y_offset=100):  # type: ignore[no-untyped-def]
    # runs as aqt.utils.tooltip, with aqt.utils' globals
    _kioku_tooltip(msg, period, parent, x_offset, y_offset)  # type: ignore[name-defined]  # noqa: F821
    _kioku_fit_tooltip(_tooltipLabel)  # type: ignore[name-defined]  # noqa: F821


def _fit_tooltip(label) -> None:  # type: ignore[no-untyped-def]
    """Full width up to the screen's, wrapped beyond it, kept on the screen."""
    if label is None or label.screen() is None:
        return
    screen = label.screen().availableGeometry()
    width = min(label.sizeHint().width(), screen.width() - 16)
    if width < label.sizeHint().width():
        label.setWordWrap(True)
    label.resize(width, label.heightForWidth(width) if label.wordWrap() else label.sizeHint().height())
    x = min(max(label.x(), screen.left() + 8), screen.left() + screen.width() - 8 - width)
    label.move(x, label.y())


def _patch_app() -> None:
    import aqt

    import sys

    from kioku import advanced, ankidroid, ankiwebsync, devtools, gamepad, mediaserver, packs, syncserver, windows

    advanced.install()
    gamepad.install()
    packs.install()
    if sys.platform == "android":
        ankidroid.install()
        import kioku_platform

        # a file picked for an import while Kioku restarted (issue #38)
        kioku_platform.files.resume_pending_import()
    if sys.platform in ("android", "ios"):
        ankiwebsync.install()
    original_init = aqt.AnkiApp.__init__

    def init(self, argv, *args, **kwargs):  # type: ignore[no-untyped-def]
        # Anki 26.11 passes force_safemode too
        original_init(self, argv, *args, **kwargs)
        _fix_highlighted_text(self)
        _install_fonts()
        windows.install(self)
        _install_done_bar(self)
        if sys.platform == "ios":
            _repaint_after_return(self)
        mediaserver.install()
        syncserver.install()
        devtools.install()

    aqt.AnkiApp.__init__ = init


def _repaint_windows() -> None:
    from aqt.qt import QApplication

    for window in QApplication.topLevelWidgets():
        if window.isVisible():
            window.repaint()


def _repaint_after_return(app) -> None:  # type: ignore[no-untyped-def]
    """iOS: repaint the windows once Kioku is active again after a return to
    the foreground. On the return Qt redraws each native window while the
    app is not active yet; iOS then stamps the frames of the child windows'
    Metal layers with a relative time the system compositor never shows,
    and it keeps checking them at the display's full refresh rate for as
    long as Kioku stays in front (5-7% of a core against under 1%). A new
    frame in each window once the app is active ends that; a repaint of
    the top-level windows draws all of them and takes a few milliseconds."""
    from aqt.qt import Qt

    def on_state(state: Qt.ApplicationState) -> None:
        if state == Qt.ApplicationState.ApplicationActive:
            _repaint_windows()

    app.applicationStateChanged.connect(on_state)


def _install_fonts() -> None:
    """Android: fonts Qt needs registered once the app exists."""
    import kioku_platform as platform

    install = getattr(platform, "install_fonts", None)
    if install is not None:
        install()


def _install_done_bar(app) -> None:  # type: ignore[no-untyped-def]
    """iOS: a Done bar above the number pad, which has no Return key."""
    import kioku_platform as platform

    install = getattr(platform, "install_done_bar", None)
    if install is not None:
        install(app)


def _fix_highlighted_text(app) -> None:  # type: ignore[no-untyped-def]
    """Until a profile loads, Anki's palette is not applied and Qt's own is
    used. On Android in dark mode, that one has light text on a light
    highlight, so the selected row of the first-run language list was
    blank. Such text becomes black or white, whichever reads on it."""
    from aqt.qt import QColor, QPalette

    def luminance(color: QColor) -> float:
        return 0.2126 * color.redF() + 0.7152 * color.greenF() + 0.0722 * color.blueF()

    def fix() -> None:
        palette = app.palette()
        role = QPalette.ColorRole
        # Anki's highlight is half transparent, over the list's background
        highlight = palette.color(role.Highlight)
        alpha = highlight.alphaF()
        background = alpha * luminance(highlight) + (1 - alpha) * luminance(
            palette.color(role.Base)
        )
        if abs(background - luminance(palette.color(role.HighlightedText))) >= 0.4:
            return
        dark = background > 0.5
        palette.setColor(role.HighlightedText, QColor("black" if dark else "white"))
        app.setPalette(palette)

    fix()
    # the system's dark mode can change before then
    app.paletteChanged.connect(lambda _palette: fix())


def _patch_profile_saving() -> None:
    """Anki writes the profile (AnkiWeb login, preferences) to prefs21.db
    only when the profile is closed or Anki quits. Phone apps are usually
    killed in the background instead, which lost the AnkiWeb login after
    every restart. Save it when the login changes and whenever the app
    leaves the foreground."""
    import aqt
    from aqt.profiles import ProfileManager
    from aqt.qt import Qt

    def saving(setter):  # type: ignore[no-untyped-def]
        def set_and_save(self, val):  # type: ignore[no-untyped-def]
            setter(self, val)
            _save_profile(self)

        return set_and_save

    for name in ("set_sync_key", "set_sync_username", "set_host_number", "set_current_sync_url"):
        setattr(ProfileManager, name, saving(getattr(ProfileManager, name)))

    original_init = aqt.AnkiApp.__init__

    def init(self, argv, *args, **kwargs):  # type: ignore[no-untyped-def]
        # Anki 26.11 passes force_safemode too
        original_init(self, argv, *args, **kwargs)

        def on_state(state: Qt.ApplicationState) -> None:
            if state != Qt.ApplicationState.ApplicationActive and aqt.mw is not None:
                _save_profile(aqt.mw.pm)

        self.applicationStateChanged.connect(on_state)

    aqt.AnkiApp.__init__ = init


# Preferences › Appearance › User interface size, in percent: phones also
# allow smaller than Anki's 100%
UI_SCALE_MIN, UI_SCALE_MAX = 50, 200


def _patch_ui_scale() -> None:
    """Anki sets QT_SCALE_FACTOR from the user interface size only after
    creating the QApplication, when Qt no longer reads it, so the setting
    did nothing. Set it as soon as the global settings are loaded, before
    the QApplication. The web views draw their pages themselves: they get
    the size as their zoom (kioku.webengine)."""
    import os

    from aqt.preferences import Preferences
    from aqt.profiles import ProfileManager

    from . import webengine

    def ui_scale(self) -> float:  # type: ignore[no-untyped-def]
        scale = self.meta.get("uiScale", 1.0)
        return min(max(scale, UI_SCALE_MIN / 100), UI_SCALE_MAX / 100)

    ProfileManager.uiScale = ui_scale

    setup_meta = ProfileManager.setupMeta

    def setup_meta_and_scale(self):  # type: ignore[no-untyped-def]
        result = setup_meta(self)
        scale = self.uiScale()
        os.environ["QT_SCALE_FACTOR"] = str(scale)
        webengine.UI_SCALE = scale
        return result

    ProfileManager.setupMeta = setup_meta_and_scale

    setup_global = Preferences.setup_global

    def setup_global_range(self):  # type: ignore[no-untyped-def]
        self.form.uiScale.setRange(UI_SCALE_MIN, UI_SCALE_MAX)
        setup_global(self)

    Preferences.setup_global = setup_global_range


def _save_profile(pm) -> None:  # type: ignore[no-untyped-def]
    if getattr(pm, "profile", None) is None or getattr(pm, "name", None) is None:
        return
    try:
        pm.save()
    except Exception:
        logger.exception("saving the profile")


def _patch_bar_heights() -> None:
    """The top and bottom bars size themselves from their page's height.
    When that measurement runs while the page is still loading (seen at
    start-up while an add-on's dialog was open), it comes back empty; Anki
    then only resets the main screen, and the top bar stayed half the
    screen tall. Measure again until the bar has a fixed height.

    A measurement taken too early can also be far too tall (GitHub issue
    #40: the bottom bar read 1014 points on an 844-point screen at launch,
    which grew the main window past the screen and left the card no room
    until a rotation). A bar taller than half the screen is such a
    measurement: keep the bar's height and measure again."""
    import aqt.toolbar  # noqa: F401  (its web views override adjustHeightToFit)
    from aqt.qt import QApplication, QTimer, QWIDGETSIZE_MAX, sip
    from aqt.toolbar import BottomWebView, ToolbarWebView
    from aqt.webview import AnkiWebView

    def unsized(web: AnkiWebView) -> bool:
        return not sip.isdeleted(web) and web.maximumHeight() >= QWIDGETSIZE_MAX

    def implausible(web: AnkiWebView, height: int) -> bool:
        if not isinstance(web, ToolbarWebView):
            return False
        screen = web.screen() or QApplication.primaryScreen()
        limit = screen.geometry().height() // 2 if screen is not None else 0
        return limit > 0 and height > limit

    def remeasure(web: AnkiWebView, height: int) -> None:
        tries = getattr(web, "_kioku_stale_tries", 0)
        if tries >= 10:
            logger.warning("%s keeps measuring %d px tall", type(web).__name__, height)
            return
        web._kioku_stale_tries = tries + 1
        logger.info("ignoring a %d px tall %s, measuring again", height, type(web).__name__)
        # the bar's own method: the top and bottom bars clear the min-height
        # Anki gives their page (the main screen's height) before measuring
        QTimer.singleShot(300, lambda: None if sip.isdeleted(web) else web.adjustHeightToFit())

    def sane(web: AnkiWebView, height: int) -> bool:
        if implausible(web, height):
            remeasure(web, height)
            return False
        web._kioku_stale_tries = 0
        return True

    def retry(web: AnkiWebView) -> None:
        tries = getattr(web, "_kioku_height_tries", 0)
        if tries < 5 and unsized(web):
            web._kioku_height_tries = tries + 1
            # the view's own method: the top bar's clears a min-height first,
            # without which it measures the main screen's height
            web._kioku_retrying = True
            try:
                web.adjustHeightToFit()
            finally:
                web._kioku_retrying = False
            QTimer.singleShot(2000, lambda: retry(web))

    def watched(adjust):  # type: ignore[no-untyped-def]
        def adjust_height_to_fit(self):  # type: ignore[no-untyped-def]
            if getattr(self, "_kioku_adjusting", False):
                # a subclass calling super()
                return adjust(self)
            if not getattr(self, "_kioku_retrying", False):
                self._kioku_height_tries = 0
                QTimer.singleShot(2000, lambda: retry(self))
            self._kioku_adjusting = True
            try:
                return adjust(self)
            finally:
                self._kioku_adjusting = False

        return adjust_height_to_fit

    def subclasses(cls: type) -> list[type]:
        return [cls] + [s for c in cls.__subclasses__() for s in subclasses(c)]

    for cls in subclasses(AnkiWebView):
        if "adjustHeightToFit" in cls.__dict__:
            cls.adjustHeightToFit = watched(cls.__dict__["adjustHeightToFit"])

    original_on_height = AnkiWebView._onHeight

    def on_height(self, qvar):  # type: ignore[no-untyped-def]
        if qvar is None:
            QTimer.singleShot(300, lambda: retry(self))
            return
        if not sane(self, int(qvar)):
            return
        original_on_height(self, qvar)

    AnkiWebView._onHeight = on_height

    # the bottom bar measures itself when it comes back during review
    original_animate = BottomWebView.animate_height

    def animate_height(self, height: int) -> None:  # type: ignore[no-untyped-def]
        if not sane(self, int(height)):
            return
        original_animate(self, height)

    BottomWebView.animate_height = animate_height


def _patch_review_menu() -> None:
    """The review screen's Edit and More buttons are hidden below 583 px
    (reviewer-bottom.css), which leaves a phone without them: desktop users
    press E and M instead. Offer both in the Edit menu while reviewing."""
    import aqt
    from aqt import gui_hooks
    from aqt.qt import QAction, QMenu, Qt, qconnect
    from aqt.utils import tr

    def inert(menu: QMenu) -> None:
        # Anki's menu rows carry shortcuts the reviewer already handles; as
        # window shortcuts in the menu bar they would make those ambiguous
        for action in menu.actions():
            action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
            if action.menu() is not None:
                inert(action.menu())

    def setup(mw) -> None:  # type: ignore[no-untyped-def]
        menu = mw.form.menuEdit
        separator = menu.addSeparator()
        edit = QAction(tr.editing_edit_current(), mw)
        qconnect(edit.triggered, lambda: mw.onEditCurrent())
        menu.addAction(edit)
        more = menu.addMenu(tr.studying_more())

        def fill_more() -> None:
            more.clear()
            reviewer = mw.reviewer
            reviewer._addMenuItems(more, reviewer._contextMenu())
            gui_hooks.reviewer_will_show_context_menu(reviewer, more)
            inert(more)

        def update() -> None:
            reviewing = mw.state == "review" and mw.reviewer.card is not None
            for action in (separator, edit, more.menuAction()):
                action.setVisible(reviewing)

        qconnect(more.aboutToShow, fill_more)
        qconnect(menu.aboutToShow, update)
        update()

    gui_hooks.main_window_did_init.append(lambda: setup(aqt.mw))


def _patch_browser_columns() -> None:
    """Anki chooses the browser's columns in the table header's context
    menu, which a touch can't open: a tap on a header sorts and a long press
    starts moving the column (issue #20). Offer the same choices in the
    browser's View menu.

    The rows are kept, not refilled on each opening: the iPad's menu bar
    (kioku_platform.menubar) holds on to them, and reads their checks."""
    from aqt import gui_hooks
    from aqt.qt import QAction, qconnect
    from PyQt6 import sip

    def setup(browser) -> None:  # type: ignore[no-untyped-def]
        table = browser.table
        model = table._model
        menu = browser.form.menuqt_accel_view.addMenu("Columns")
        menu.setToolTipsVisible(True)
        actions: dict[str, QAction] = {}

        def toggle(key: str, action: QAction) -> None:
            table._on_column_toggled(action.isChecked(), key)
            sync()  # the last column stays on

        def sync() -> None:
            if sip.isdeleted(menu):
                return  # the browser closing
            for key, column in model.columns.items():
                action = actions.get(key)
                if action is None:
                    # add-ons may add columns
                    action = actions[key] = QAction(menu)
                    action.setCheckable(True)
                    qconnect(action.triggered, lambda _=False, k=key, a=action: toggle(k, a))
                    menu.addAction(action)
                action.setText(table._state.column_label(column))
                action.setToolTip(table._state.column_tooltip(column))
                action.setChecked(model.active_column_index(key) is not None)

        qconnect(menu.aboutToShow, sync)
        # columns toggled in the header, or the cards/notes switch
        qconnect(model.modelReset, sync)
        sync()

    gui_hooks.browser_will_show.append(setup)


def _patch_full_screen() -> None:
    from . import fullscreen

    fullscreen.apply()


def _patch_bar_sizes() -> None:
    from . import barsize

    barsize.apply()


def _patch_screen_edges() -> None:
    from . import screenedges

    screenedges.apply()


def _patch_hide_bars() -> None:
    from . import hidebars

    hidebars.apply()


def _patch_ankidroid_functions() -> None:
    from . import ankidroidjs

    ankidroidjs.apply()


def _patch_pinch_zoom() -> None:
    """GitHub issue #44: the main window's page (cards, the deck list)
    zooms with two fingers on Android too, as in AnkiDroid's card viewer.
    Android's WebView zooms only with its built-in zoom on (set_pinch_zoom);
    WKWebView always does. The top and bottom bars stay as they are.
    A zoom lasts from card to card and ends with the screen: Android's
    WebView kept it when the page changed, so a card zoomed in left the
    deck list zoomed in."""
    import aqt
    from aqt import gui_hooks

    def native() -> object:
        return getattr(aqt.mw.web.page(), "_web", None)

    def setup() -> None:
        enable = getattr(native(), "set_pinch_zoom", None)
        if enable is not None:
            enable(True)

    def reset(new_state: str, old_state: str) -> None:
        reset_zoom = getattr(native(), "reset_zoom", None)
        if reset_zoom is not None and new_state != old_state:
            reset_zoom()

    gui_hooks.main_window_did_init.append(setup)
    gui_hooks.state_did_change.append(reset)


def _patch_review_redraw() -> None:
    from . import reviewredraw

    reviewredraw.apply()


MENU_ROW_KEY = "kioku_menu_row"
# set on aqt.mw by add-ons (GitHub issue #32)
HIDE_MENU_ROW = "kioku_hide_menu_row"


def _patch_menu_row_property() -> None:
    """Add-ons can hide Anki's menu row (File, Edit, View…) while they need
    the room: aqt.mw.setProperty("kioku_hide_menu_row", True), and False
    (or None) to give it back. The row then has no height, as in Anki's
    full screen, and its shortcuts still work. On an iPhone or Android
    phone its menus are out of reach until then; on an iPad with iPadOS 26
    or later they stay in the iPad's menu bar. Leaving full screen, or
    View › Show Menu Row on the iPad, keeps it hidden while the property
    is set; the iPad's View › Show Menu Row setting itself is kept."""
    import aqt.main
    from aqt import gui_hooks
    from aqt.qt import QEvent, QObject

    show_menubar = aqt.main.AnkiQt.show_menubar

    def show_unless_hidden(self) -> None:  # type: ignore[no-untyped-def]
        show_menubar(self)
        if self.property(HIDE_MENU_ROW):
            self.form.menubar.setFixedHeight(0)

    aqt.main.AnkiQt.show_menubar = show_unless_hidden

    class Watch(QObject):
        def eventFilter(self, obj, event):  # type: ignore[no-untyped-def]
            if (
                event.type() == QEvent.Type.DynamicPropertyChange
                and bytes(event.propertyName()).decode() == HIDE_MENU_ROW
            ):
                if obj.property(HIDE_MENU_ROW):
                    obj.form.menubar.setFixedHeight(0)
                elif not obj.fullscreen:
                    # the iPad's wrapper keeps it hidden if Show Menu Row is off
                    obj.show_menubar()
            return False

    def setup() -> None:
        mw = aqt.mw
        mw._kioku_menu_row_watch = Watch(mw)
        mw.installEventFilter(mw._kioku_menu_row_watch)
        if mw.property(HIDE_MENU_ROW):
            mw.form.menubar.setFixedHeight(0)

    gui_hooks.main_window_did_init.append(setup)


def _patch_native_menu_bar() -> None:
    """Where the system has a menu bar of its own (iPadOS 26), the platform
    fills it with Anki's menus. Anki's menu row stays by default: the system
    bar normally shows only on demand (pointer at the top, swipe down). Who
    keeps the system bar on screen (iPadOS 27: Settings › Multitasking &
    Gestures, "Automatically Show and Hide Menu Bar" off) sees the menus
    twice, and can turn the row off with View › Show Menu Row; apps can't
    tell whether the system bar stays. The choice is the same for every
    profile, and applies to Browse too.

    iPadOS makes the window fill the screen with its own Window › Full
    Screen, and gives apps no way to do it; Anki's full screen there only
    hides Anki's bars. So View › Toggle Full Screen is called Hide Toolbars
    (Show Toolbars while they are hidden), not a second Full Screen. The
    swipe right that leaves it elsewhere is off: from the left edge it
    shows the iPad's window list, and the iPad's menu bar has View › Show
    Toolbars."""
    install = getattr(platform, "install_menu_bar", None)
    if install is None:
        return
    import aqt
    import aqt.main
    from aqt import gui_hooks
    from aqt.qt import QWIDGETSIZE_MAX, QAction, QMenuBar, qconnect

    def shown() -> bool:
        return bool(aqt.mw.pm.meta.get(MENU_ROW_KEY, True))

    def apply_row(window) -> None:  # type: ignore[no-untyped-def]
        if window is aqt.mw:
            # Anki's full screen mode hides the row too
            if shown() and not window.fullscreen:
                show_menubar(window)
            elif not shown():
                window.hide_menubar()
            return
        bar = window.menuWidget()
        if not isinstance(bar, QMenuBar):
            return
        if shown():
            bar.setMaximumHeight(QWIDGETSIZE_MAX)
            bar.setMinimumHeight(0)
        else:
            # like Anki's full screen: of no height, its shortcuts still work
            bar.setFixedHeight(0)

    def label(window) -> None:  # type: ignore[no-untyped-def]
        window.form.actionFullScreen.setText(
            "Show Toolbars" if window.fullscreen else "Hide Toolbars"
        )

    show_menubar = aqt.main.AnkiQt.show_menubar
    hide_menubar = aqt.main.AnkiQt.hide_menubar

    # Anki's full screen hides the row on entering and shows it on leaving
    def show_menubar_if_wanted(self) -> None:  # type: ignore[no-untyped-def]
        show_menubar(self)  # fullscreen.py leaves full screen in it
        if not shown():
            self.hide_menubar()
        label(self)

    def hide_menubar_labelled(self) -> None:  # type: ignore[no-untyped-def]
        hide_menubar(self)
        label(self)

    def toggle(checked: bool) -> None:
        pm = aqt.mw.pm
        pm.meta[MENU_ROW_KEY] = checked
        # the profile list (no profile open) has no pm.save(); write _global
        pm.db.execute("update profiles set data = ? where name = ?", pm._pickle(pm.meta), "_global")
        pm.db.commit()
        apply_row(aqt.mw)
        browser = aqt.dialogs._dialogs.get("Browser", [None, None])[1]
        if browser is not None:
            apply_row(browser)

    def setup() -> None:
        mw = aqt.mw
        if not install(mw):
            return
        aqt.main.AnkiQt.show_menubar = show_menubar_if_wanted
        aqt.main.AnkiQt.hide_menubar = hide_menubar_labelled
        label(mw)
        from . import fullscreen

        fullscreen.SWIPE = False
        fullscreen.TIP = "Show them again with View › Show Toolbars in the iPad's menu bar"
        action = QAction("Show Menu Row", mw)
        action.setCheckable(True)
        action.setChecked(shown())
        qconnect(action.toggled, toggle)
        view = mw.form.menuqt_accel_view
        actions = view.actions()
        index = actions.index(mw.form.actionFullScreen) if mw.form.actionFullScreen in actions else -1
        if 0 <= index < len(actions) - 1:
            view.insertAction(actions[index + 1], action)
        else:
            view.addAction(action)
        apply_row(mw)
        gui_hooks.browser_will_show.append(apply_row)

    gui_hooks.main_window_did_init.append(setup)


_INSERT_MEDIA_JS = """(function(html,index){
function active(){var e=document.activeElement;
while(e&&e.shadowRoot&&e.shadowRoot.activeElement){e=e.shadowRoot.activeElement;}
return e&&e.isContentEditable?e:null;}
var done=false;
function insert(){
var e=active();if(done||!e){return;}done=true;
var root=e.getRootNode(),sel=root.getSelection?root.getSelection():document.getSelection();
var a=sel.rangeCount?sel.anchorNode:null;
if(!a||!(e.contains(a)||a===root.host)){
var n=e.childNodes.length,last=e.lastChild;
sel.collapse(e,last&&last.nodeName==="BR"?n-1:n);}
setFormat("inserthtml",html);}
if(active()&&document.hasFocus()){insert();return;}
document.addEventListener("focusin",insert,{once:true});
setTimeout(insert,500);
var e=active();
if(e){e.blur();e.focus();}
else if(index!==null&&typeof focusField==="function"){focusField(index);}
})(%s,%s);"""


def _patch_editor_media() -> None:
    """The editor's attach and record buttons insert the file once the field
    gets focus again (TemplateButtons.svelte), which on the desktop happens
    when the file dialog closes and Qt gives the page its focus back. The
    platform pickers and the recorder leave the page focused (Android), or
    give it focus back without a caret (iOS: restoring the caret then fails),
    so the image or [sound:] wasn't inserted until the field was focused
    another way, e.g. by the HTML editor's toggle. Insert it directly, at the
    caret or the end of the field (in WebKit, a selection can be put into a
    field's shadow root only with collapse()). The handler waiting for the
    field's focus is never resolved: resolving it with "" made Chromium's
    insertHTML delete what was just inserted."""
    import json

    import aqt.editor_legacy
    from aqt.qt import QTimer

    editor = aqt.editor_legacy.Editor

    def resolve_media(self, path: str) -> None:  # type: ignore[no-untyped-def]
        try:
            html = self._addMedia(path)
        except Exception as e:
            aqt.editor_legacy.showWarning(str(e))
            return
        index = getattr(self, "last_field_index", None)
        js = _INSERT_MEDIA_JS % (json.dumps(html), json.dumps(index))
        # after onAddMedia's activateWindow(): on the web it takes the focus
        # from the page, and the field then dropped an image inserted before
        QTimer.singleShot(0, lambda: self.web.eval(js))

    editor.resolve_media = resolve_media

    # Pasting or dropping a picture: the editor page hands the paste to
    # Python, which reads Qt's clipboard, but Qt for Android's clipboard
    # carries only text, HTML and URLs, so a picture copied in another app
    # pasted nothing; drops go to the native web view, never to Qt. The
    # page's own clipboard/drop data has the files: send those instead.
    setup_web = editor.setupWeb
    on_bridge_cmd = editor.onBridgeCmd

    def setup_web_with_media(self) -> None:  # type: ignore[no-untyped-def]
        setup_web(self)
        self.web.eval(_PASTE_MEDIA_JS)
        self.web.eval(_FIELD_TAP_JS)

    def bridge_cmd(self, cmd: str):  # type: ignore[no-untyped-def]
        if cmd.startswith(_PASTE_MEDIA_CMD):
            if self.note:
                _paste_media(self, json.loads(cmd[len(_PASTE_MEDIA_CMD) :]))
            return None
        return on_bridge_cmd(self, cmd)

    editor.setupWeb = setup_web_with_media
    editor.onBridgeCmd = bridge_cmd


# A field's text area is 30 px tall in a 44 px box, with gaps between the
# fields: a finger landing a little off it hit the editor's background, the
# field lost focus and the keyboard went down (issue #4, "keyboard pops up and
# goes down", seen on an iPhone when moving to the next field). On touch, a
# tap on the background goes to the nearest field (within 24 px) and never
# takes the focus away from the field being edited. Mouse clicks are left
# alone.
_FIELD_TAP_JS = """(function(){
if(window.__kiokuFieldTap){return;}window.__kiokuFieldTap=true;
var touch=false;
document.addEventListener('pointerdown',function(e){touch=e.pointerType==='touch';},true);
document.addEventListener('mousedown',function(e){
if(!touch||typeof focusField!=='function'){return;}
var path=e.composedPath();
for(var i=0;i<path.length;i++){var n=path[i];
if(n.nodeType!==1){continue;}
if(n.isContentEditable||n.matches('.editor-field,.label-container,button,input,select,textarea,a,label,[role=button],[tabindex]')){return;}}
var fields=document.querySelectorAll('.editor-field'),y=e.clientY,best=-1,dist=1e9;
for(var j=0;j<fields.length;j++){var r=fields[j].getBoundingClientRect();
if(!r.height){continue;}
var d=y<r.top?r.top-y:(y>r.bottom?y-r.bottom:0);
if(d<dist){dist=d;best=j;}}
if(best<0){return;}
e.preventDefault();
if(dist<=24){focusField(best);}
},true);
})();"""

_PASTE_MEDIA_CMD = "kiokuMedia:"
_PASTE_MEDIA_JS = """(function(){
if(window.__kiokuMedia){return;}window.__kiokuMedia=true;
var MEDIA=/^(image|audio|video)\\//;
function files(dt){
if(!dt){return [];}
var t=Array.from(dt.types||[]);
if(t.indexOf("text/html")>=0||t.indexOf("text/uri-list")>=0){return [];}
return Array.from(dt.files||[]).filter(function(f){return MEDIA.test(f.type);});}
function send(kind,list){
Promise.all(list.map(function(f){return new Promise(function(done){
var r=new FileReader();
r.onload=function(){done({name:f.name||"",type:f.type,data:String(r.result).split(",")[1]||""});};
r.onerror=function(){done(null);};
r.readAsDataURL(f);});})).then(function(out){
pycmd("kiokuMedia:"+JSON.stringify({kind:kind,files:out.filter(Boolean)}));});}
document.addEventListener("paste",function(e){
var f=files(e.clipboardData);if(!f.length){return;}
e.preventDefault();e.stopImmediatePropagation();send("paste",f);},true);
document.addEventListener("dragover",function(e){
if(e.dataTransfer&&Array.from(e.dataTransfer.types||[]).indexOf("Files")>=0){e.preventDefault();}},true);
document.addEventListener("drop",function(e){
var f=files(e.dataTransfer);if(!f.length){return;}
e.preventDefault();e.stopImmediatePropagation();
if(typeof focusIfField==="function"){focusIfField(e.clientX,e.clientY);}
send("drop",f);},true);
})();"""


def _paste_media(editor, payload: dict) -> None:  # type: ignore[no-untyped-def]
    """Add the files a paste or drop on the editor page carried, like the
    desktop editor does with Qt's clipboard: a pasted picture is saved as
    paste-<checksum>.png/.jpg (the "Paste images as PNG" preference), a
    dropped file keeps its name."""
    import base64
    import mimetypes

    from anki.collection import Config
    from aqt.qt import QBuffer, QImage

    links = []
    for item in payload.get("files", []):
        data = base64.b64decode(item.get("data", ""))
        if not data:
            continue
        mime = item.get("type", "")
        name = os.path.basename(item.get("name", "")).strip()
        fname = None
        if payload.get("kind") == "paste" and mime.startswith("image/") and mime not in (
            "image/gif",
            "image/svg+xml",
        ):
            image = QImage.fromData(data)
            if not image.isNull():
                as_png = editor.mw.col.get_config_bool(Config.Bool.PASTE_IMAGES_AS_PNG)
                ext, quality = ("png", 50) if as_png else ("jpg", 80)
                buffer = QBuffer()
                buffer.open(QBuffer.OpenModeFlag.ReadWrite)
                image.save(buffer, ext, quality)
                fname = editor._addPastedImage(bytes(buffer.data()), ext)
        if fname is None:
            ext = os.path.splitext(name)[1] or mimetypes.guess_extension(mime) or ""
            if payload.get("kind") == "paste" or not os.path.splitext(name)[0]:
                name = editor._pasted_image_filename(data, ext.lstrip("."))
            fname = editor._addMediaFromData(name, data)
        links.append(editor.fnameToLink(fname))
    if links:
        editor.doPaste("".join(links), internal=True)


def _patch_main_view_width() -> None:
    """Anki gives the main window (its form) and its main view (deck list,
    overview, reviewer) a minimum width of 400 px. On screens narrower
    than that (720 px phones at 2x are 360 px wide, a larger interface
    size makes any phone narrower) the main window was wider than the
    screen: the top bar, the deck list and the bottom bar were centred off
    to the right and cut off (GitHub issue #14). Without the minimums the
    window fits the screen."""
    from aqt.main import AnkiQt

    setup = AnkiQt.setupMainWindow

    def setup_without_minimum(self):  # type: ignore[no-untyped-def]
        setup(self)
        self.setMinimumSize(0, 0)
        self.web.setMinimumWidth(0)

    AnkiQt.setupMainWindow = setup_without_minimum


def _patch_splitters() -> None:
    """Add-ons such as AMBOSS put Anki's main view into a splitter beside a
    side panel, with desktop minimum widths (main view 400 px, the AMBOSS
    panel 624 px) that add up to more than a phone's screen; the splitter
    then lays the panel off the screen. Such splitters get a MainSplit."""
    import aqt
    from aqt.qt import QSplitter

    from .mainsplit import MainSplit

    def adopt(splitter: QSplitter, widget) -> None:  # type: ignore[no-untyped-def]
        mw = aqt.mw
        if mw is not None and widget is mw.web and not hasattr(splitter, "_kioku_split"):
            splitter._kioku_split = MainSplit(splitter)

    add, insert = QSplitter.addWidget, QSplitter.insertWidget

    def add_widget(self, widget):  # type: ignore[no-untyped-def]
        adopt(self, widget)
        add(self, widget)

    def insert_widget(self, index, widget):  # type: ignore[no-untyped-def]
        adopt(self, widget)
        insert(self, index, widget)

    QSplitter.addWidget = add_widget
    QSplitter.insertWidget = insert_widget


def _patch_docks() -> None:
    from . import maindocks

    maindocks.install()


def _patch_timers() -> None:
    """Anki wakes Python every second so that Ctrl+C and SIGTERM reach it
    without delay. Nobody sends those to a phone app (iOS and Android end it
    with SIGKILL), so the timer only wakes the app for nothing: stop it."""
    from aqt.main import AnkiQt
    from aqt.qt import QTimer

    setup_timers = AnkiQt.setup_timers

    def without_signal_timer(self) -> None:  # type: ignore[no-untyped-def]
        before = set(map(id, self.findChildren(QTimer)))
        setup_timers(self)
        for timer in self.findChildren(QTimer):
            if (
                id(timer) not in before
                and timer.interval() == 1000
                and not timer.isSingleShot()
            ):
                timer.stop()

    AnkiQt.setup_timers = without_signal_timer


def _patch_type_answer() -> None:
    """Android's WebView gives a one-line field the keyboard action "Next"
    when something focusable follows it in the page, and the keyboard's
    Enter key then moves the focus instead of sending Enter: the typed answer
    was never checked (issue #37). Ask for "Go", which sends Enter."""
    from aqt.reviewer import Reviewer

    question_filter = Reviewer.typeAnsQuestionFilter

    def with_enter_key(self, buf: str) -> str:  # type: ignore[no-untyped-def]
        return question_filter(self, buf).replace(
            "<input type=text id=typeans ", "<input type=text id=typeans enterkeyhint=go ", 1
        )

    Reviewer.typeAnsQuestionFilter = with_enter_key


def _patch_page_html() -> None:
    """Anki serves its pages (deck list, overview, reviewer, the bars) from
    its media server as /_anki/legacyPageData, without a viewport meta: put
    one in, so they are laid out for the phone from the first paint."""
    import aqt.mediasrv

    from . import webscripts

    set_page_html = aqt.mediasrv.MediaServer.set_page_html

    def with_viewport(self, id, html, *args, **kwargs):  # type: ignore[no-untyped-def]
        set_page_html(self, id, webscripts.with_viewport(html), *args, **kwargs)

    aqt.mediasrv.MediaServer.set_page_html = with_viewport


def _patch_update_check() -> None:
    """Anki's update prompts offer desktop Anki's download page (the check at
    startup) or its installer (Tools › Check for Updates), which don't work on
    a phone: Yes opens Kioku's releases instead, which bring the next Anki."""
    import aqt
    import aqt.update
    import aqt.utils

    aqt.appWebsiteDownloadSection = KIOKU_RELEASES
    aqt.update._download_github_update_and_install = lambda _release: aqt.utils.openLink(
        KIOKU_RELEASES
    )


def _patch_audio() -> None:
    import aqt.sound

    def setup_audio(taskman, base_folder: str, media_folder: str) -> None:
        aqt.sound.av_player.players.append(platform.audio_player(taskman, media_folder))
        aqt.sound.av_player.players.append(platform.tts_player(taskman))

    aqt.sound.setup_audio = setup_audio


def _patch_combo_popup() -> None:
    """Qt shows a combo box's list as a native menu here, placed relative to
    the combo box's window. A combo box whose window has no native window
    yet (never shown) makes it dereference null: an add-on calling
    showPopup() on one crashed the app. Do nothing there instead."""
    from aqt.qt import QComboBox

    original = QComboBox.showPopup

    def show_popup(self) -> None:  # type: ignore[no-untyped-def]
        if self.window().windowHandle() is None:
            return
        original(self)

    QComboBox.showPopup = show_popup  # type: ignore[method-assign]


def _addon_platform() -> None:
    """platform.system() is "Android"/"iOS" since Python 3.13; add-ons pick
    programs and paths from tables keyed "Windows"/"Darwin"/"Linux" (and
    KeyError on anything else). Code in add-ons gets the answer older Pythons
    gave there: "Linux" on Android, "Darwin" on iOS; everything else (Anki's
    own platform description, truststore) the real one."""
    import platform
    import sys

    system = platform.system
    answer = {"android": "Linux", "ios": "Darwin"}.get(sys.platform)
    if not answer:
        return
    marker = f"{os.sep}addons21{os.sep}"

    def addon_system() -> str:
        caller = sys._getframe(1).f_globals.get("__file__") or ""
        return answer if marker in caller else system()

    platform.system = addon_system
