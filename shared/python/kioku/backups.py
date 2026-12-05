"""Backups that fit in memory (iOS).

Anki makes a backup by reading the whole collection file into memory first
(rslib collection/backup.rs, read_locked_db_file), then compressing that copy
to the backup file on a background thread. On an iPad with 3 GB of memory
and a large collection that allocation failed, and Rust aborts the process
when an allocation fails: Kioku closed whenever it made its automatic backup
(TestFlight 0.2.9 and 0.2.11 crash reports, iPad7,11).

Before Anki's backup, check that the copy fits: iOS's remaining memory for
the app (os_proc_available_memory) and a block of address space as large as
the file. A backup that doesn't fit is skipped; one asked for from the menu
reports why."""

from __future__ import annotations

import ctypes
import mmap
import os
import sys

# room left for everything else while the copy exists
MARGIN = 128 * 1024 * 1024


def available_memory() -> int | None:
    """Bytes the app can still use before iOS ends it; None elsewhere and
    when the app has no memory limit (the Simulator), where the call gives 0."""
    try:
        libc = ctypes.CDLL(None)
        fn = libc.os_proc_available_memory
    except (AttributeError, OSError):
        return None
    fn.restype = ctypes.c_size_t
    fn.argtypes = []
    return int(fn()) or None


def _address_space(size: int) -> bool:
    """Whether a block of size bytes can be mapped (not touched, so it costs
    no memory)."""
    try:
        block = mmap.mmap(-1, max(size, 1))
    except (OSError, ValueError, OverflowError):
        return False
    block.close()
    return True


def fits(size: int, available: int | None = None) -> bool:
    if available is None:
        available = available_memory()
    if available is not None and size + MARGIN > available:
        return False
    return _address_space(size)


def _megabytes(size: int) -> int:
    return (size + 1024 * 1024 - 1) // (1024 * 1024)


def install() -> None:
    if sys.platform != "ios":
        return
    from anki.collection import Collection

    original = Collection.create_backup

    def create_backup(self, *, backup_folder: str, force: bool, wait_for_completion: bool) -> bool:  # type: ignore[no-untyped-def]
        try:
            size = os.path.getsize(self.path)
        except OSError:
            size = 0
        if size and not fits(size):
            message = (
                f"Not enough memory for a backup of this collection ({_megabytes(size)} MB). "
                "Close other apps and try again, or export the collection instead."
            )
            print(f"Kioku: backup skipped: {message}")
            if force:
                raise Exception(message)
            return False
        return original(
            self,
            backup_folder=backup_folder,
            force=force,
            wait_for_completion=wait_for_completion,
        )

    Collection.create_backup = create_backup  # type: ignore[method-assign]
