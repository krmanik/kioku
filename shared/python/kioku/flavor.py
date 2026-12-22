"""What differs between Kioku and Kioku RWKV, the separate app on the
FSRS-7/RWKV fork of Anki (shared/rwkv.env): prepare_site.sh writes that app's
values to kioku_flavor.py; without it these are the regular app's."""

from __future__ import annotations

try:
    import kioku_flavor as _flavor  # type: ignore[import-not-found]
except ImportError:
    _flavor = None

SCHEME: str = getattr(_flavor, "SCHEME", "kioku")
RELEASES: str = getattr(
    _flavor, "RELEASES", "https://github.com/krmanik/kioku/releases/latest"
)
