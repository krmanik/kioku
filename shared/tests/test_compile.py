"""Every Python file the apps ship compiles. Most host tests import only part
of the kioku package, so a syntax error in a module nothing here imports
(patches.py once had a stray indent) was found only when the app failed to
start on the phone."""

from __future__ import annotations

import os

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
DIRS = ("shared/python", "ios/python", "android/python", "web/python", "termux/rootfs-overlay")


def _sources() -> list[str]:
    found = []
    for d in DIRS:
        for dirpath, _, files in os.walk(os.path.join(ROOT, d)):
            found += [os.path.join(dirpath, f) for f in files if f.endswith(".py")]
    return sorted(found)


@pytest.mark.parametrize("path", _sources(), ids=lambda p: os.path.relpath(p, ROOT))
def test_compiles(path: str) -> None:
    with open(path, encoding="utf-8") as f:
        compile(f.read(), path, "exec")
