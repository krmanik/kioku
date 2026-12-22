"""kioku.barsize: the top and bottom bars are measured again when their page
gets its width or its contents after Anki measured it (GitHub issue #26: a
blank area under the top bar, the answer buttons off the screen), and the
four answer buttons fit on a narrow phone.

The pages are laid out by desktop Qt WebEngine with Anki's own style sheets,
in a process of its own (kioku's stand-in has the same module names)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import types

import pytest

from kioku import barsize, webscripts

PAGES = r'''
import json, os, sys
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QEventLoop, QTimer, QUrl

job = json.load(sys.stdin)
app = QApplication(["test", "--disable-gpu"])


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def js(view, code):
    loop, out = QEventLoop(), []
    view.page().runJavaScript(code, lambda r: (out.append(r), loop.quit()))
    QTimer.singleShot(5000, loop.quit)
    loop.exec()
    return out[0] if out else None


results = {}
for name, page in job.items():
    view = QWebEngineView()
    view.resize(page["width"], 300)
    loop = QEventLoop()
    view.loadFinished.connect(loop.quit)
    view.setHtml(page["html"], QUrl("http://127.0.0.1/"))
    view.show()
    QTimer.singleShot(10000, loop.quit)
    loop.exec()
    steps = []
    for code in page["steps"]:
        js(view, code)
        # size observers run with a frame: two, so that one has run them all
        js(view, "window.frames2 = 0; requestAnimationFrame(() =>"
                 " requestAnimationFrame(() => { window.frames2 = 1; })); 0")
        for _ in range(250):
            if js(view, "window.frames2"):
                break
            wait(20)
        steps.append(json.loads(js(view, page["read"]) or "null"))
    results[name] = steps
    view.close()
print("RESULT" + json.dumps(results))
'''

READ = """JSON.stringify({asked: window.asked.splice(0),
    height: document.documentElement.offsetHeight,
    min: document.body.style.minHeight,
    room: document.documentElement.clientWidth,
    buttons: [...document.querySelectorAll('[data-ease]')].map(b => {
        var r = b.getBoundingClientRect(); return [r.left, r.right]; })})"""

LINKS = "".join(f"<a class=hitem href=#>{t}</a>\n" for t in ("Decks", "Add", "Browse", "Stats", "Sync"))
TOP = f"<div class='header'><div class='left-tray'></div><div class='toolbar'>{LINKS}</div><div class='right-tray'></div></div>"
# Reviewer._bottomHTML, before the card comes
BOTTOM = """<center id=outer><table id=innertable width=100% cellspacing=0 cellpadding=0><tr>
<td align=start valign=top class=stat><button>Edit</button></td>
<td align=center valign=top id=middle></td>
<td align=end valign=top class=stat><button>More</button></td></tr></table></center>"""
SHOW_ANSWER = ("<table cellpadding=0><tr><td class=stat2 align=center><button id=ansbut>Show Answer"
               "<span class=stattxt>1 + 2 + 3</span></button></td></tr></table>")
ANSWERS = "<center><table cellpadding=0 cellspacing=0><tr>" + "".join(
    f"<td align=center><button data-ease={i}>{t}<span class=nobold>&lt;10m</span></button></td>"
    for i, t in enumerate(("Again", "Hard", "Good", "Easy"), 1)
) + "</tr></table></center>"


def _html(body: str, sheet: str, bar: str) -> str:
    import _aqt

    css = os.path.join(list(_aqt.__path__)[0], "data", "web", "css")
    styles = ""
    for name in ("webview.css", sheet):
        with open(os.path.join(css, name), encoding="utf-8") as f:
            styles += f"<style>{f.read()}</style>"
    return webscripts.with_viewport(
        f"<!doctype html><html><head>{styles}</head><body class='fancy'>{body}"
        "<script>window.asked = []; window.pycmd = function (m) { asked.push(m); };</script>"
        f"<script>{barsize.watch_js(bar)}</script></body></html>"
    )


def _middle(html: str) -> str:
    return f"document.getElementById('middle').innerHTML = {json.dumps(html)}"


@pytest.fixture(scope="module")
def pages() -> dict:
    top = _html(TOP, "toolbar.css", "top")
    bottom = _html(BOTTOM, "reviewer-bottom.css", "bottom")
    job = {
        "top": {"html": top, "width": 360, "read": READ, "steps": [
            "0",
            # Anki gives the page the main view's height (TopWebView.resizeEvent)
            "document.body.style.minHeight = '250px'",
            # Android: no width yet, then the bar's
            "document.documentElement.style.width = '0px'; document.body.style.minHeight = '0px'",
            "document.documentElement.style.width = ''",
        ]},
        "tall": {"html": _html("<div style='height: 100vh'></div><p>x</p>", "toolbar.css", "top"),
                 "width": 360, "read": READ,
                 "steps": ["0"] + ["document.body.firstElementChild.style.height ="
                                   " document.body.firstElementChild.offsetHeight + 5 + 'px'"] * 15},
        "review": {"html": bottom, "width": 360, "read": READ, "steps": [
            "0", _middle(SHOW_ANSWER), _middle(ANSWERS), _middle(SHOW_ANSWER)]},
    }
    for width in (320, 360, 375, 393, 430):
        job[f"answers {width}"] = {"html": bottom, "width": width, "read": READ, "steps": [_middle(ANSWERS)]}
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "QTWEBENGINE_DISABLE_SANDBOX": "1"}
    env.pop("PYTHONPATH", None)
    run = subprocess.run([sys.executable, "-c", PAGES], input=json.dumps(job), text=True,
                         capture_output=True, env=env, timeout=90)
    line = next((x for x in run.stdout.splitlines() if x.startswith("RESULT")), None)
    assert line, f"no result: {run.returncode} {run.stderr[-2000:]}"
    return json.loads(line[len("RESULT"):])


def test_top_bar_measured_again_once_it_has_its_width(pages) -> None:  # type: ignore[no-untyped-def]
    shown, min_height, no_width, width = pages["top"]
    assert shown["asked"] == ["kioku:bar-size:top"]
    # Anki's min-height is not the contents', and stays
    assert min_height["asked"] == [] and min_height["min"] == "250px"
    assert no_width["height"] > 2 * shown["height"]
    assert width["asked"] == ["kioku:bar-size:top"]
    assert width["height"] == shown["height"]


def test_review_bar_measured_again_once_the_card_is_there(pages) -> None:  # type: ignore[no-untyped-def]
    empty, question, answer, next_question = pages["review"]
    # Edit and More are hidden on a phone: nothing but the bar's border
    assert empty["height"] < 5
    assert question["asked"] == ["kioku:bar-size:bottom"]
    assert question["height"] > 50
    # the same height for every card: the page above must not move
    assert answer["height"] <= question["height"]
    assert answer["asked"] == [] and next_question["asked"] == []


def test_contents_that_grow_with_the_bar_stop_asking(pages) -> None:  # type: ignore[no-untyped-def]
    assert sum(len(step["asked"]) for step in pages["tall"]) == 10


@pytest.mark.parametrize("width", [320, 360, 375, 393, 430])
def test_answer_buttons_fit(pages, width: int) -> None:  # type: ignore[no-untyped-def]
    step = pages[f"answers {width}"][0]
    buttons = step["buttons"]
    assert len(buttons) == 4 and step["room"] == width
    assert buttons[0][0] >= 0 and buttons[-1][1] <= width, buttons
    assert all(a[1] < b[0] for a, b in zip(buttons, buttons[1:])), buttons


class Bar:
    def __init__(self, hidden: bool = False) -> None:
        self.hidden = hidden
        self.measured = 0

    def adjustHeightToFit(self) -> None:
        self.measured += 1


def test_message_measures_the_bar(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    mw = types.SimpleNamespace(toolbarWeb=Bar(), bottomWeb=Bar())
    monkeypatch.setattr(barsize.aqt, "mw", mw, raising=False)
    monkeypatch.setattr(barsize.sip, "isdeleted", lambda _w: False)
    send = lambda text: barsize._on_message((False, None), text, None)  # noqa: E731
    assert send("kioku:bar-size:top") == (True, None)
    assert (mw.toolbarWeb.measured, mw.bottomWeb.measured) == (1, 0)
    send("kioku:bar-size:bottom")
    assert mw.bottomWeb.measured == 1
    # hidden during review: 1 px tall until Anki shows it
    mw.bottomWeb.hidden = True
    assert send("kioku:bar-size:bottom") == (True, None)
    assert mw.bottomWeb.measured == 1
    assert send("ans") == (False, None)
