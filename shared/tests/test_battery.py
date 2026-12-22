"""Wake-ups that cost battery on a phone (GitHub issue #35): AnkiConnect's
25 ms poll only runs while it has clients (kioku.ankiconnect), and Anki's 1 s
signal timer is stopped (kioku.patches)."""

from __future__ import annotations

import os
import select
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

    def close(self) -> None:
        if self.sock is not None:
            self.sock.close()
            self.sock = None
        for client in self.clients:
            client.close()
        self.clients = []

    def advance(self) -> None:
        if self.sock is not None:
            self.acceptClients()
            self.advanceClients()

    def acceptClients(self) -> None:
        if not select.select([self.sock], [], [], 0)[0]:
            return
        assert self.sock is not None
        client = self.sock.accept()[0]
        client.setblocking(False)
        self.clients.append(client)

    def advanceClients(self) -> None:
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


class DeadSocket:
    """A listening socket iOS reclaimed: always readable, nothing to accept."""

    def __init__(self, sock: socket.socket) -> None:
        self.sock = sock
        self.accepts = 0
        self.waiting = socket.create_connection(sock.getsockname())

    def fileno(self) -> int:
        return self.sock.fileno()

    def accept(self) -> None:
        self.accepts += 1
        raise BlockingIOError(35, "Resource temporarily unavailable")

    def close(self) -> None:
        self.waiting.close()
        self.sock.close()


def test_ankiconnect_listens_again_when_its_socket_died(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    errors: list[object] = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args[1]))
    monkeypatch.setattr(ankiconnect, "RETRY_MS", 100)
    ac = AnkiConnect()
    ac.startWebServer()
    # the first attempt to listen again fails too: tried once more
    listen = ac.server.listen
    fail = [True]

    def flaky() -> None:
        listen()
        if fail:
            fail.pop()
            raise OSError(48, "Address already in use")

    ac.server.listen = flaky  # type: ignore[method-assign]
    monkeypatch.setitem(sys.modules, ankiconnect.MODULE, types.SimpleNamespace(ac=ac))
    ankiconnect._attach()
    assert ac.server.sock is not None
    dead = DeadSocket(ac.server.sock)
    ac.server.sock = dead  # type: ignore[assignment]
    process(0.8)
    assert errors == []
    assert dead.accepts == 2
    assert not fail and ac.server.listens == 3
    assert ac.server.sock is not dead
    assert ask(ac.server.sock.getsockname()[1]) == b"pong"
    process(0.2)
    assert not ac.timer.isActive()


def test_one_failed_accept_keeps_the_socket(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    ac = AnkiConnect()
    ac.startWebServer()
    monkeypatch.setitem(sys.modules, ankiconnect.MODULE, types.SimpleNamespace(ac=ac))
    accept = ac.server.acceptClients
    fail = [True]

    def once() -> None:
        if fail:
            fail.pop()
            raise ConnectionAbortedError(53, "Software caused connection abort")
        accept()

    ac.server.acceptClients = once  # type: ignore[method-assign]
    ankiconnect._attach()
    sock = ac.server.sock
    assert sock is not None
    assert ask(sock.getsockname()[1]) == b"pong"
    assert ac.server.sock is sock
    assert ac.server.listens == 1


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



def test_repaint_after_return() -> None:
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
    fake = App()
    patches._repaint_after_return(fake)
    fake.applicationStateChanged.emit(Qt.ApplicationState.ApplicationInactive)
    fake.applicationStateChanged.emit(Qt.ApplicationState.ApplicationSuspended)
    process(0.2)
    assert window.paints == 0
    # one repaint, right away
    fake.applicationStateChanged.emit(Qt.ApplicationState.ApplicationActive)
    assert window.paints == 1
    process(0.2)
    assert window.paints == 1
    window.close()
