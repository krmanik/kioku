"""The three apps' icons (shared/tools/make_icon.py): the files are what the
script writes, and every app has its own."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("make_icon", ROOT / "shared/tools/make_icon.py")
make_icon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_icon)


@pytest.mark.parametrize("name", make_icon.TEXTS)
def test_generated_file_is_current(name: str) -> None:
    assert (ROOT / name).read_text() == make_icon.TEXTS[name], "run shared/tools/make_icon.py"


def test_every_app_has_its_own_icon() -> None:
    foregrounds = [(ROOT / app / "res/drawable/ic_launcher_foreground.xml").read_text()
                   for app in ("android/package", "android/package-rwkv", "termux/app/src/main")]
    assert len(set(foregrounds)) == 3
    icons = [(ROOT / name).read_bytes() for name in make_icon.PNGS if "ios/" in name]
    assert len(icons) == 2 and icons[0] != icons[1]


def test_rwkv_icon_is_in_the_ios_catalog() -> None:
    env = (ROOT / "shared/rwkv.env").read_text()
    name = re.search(r"^KIOKU_APPICON=(.*)$", env, re.M)[1]
    folder = ROOT / f"ios/res/Assets.xcassets/{name}.appiconset"
    for image in json.loads((folder / "Contents.json").read_text())["images"]:
        assert (folder / image["filename"]).stat().st_size > 1000
    # App Store Connect refuses an icon with transparency: color type 2 is RGB
    assert (folder / "icon-1024.png").read_bytes()[25] == 2
