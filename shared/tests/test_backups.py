"""kioku.backups: Anki copies the whole collection into memory for a backup;
on iOS a copy that doesn't fit is skipped instead of aborting the app
(TestFlight crashes on a 3 GB iPad with a large collection)."""

from __future__ import annotations

import types

import pytest
from anki.collection import Collection

from kioku import backups

MB = 1024 * 1024


def test_fits_by_available_memory() -> None:
    assert backups.fits(100 * MB, available=500 * MB)
    assert not backups.fits(400 * MB, available=500 * MB)  # margin for the rest


def test_no_memory_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    """The Simulator has no memory limit: os_proc_available_memory gives 0."""

    class Libc:
        os_proc_available_memory = staticmethod(lambda: 0)

    monkeypatch.setattr(backups.ctypes, "CDLL", lambda _name: Libc())
    assert backups.available_memory() is None
    assert backups.fits(100 * MB)


def test_fits_needs_address_space() -> None:
    assert not backups.fits(1 << 60, available=1 << 62)


@pytest.fixture
def patched(monkeypatch: pytest.MonkeyPatch, tmp_path):  # type: ignore[no-untyped-def]
    calls: list[bool] = []

    def original(self, *, backup_folder: str, force: bool, wait_for_completion: bool) -> bool:  # type: ignore[no-untyped-def]
        calls.append(force)
        return True

    monkeypatch.setattr(Collection, "create_backup", original)
    monkeypatch.setattr(backups.sys, "platform", "ios")
    backups.install()
    col_file = tmp_path / "collection.anki2"
    col_file.write_bytes(b"x" * 1000)
    col = types.SimpleNamespace(path=str(col_file))
    return col, calls, monkeypatch


def backup(col, force: bool) -> bool:  # type: ignore[no-untyped-def]
    return Collection.create_backup(col, backup_folder="b", force=force, wait_for_completion=False)


def test_backup_that_fits_runs(patched) -> None:  # type: ignore[no-untyped-def]
    col, calls, monkeypatch = patched
    monkeypatch.setattr(backups, "available_memory", lambda: 1 << 34)
    assert backup(col, force=False) is True
    assert calls == [False]


def test_automatic_backup_skipped(patched) -> None:  # type: ignore[no-untyped-def]
    col, calls, monkeypatch = patched
    monkeypatch.setattr(backups, "available_memory", lambda: backups.MARGIN)
    assert backup(col, force=False) is False
    assert calls == []


def test_backup_from_the_menu_says_why(patched) -> None:  # type: ignore[no-untyped-def]
    col, calls, monkeypatch = patched
    monkeypatch.setattr(backups, "available_memory", lambda: backups.MARGIN)
    with pytest.raises(Exception, match="Not enough memory for a backup"):
        backup(col, force=True)
    assert calls == []


def test_other_platforms_untouched(monkeypatch: pytest.MonkeyPatch) -> None:
    before = Collection.create_backup
    monkeypatch.setattr(backups.sys, "platform", "android")
    backups.install()
    assert Collection.create_backup is before
