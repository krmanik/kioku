"""AnkiDroid's card functions in the reviewer, for card templates written for
AnkiDroid (issue #37).

Anki's reviewer marks the page from the browser's user agent
(ts/reviewer/browser_selector.ts): in Android's WebView it gets the classes
"android mobile", as in AnkiDroid. Templates that tell the apps apart that
way, such as Eltaurus' Memrise templates, then call AnkiDroid's functions:
Enter in their typing field called showAnswer(), which was undefined here,
and nothing happened. These do what Anki's own buttons do; a card that
defines its own still replaces them (its scripts run after the page's).
"""

from __future__ import annotations

from typing import Any

from aqt import gui_hooks

# AnkiDroid's legacy card API (no AnkiDroidJS contract needed)
FUNCTIONS = r"""
<script>
(function () {
    function define(name, command) {
        if (typeof window[name] !== "function") {
            window[name] = function () { pycmd(command); };
        }
    }
    define("showAnswer", "ans");
    define("buttonAnswerEase1", "ease1");
    define("buttonAnswerEase2", "ease2");
    define("buttonAnswerEase3", "ease3");
    define("buttonAnswerEase4", "ease4");
})();
</script>
"""


def apply() -> None:
    gui_hooks.webview_will_set_content.append(_add_functions)


def _add_functions(web_content: Any, context: Any) -> None:
    from aqt.reviewer import Reviewer

    if isinstance(context, Reviewer):
        web_content.head += FUNCTIONS
