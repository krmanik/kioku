"""The top and bottom bars follow the size of their pages.

Anki measures a bar's page once, when it draws the bar or changes the
screen, and fixes the bar at that height. On a phone that can be too early
(GitHub issue #26):

- The native web view gets its width after the page has loaded. The top bar,
  measured at no width, had one link per row: 201 px instead of 64, a blank
  area above the card.
- Kioku RWKV's fork fills the review screen's bottom bar after the
  measurement, and below 583 px reviewer-bottom.css hides the Edit and More
  buttons, so the bar was still empty: only its border and the gesture bar's
  padding were left, and the answer buttons were off the screen.

A script in both pages asks for another measurement when the page's width
changes or its contents grow. A page that got shorter keeps its bar (the
answer buttons need 4 px less than Show Answer, and the card would move with
each tap); Anki measures again on the next screen.
"""

from __future__ import annotations

from typing import Any

import aqt
from aqt import gui_hooks
from aqt.qt import sip
from PyQt6.QtWebEngineCore import QWebEngineScript

COMMAND = "kioku:bar-size:"
SCRIPT = "kioku-bar-size"
BARS = {"top": "toolbarWeb", "bottom": "bottomWeb"}

WATCH = r"""
(function () {
    if (window.__kiokuBarSize || !window.ResizeObserver || !document.body) return;
    window.__kiokuBarSize = true;
    var root = document.documentElement, body = document.body;
    var width = -1, tallest = 0, asked = 0;
    // what Anki measures: without the main view's height, which it gives the
    // top bar's page as a min-height
    function needed() {
        var min = body.style.minHeight;
        body.style.minHeight = "0px";
        var height = root.offsetHeight;
        body.style.minHeight = min;
        return height;
    }
    // Not compared with the window's height: the native view follows the
    // bar's size later (Android: up to a second)
    function check() {
        if (!window.pycmd) return;  // Anki measures once it is there
        var height = needed();
        if (root.offsetWidth !== width) {
            width = root.offsetWidth;
            tallest = asked = 0;
        }
        // contents as tall as the window (100vh) would grow with the bar
        if (height <= tallest || asked >= 10) return;
        tallest = height;
        asked++;
        pycmd("__COMMAND__");
    }
    // the contents, not the page: its min-height hides their changes
    var sizes = new ResizeObserver(check);
    function watch() {
        for (var i = 0; i < body.children.length; i++) sizes.observe(body.children[i]);
    }
    watch();
    new MutationObserver(watch).observe(body, {childList: true});
})();
"""


def apply() -> None:
    gui_hooks.webview_did_receive_js_message.append(_on_message)
    gui_hooks.main_window_did_init.append(_install)


def watch_js(bar: str) -> str:
    return WATCH.replace("__COMMAND__", COMMAND + bar)


def _install() -> None:
    for bar, name in BARS.items():
        web = getattr(aqt.mw, name)
        script = QWebEngineScript()
        script.setName(SCRIPT)
        script.setSourceCode(watch_js(bar))
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        script.setRunsOnSubFrames(False)
        web.page().scripts().insert(script)
        # the page shown now
        web.eval(watch_js(bar))


def _on_message(handled: tuple[bool, Any], message: str, context: Any) -> tuple[bool, Any]:
    if not message.startswith(COMMAND):
        return handled
    web = getattr(aqt.mw, BARS.get(message[len(COMMAND):], ""), None)
    # Anki hides the bottom bar by making it 1 px tall and measures it itself
    # when it comes back (Preferences › Hide bottom bar during review)
    if web is not None and not sip.isdeleted(web):
        if web is not aqt.mw.bottomWeb or not getattr(web, "hidden", False):
            web.adjustHeightToFit()
    return (True, None)
