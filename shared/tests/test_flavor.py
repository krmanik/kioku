"""Kioku RWKV (shared/rwkv.env) next to the regular app: its own app ID, link
scheme and releases page, written by shared/tools/prepare_site.sh."""

from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SHARED = os.path.join(ROOT, "shared")


def env(flavor: str) -> dict[str, str]:
    """shared/versions.env as the build scripts see it."""
    result = subprocess.run(
        ["bash", "-c", "set -a; source versions.env; env"],
        cwd=SHARED,
        env={"PATH": os.environ["PATH"], "KIOKU_FLAVOR": flavor},
        capture_output=True,
        text=True,
        check=True,
    )
    return dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)


def flavor_values(site: str | None) -> list[str]:
    code = "from kioku import flavor; print(flavor.SCHEME); print(flavor.RELEASES)"
    path = [os.path.join(SHARED, "python")] + ([site] if site else [])
    result = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, "PYTHONPATH": os.pathsep.join(path)},
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.split()


def test_regular_app_has_no_flavor() -> None:
    values = env("")
    assert not {"KIOKU_APP_ID", "KIOKU_SCHEME", "ANKI_REPO", "ANKI_WHEELS"} & set(values)
    assert flavor_values(None) == [
        "kioku",
        "https://github.com/krmanik/kioku/releases/latest",
    ]


def test_rwkv_app_values_reach_python(tmp_path) -> None:  # type: ignore[no-untyped-def]
    values = env("rwkv")
    assert values["KIOKU_APP_ID"] == "io.ankidesk.kioku.rwkv"
    # the step of prepare_site.sh that writes kioku_flavor.py
    with open(os.path.join(SHARED, "tools", "prepare_site.sh"), encoding="utf8") as f:
        step = re.search(r'^if \[ -n "\$\{KIOKU_FLAVOR:-\}" \]; then\n.*?^fi\n', f.read(), re.M | re.S)
    assert step
    subprocess.run(
        ["bash", "-euc", step[0]], env={**values, "SITE": str(tmp_path)}, check=True
    )
    assert flavor_values(str(tmp_path)) == [values["KIOKU_SCHEME"], values["KIOKU_RELEASES_URL"]]
    assert values["KIOKU_SCHEME"] == "kioku-rwkv"
    # /releases/latest is the regular app's
    assert "latest" not in values["KIOKU_RELEASES_URL"]


def test_both_apps_run_the_same_python_and_qt() -> None:
    regular, rwkv = env(""), env("rwkv")
    for key in ("PYTHON_VERSION", "QT_VERSION", "PYQT6_VERSION"):
        assert regular[key] == rwkv[key]


def test_packaging_replaces_what_it_expects() -> None:
    """android/tools/build.sh edits these lines of a copied package/."""
    with open(os.path.join(ROOT, "android/package/AndroidManifest.xml"), encoding="utf8") as f:
        manifest = f.read()
    assert manifest.count('android:scheme="kioku"') == 1
    assert 'android:label="Kioku"' in manifest
    with open(os.path.join(ROOT, "android/package/res/xml/shortcuts.xml"), encoding="utf8") as f:
        assert 'android:targetPackage="io.ankidesk.kioku"' in f.read()
    with open(os.path.join(ROOT, "ios/src/Info.plist.in"), encoding="utf8") as f:
        assert "<string>${KIOKU_SCHEME}</string>" in f.read()
