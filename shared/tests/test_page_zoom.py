"""The viewport ZOOM_JS gives a zoomed page (kioku.webscripts). Android's
WebView takes one with a scale but no width for a desktop page, 980px wide
(found with GitHub issue #26); iOS works the zoomed width out itself."""

from __future__ import annotations

import json
import subprocess

from kioku import webscripts

PAGE = r"""
global.window = global;
let resized = () => {};
window.addEventListener = (type, f) => { if (type === "resize") resized = f; };
const attributes = {};
const meta = {content: %s, removed: false, remove() { this.removed = true; },
  getAttribute: (k) => k in attributes ? attributes[k] : null,
  setAttribute: (k, v) => { attributes[k] = v; }};
global.document = {head: {}, querySelector: () => meta};
%s
window.outerWidth = 360;
const seen = [];
%s
resized(); window.outerWidth = 792; resized(); seen.push(meta.content);
%s
resized(); seen.push(meta.content);
console.log(JSON.stringify(seen));
"""
OWN = "width=device-width, initial-scale=1"


def _viewports(factors: list[float], android: bool, own: str = OWN) -> list[str]:
    steps = "".join(f"{webscripts.zoom_js(f)}; seen.push(meta.content);\n" for f in factors)
    code = PAGE % (json.dumps(own), "window.kiokuAndroid = {};" if android else "",
                   steps, webscripts.zoom_js(1.0))
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def test_android_page_gets_the_views_width() -> None:
    assert _viewports([1.3, 0.8], android=True) == [
        "width=277, initial-scale=1.3",
        "width=450, initial-scale=0.8",
        # rotated
        "width=990, initial-scale=0.8",
        # back at 100%: the page's own, and a rotation leaves it alone
        OWN,
    ]


def test_ios_page_has_no_width() -> None:
    assert _viewports([1.3], android=False) == ["initial-scale=1.3"] * 2 + [OWN]


def test_page_limits_scale_along() -> None:
    own = "width=device-width, initial-scale=1, maximum-scale=2"
    assert _viewports([1.5], android=True, own=own)[0] == "width=240, initial-scale=1.5, maximum-scale=3"
