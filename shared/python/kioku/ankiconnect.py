"""AnkiConnect (2055492159) polls its server socket every 25 ms, 40 wake-ups a
second for as long as the app runs, even with no other app talking to it. On
a phone that keeps the CPU from idling. Here its timer only runs while it has
clients; a socket notifier on the listening socket starts it again when the
next connection arrives.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

from aqt import gui_hooks
from aqt.qt import QSocketNotifier

logger = logging.getLogger("kioku.ankiconnect")

MODULE = "2055492159"


def install() -> None:
    gui_hooks.main_window_did_init.append(_attach)
    gui_hooks.profile_did_open.append(_attach)


def _attach() -> None:
    ac = getattr(sys.modules.get(MODULE), "ac", None)
    server = getattr(ac, "server", None)
    timer = getattr(ac, "timer", None)
    if timer is None or getattr(server, "sock", None) is None:
        return
    if getattr(timer, "_kioku_idle", False):
        return
    if not all(hasattr(x, a) for x, a in ((ac, "advance"), (server, "clients"), (server, "listen"))):
        logger.info("unknown AnkiConnect version, polling left as is")
        return
    try:
        _Idle(ac, server, timer)
    except Exception:
        logger.exception("cannot make AnkiConnect idle")


class _Idle:
    def __init__(self, ac: Any, server: Any, timer: Any) -> None:
        self.ac, self.server, self.timer = ac, server, timer
        self.notifier: QSocketNotifier | None = None
        timer._kioku_idle = self
        # runs after AnkiConnect's own advance (connected before)
        timer.timeout.connect(self._after_tick)
        listen = server.listen

        def relisten(*args: Any, **kwargs: Any) -> Any:
            result = listen(*args, **kwargs)
            self._watch()
            return result

        server.listen = relisten
        self._watch()
        self._after_tick()

    def _watch(self) -> None:
        if self.notifier is not None:
            self.notifier.setEnabled(False)
            self.notifier.deleteLater()
            self.notifier = None
        sock = self.server.sock
        if sock is None:
            # closed: poll as AnkiConnect does until it listens again
            self.timer.start()
            return
        self.notifier = QSocketNotifier(sock.fileno(), QSocketNotifier.Type.Read)
        self.notifier.activated.connect(self._wake)

    def _wake(self) -> None:
        if not self.timer.isActive():
            self.timer.start()
        self.ac.advance()

    def _after_tick(self) -> None:
        if self.server.sock is not None and not self.server.clients:
            self.timer.stop()
