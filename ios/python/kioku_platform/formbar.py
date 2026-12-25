"""WebKit's bar (^ v and a check mark) above the iPhone's keyboard.

It takes 68 points of a phone's screen while a field of the editor is typed
in (GitHub issue #46). WebKit asks its content view for the bar
(inputAccessoryView); a page may turn it down (WebView.on_form_bar), which
Kioku does where its title bar has a button that closes the keyboard: the
bar's check mark was the only way to close it in the Add and Edit windows.
Number and phone pads keep the bar, they have no Return key. On iPad there is
no such bar.
"""

from __future__ import annotations

import logging
from ctypes import c_long, c_void_p
from typing import Any

from rubicon.objc import SEL, ObjCInstance
from rubicon.objc.runtime import objc_id, send_message

from . import keys

logger = logging.getLogger("kioku.formbar")

GETTER = "inputAccessoryView"
# Not textInputTraits: with asynchronous text interactions WebKit takes a call
# of it as a bug and ends the app (RELEASE_ASSERT; seen on iOS 18.5, 18.7 and
# 26.2, not on 26.4 and 27). Python can't catch that.
TRAITS = "extendedTextInputTraits"
# UIKeyboardType: NumberPad, PhonePad, DecimalPad, ASCIICapableNumberPad
PADS = (4, 5, 8, 11)


def _is_pad(content: Any) -> bool:
    if not content.respondsToSelector_(SEL(TRAITS)):
        return True  # unknown: keep the bar
    traits = send_message(content, TRAITS, restype=objc_id, argtypes=[])
    if not traits.value:
        return True  # unknown: keep the bar
    kind = send_message(ObjCInstance(traits), "keyboardType", restype=c_long, argtypes=[])
    return kind in PADS


def _accessory(content: int, cmd: int) -> int | None:
    bar = keys._originals[GETTER](content, cmd)
    if not bar:
        return bar
    try:
        from .webview import _owner, prop

        view = ObjCInstance(c_void_p(content))
        # WKContentView, in the web view's scroll view
        owner = _owner(prop(prop(view, "superview"), "superview"))
        if owner is not None and not owner.on_form_bar() and not _is_pad(view):
            return None
    except Exception:
        logger.exception("form bar")
    return bar


def install() -> None:
    keys._replace(b"WKContentView", GETTER, keys._GETTER, _accessory)
