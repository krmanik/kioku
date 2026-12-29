"""kioku.mediafolder: iPhone Storage in iOS' Settings froze listing the media
folders of a big collection; they are hidden from it."""

from __future__ import annotations

import os
import stat
import sys

import pytest

from kioku import mediafolder


@pytest.fixture
def base(tmp_path):
    for profile in ("User 1", "Second"):
        for name in ("collection.media", "backups"):
            (tmp_path / profile / name).mkdir(parents=True)
    (tmp_path / "User 1" / "media.trash").mkdir()
    (tmp_path / "User 1" / "collection.media" / "a.jpg").write_text("x")
    (tmp_path / "prefs21.db").write_text("x")
    return tmp_path


def test_hides_only_the_media_folders_of_every_profile(base, platform, monkeypatch) -> None:
    hidden: list[str] = []
    monkeypatch.setattr(platform, "hide_folder", hidden.append, raising=False)
    mediafolder.hide(str(base))
    assert sorted(os.path.relpath(p, base) for p in hidden) == [
        "Second/collection.media", "User 1/collection.media", "User 1/media.trash",
    ]


def test_one_failure_does_not_stop_the_others(base, platform, monkeypatch) -> None:
    tried: list[str] = []

    def fail(path: str) -> None:
        tried.append(path)
        raise PermissionError(path)

    monkeypatch.setattr(platform, "hide_folder", fail, raising=False)
    mediafolder.hide(str(base))
    assert len(tried) == 3
    mediafolder.hide(str(base / "not there"))


def test_other_platforms_are_left_alone(base) -> None:
    mediafolder.hide(str(base))  # no hide_folder: Android, Termux, web
    assert mediafolder.install() is None


@pytest.mark.skipif(sys.platform != "darwin", reason="BSD file flags")
def test_ios_flag_keeps_path_files_and_other_flags(base) -> None:
    source = os.path.join(os.path.dirname(__file__), "..", "..", "ios", "python", "kioku_platform", "__init__.py")
    code = open(source).read()
    start = code.index("def hide_folder(")
    scope = {"os": os, "stat": stat}
    exec(code[start:code.index("\n\n\n", start)], scope)
    folder = str(base / "User 1" / "collection.media")
    os.chflags(folder, stat.UF_NODUMP)
    for _ in range(2):  # each start
        scope["hide_folder"](folder)
        assert os.stat(folder).st_flags == stat.UF_NODUMP | stat.UF_HIDDEN
    assert os.listdir(folder) == ["a.jpg"]
