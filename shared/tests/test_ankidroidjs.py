"""kioku.ankidroidjs: in Android's WebView Anki's reviewer page gets the
classes "android mobile", so card templates written for AnkiDroid call its
functions. Eltaurus' Memrise templates call showAnswer() on Enter in their
typing field: it was undefined, and Enter did nothing (issue #37)."""

from __future__ import annotations

import json
import shutil
import subprocess
import types

import pytest
from aqt.reviewer import Reviewer

from kioku import ankidroidjs


def _head(context: object) -> str:
    content = types.SimpleNamespace(head="")
    ankidroidjs._add_functions(content, context)
    return content.head


def test_only_the_reviewer_gets_them() -> None:
    assert "showAnswer" in _head(Reviewer.__new__(Reviewer))
    assert _head(object()) == ""


def _run(before: str, calls: str) -> list[str]:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node not installed")
    script = ankidroidjs.FUNCTIONS.replace("<script>", "").replace("</script>", "")
    code = (
        "const window = globalThis; const sent = [];"
        "globalThis.pycmd = (c) => sent.push(c);"
        f"{before}\n{script}\n{calls}\n"
        "console.log(JSON.stringify(sent));"
    )
    out = subprocess.run([node, "-e", code], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_they_send_what_anki_s_buttons_send() -> None:
    calls = "showAnswer(); buttonAnswerEase1(); buttonAnswerEase2(); buttonAnswerEase3(); buttonAnswerEase4();"
    assert _run("", calls) == ["ans", "ease1", "ease2", "ease3", "ease4"]


def test_a_function_already_there_is_kept() -> None:
    before = "globalThis.showAnswer = () => sent.push('own');"
    assert _run(before, "showAnswer();") == ["own"]
