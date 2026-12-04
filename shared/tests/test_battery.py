"""Wake-ups that cost battery on a phone (GitHub issue #35): AnkiConnect's
25 ms poll only runs while it has clients (kioku.ankiconnect), and Anki's 1 s
signal timer is stopped (kioku.patches)."""

from __future__ import annotations

import os
import socket
import sys
import time
import types

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import aqt.main
from aqt.qt import QApplication, QObject, QTimer

from kioku import ankiconnect, patches

app = QApplication.instance() or QApplication([])


def process(seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


class Server:
    """AnkiConnect's web.WebServer, as far as kioku.ankiconnect uses it."""

    def __init__(self) -> None:
        self.clients: list[socket.socket] = []
        self.sock: socket.socket | None = None
        self.listens = 0

    def listen(self) -> None:
        if self.sock is not None:
            self.sock.close()
        self.sock = socket.socket()
        self.sock.setblocking(False)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.listens += 1

    def advance(self) -> None:
        assert self.sock is not None
        try:
            client = self.sock.accept()[0]
            client.setblocking(False)
            self.clients.append(client)
        except BlockingIOError:
            pass
        still = []
        for client in self.clients:
            try:
                data = client.recv(100)
            except BlockingIOError:
                still.append(client)
                continue
            if data:
                client.sendall(b"pong")
            client.close()
        self.clients = still


class AnkiConnect:
    def __init__(self) -> None:
        self.server = Server()
        self.ticks = 0

    def startWebServer(self) -> None:
        self.server.listen()
        self.timer = QTimer()
        self.timer.timeout.connect(self.advance)
        self.timer.start(25)

    def advance(self) -> None:
        self.ticks += 1
        self.server.advance()


def ask(port: int) -> bytes:
    with socket.create_connection(("127.0.0.1", port), timeout=2) as s:
        s.setblocking(False)
        s.sendall(b"ping")
        s.shutdown(socket.SHUT_WR)
        end = time.time() + 2
        while time.time() < end:
            process(0.01)
            try:
                return s.recv(100)
            except BlockingIOError:
                pass
    return b""


def test_ankiconnect_polls_only_with_clients(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    ac = AnkiConnect()
    ac.startWebServer()
    monkeypatch.setitem(sys.modules, ankiconnect.MODULE, types.SimpleNamespace(ac=ac))
    ankiconnect._attach()
    ankiconnect._attach()  # a second hook call changes nothing
    assert not ac.timer.isActive()
    process(0.3)
    assert ac.ticks == 0

    assert ac.server.sock is not None
    assert ask(ac.server.sock.getsockname()[1]) == b"pong"
    process(0.2)
    assert not ac.timer.isActive()
    ticks = ac.ticks
    process(0.3)
    assert ac.ticks == ticks

    # AnkiConnect listens again (a new socket): the notifier follows it
    ac.server.listen()
    assert ask(ac.server.sock.getsockname()[1]) == b"pong"
    process(0.2)
    assert not ac.timer.isActive()


def test_unknown_ankiconnect_left_alone(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    ac = types.SimpleNamespace(server=types.SimpleNamespace(sock=object()), timer=QTimer())
    ac.timer.start(25)
    monkeypatch.setitem(sys.modules, ankiconnect.MODULE, types.SimpleNamespace(ac=ac))
    ankiconnect._attach()
    assert ac.timer.isActive()
    ac.timer.stop()


def test_signal_timer_stopped(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    class Main(QObject):
        def setup_timers(self) -> None:
            for ms, single in ((600000, False), (1000, False), (1000, True)):
                t = QTimer(self)
                t.setSingleShot(single)
                t.start(ms)

    monkeypatch.setattr(aqt.main, "AnkiQt", Main)
    patches._patch_timers()
    mw = Main()
    early = QTimer(mw)
    early.start(1000)  # not one of setup_timers'
    mw.setup_timers()
    active = sorted((t.interval(), t.isSingleShot()) for t in mw.findChildren(QTimer) if t.isActive())
    assert active == [(1000, False), (1000, True), (600000, False)]
    assert early.isActive()



def test_repaint_after_return(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from aqt.qt import QWidget, Qt, pyqtSignal

    class App(QObject):
        applicationStateChanged = pyqtSignal(Qt.ApplicationState)

    class Window(QWidget):
        paints = 0

        def paintEvent(self, event) -> None:  # type: ignore[no-untyped-def]
            self.paints += 1

    window = Window()
    window.show()
    process(0.2)
    window.paints = 0
    monkeypatch.setattr(patches, "REPAINT_AFTER_RETURN_MS", (10, 50))
    monkeypatch.setattr(QApplication, "applicationState", lambda: Qt.ApplicationState.ApplicationActive)
    fake = App()
    patches._repaint_after_return(fake)
    fake.applicationStateChanged.emit(Qt.ApplicationState.ApplicationInactive)
    process(0.2)
    assert window.paints == 0
    fake.applicationStateChanged.emit(Qt.ApplicationState.ApplicationActive)
    process(0.2)
    assert window.paints == 2
    # back in the background before a repaint is due: none
    monkeypatch.setattr(QApplication, "applicationState", lambda: Qt.ApplicationState.ApplicationSuspended)
    fake.applicationStateChanged.emit(Qt.ApplicationState.ApplicationActive)
    process(0.2)
    assert window.paints == 2
    window.close()
