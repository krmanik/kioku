"""Choosing files on Android: the system picker returns content:// URIs,
which Python cannot open, so KiokuBridge copies the chosen files into the
app's cache and reports their paths.

If Android destroyed Kioku's activity (or the process) while the picker was
open, Kioku restarts and the paths wait in pending-pick.json
(KiokuPickActivity.java); an import is then resumed once the profile is open
(GitHub issue #38)."""

from __future__ import annotations

import json
import os
import time

from PyQt6.QtCore import QEventLoop

from . import bridge

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "svg", "bmp", "tif", "tiff", "heic", "avif"}

_state: dict = {}


def _on_picked(event: dict) -> None:
    _state["paths"] = event.get("paths", [])
    loop = _state.get("loop")
    if loop is not None:
        loop.quit()


bridge.listen("picked", _on_picked)


def pick_files(name_filter: str = "*", multi: bool = False, key: str | None = None) -> list[str]:
    exts = {
        part.lstrip("*.").lower()
        for part in name_filter.replace("(", " ").replace(")", " ").replace(";", " ").split()
        if part.startswith("*.")
    }
    mime = "image/*" if exts and exts <= IMAGE_EXTENSIONS else "*/*"
    loop = QEventLoop()
    _state.update(loop=loop, paths=[])
    bridge.call("pickFiles", multi=multi, mime=mime, key=key or "")
    loop.exec()
    _state["loop"] = None
    return list(_state.get("paths", []))


def save_path(file_name: str) -> str:
    """Exports go to Exports/ in the app's external files folder."""
    from . import documents_dir

    folder = os.path.join(documents_dir(), "Exports")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, file_name)


PENDING_PICK = os.path.join(os.path.expanduser("~"), "pending-pick.json")
# older ones are from a start long gone: the user moved on
PENDING_PICK_MAX_AGE = 30 * 60


def take_pending_pick() -> dict | None:
    """The files picked while Kioku restarted, once."""
    try:
        with open(PENDING_PICK, encoding="utf8") as f:
            pick = json.load(f)
    except (OSError, ValueError):
        return None
    finally:
        try:
            os.remove(PENDING_PICK)
        except OSError:
            pass
    if not isinstance(pick, dict) or time.time() - pick.get("time", 0) > PENDING_PICK_MAX_AGE:
        return None
    paths = [p for p in pick.get("paths", []) if isinstance(p, str) and os.path.exists(p)]
    return {"paths": paths, "key": pick.get("key", "")} if paths else None


def resume_import() -> bool:
    """Import a file picked for File › Import while Kioku restarted.
    Whether there was one."""
    pick = take_pending_pick()
    if pick is None or pick["key"] != "import":
        return False
    import aqt
    from aqt.import_export.importing import import_file
    from PyQt6.QtCore import QTimer

    def run() -> None:
        for path in pick["paths"]:
            import_file(aqt.mw, path)

    # after the main window has shown the decks
    QTimer.singleShot(500, run)
    return True


def resume_pending_import() -> None:
    from aqt import gui_hooks

    gui_hooks.profile_did_open.append(resume_import)
