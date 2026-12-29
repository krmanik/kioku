"""iPhone, iPad: Settings › General › iPhone Storage › Kioku froze and was
ended by iOS (TestFlight).

Apps whose Documents folder shows in the Files app get a list of their
documents on that page. Settings goes three folders deep, makes a row and a
thumbnail for every file it finds, all before it shows the page, and
collection.media is three folders deep: 31,000 rows for 31,000 images. After
10 s without an answer iOS ends Settings.

It leaves out hidden folders, so the media folders get the hidden flag
(chflags; names, paths and files stay as they are). The Files app then doesn't
list them either, but opens them by their path: Tools › Media Folder."""

from __future__ import annotations

import logging
import os

import kioku_platform as platform

logger = logging.getLogger(__name__)

# as deep as Settings looks, and with as many files as the user has media
FOLDERS = ("collection.media", "media.trash")


def hide(base: str) -> None:
    """The media folders of all profiles in Anki's data folder."""
    hide_folder = getattr(platform, "hide_folder", None)
    if hide_folder is None:
        return
    try:
        profiles = [e.path for e in os.scandir(base) if e.is_dir(follow_symlinks=False)]
    except OSError:
        return  # the first start
    for profile in profiles:
        for name in FOLDERS:
            folder = os.path.join(profile, name)
            try:
                if os.path.isdir(folder):
                    hide_folder(folder)
            except OSError:
                logger.exception("hiding %s", name)


def install() -> None:
    if getattr(platform, "hide_folder", None) is None:
        return
    import aqt
    from aqt import gui_hooks
    from aqt.qt import QAction, qconnect
    from aqt.utils import openFolder

    def hide_all() -> None:
        # a new profile's folders exist once it is open
        hide(aqt.mw.pm.base)

    def setup() -> None:
        action = QAction("Media Folder", aqt.mw)
        action.setObjectName("kiokuMediaFolder")
        qconnect(action.triggered, lambda: aqt.mw.col and openFolder(aqt.mw.col.media.dir()))
        aqt.mw.form.menuTools.addAction(action)
        hide_all()

    gui_hooks.main_window_did_init.append(setup)
    gui_hooks.profile_did_open.append(hide_all)
