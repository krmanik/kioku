"""Android keyboards gave the type-answer field the action "Next" when
something focusable followed it, so Enter moved the focus instead of
checking the answer (GitHub issue #37, kioku.patches)."""

from __future__ import annotations

import aqt.reviewer

from kioku import patches


def test_type_answer_enter_key(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    html = '<input type=text id=typeans onkeypress="_typeAnsPress();">'

    class Reviewer:
        def typeAnsQuestionFilter(self, buf: str) -> str:
            return buf.replace("[[type:Front]]", html)

    monkeypatch.setattr(aqt.reviewer, "Reviewer", Reviewer)
    patches._patch_type_answer()
    out = Reviewer().typeAnsQuestionFilter("<b>q</b>[[type:Front]]")
    assert 'id=typeans enterkeyhint=go onkeypress="_typeAnsPress();"' in out
