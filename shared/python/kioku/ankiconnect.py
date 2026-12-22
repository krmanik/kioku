"""AnkiConnect (2055492159) polls its server socket every 25 ms, 40 wake-ups a
second for as long as the app runs, even with no other app talking to it. On
a phone that keeps the CPU from idling. Here its timer only runs while it has
clients; a socket notifier on the listening socket starts it again when the
next connection arrives.

iOS also reclaims the listening socket of an app it suspends. That socket
then reports a waiting connection for ever, but accept() has none (EAGAIN):
the notifier fired without a pause, each time with an error in the log, and
other apps got no answer until Kioku was restarted. AnkiConnect listens
again when that happens.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

from aqt import gui_hooks
from aqt.qt import QSocketNotifier, QTimer

logger = logging.getLogger("kioku.ankiconnect")

MODULE = "2055492159"

# wait before listening again after the socket died, and after that failed
RELISTEN_MS = 200
RETRY_MS = 5000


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
    needed = [(ac, "advance")]
    needed += [(server, a) for a in ("clients", "listen", "close", "acceptClients")]
    if not all(hasattr(x, a) for x, a in needed):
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
        self.failures = 0
        timer._kioku_idle = self
        # runs after AnkiConnect's own advance (connected before)
        timer.timeout.connect(self._after_tick)
        listen = server.listen

        def relisten(*args: Any, **kwargs: Any) -> Any:
            result = listen(*args, **kwargs)
            self._watch()
            return result

        server.listen = relisten
        accept = server.acceptClients

        def accept_clients() -> None:
            try:
                accept()
            except OSError as exc:
                self._accept_failed(exc)
            else:
                self.failures = 0

        server.acceptClients = accept_clients
        self._watch()
        self._after_tick()

    def _accept_failed(self, exc: OSError) -> None:
        self.failures += 1
        if self.failures < 2:
            # a client that hung up before it was accepted
            return
        logger.warning("AnkiConnect's socket is dead (%s), listening again", exc)
        self.failures = 0
        self._unwatch()
        self.server.close()
        self.timer.stop()
        QTimer.singleShot(RELISTEN_MS, self._listen_again)

    def _listen_again(self) -> None:
        if self.server.sock is not None:
            return
        try:
            self.server.listen()
        except OSError as exc:
            logger.warning("AnkiConnect cannot listen: %s", exc)
            self.server.close()
            QTimer.singleShot(RETRY_MS, self._listen_again)
            return
        self._after_tick()

    def _unwatch(self) -> None:
        if self.notifier is not None:
            self.notifier.setEnabled(False)
            self.notifier.deleteLater()
            self.notifier = None

    def _watch(self) -> None:
        self._unwatch()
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
