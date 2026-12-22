#!/bin/bash
# Assemble the site-packages that the iOS and native Android apps bundle:
# Anki's Python packages (from the PyPI wheels: aqt is pure Python with the
# web assets compiled, anki's wheel is only used for its Python files), the
# pure-Python dependencies, and the Python halves of orjson and markupsafe
# (their native parts are built into the app or not needed).
# With ANKI_WHEELS=source (Kioku RWKV, shared/rwkv.env) aqt and anki are
# built from the Anki checkout next to <sdist dir> instead.
# Usage: prepare_site.sh <python with pip> <sdist dir> <output dir>
set -euo pipefail
SHARED=$(cd "$(dirname "$0")/.." && pwd)
source "$SHARED/versions.env"
PYTHON=$1
SDIST=$2
SITE=$3
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
rm -rf "$SITE" && mkdir -p "$SITE"

grep -vE '^(orjson|rpds-py|markupsafe)==|^ *#' "$SHARED/requirements.txt" > "$TMP/pure.txt"
if [ -n "${KIOKU_EXTRA_REQUIREMENTS:-}" ]; then
    # a package in both files: the extra file's version
    grep -vE '^ *#' "$SHARED/$KIOKU_EXTRA_REQUIREMENTS" > "$TMP/extra.txt"
    sed 's/==.*/==/; s/^/^/' "$TMP/extra.txt" > "$TMP/names.txt"
    grep -vf "$TMP/names.txt" "$TMP/pure.txt" | cat - "$TMP/extra.txt" > "$TMP/both.txt"
    mv "$TMP/both.txt" "$TMP/pure.txt"
fi
if [ "${ANKI_WHEELS:-pypi}" = source ]; then
    mkdir -p "$TMP/anki"
    WHEELS=$("$SHARED/tools/anki_wheels.sh" "$(dirname "$SDIST")/${ANKI_SRC_NAME:-anki}")
    cp "$WHEELS"/aqt-*.whl "$WHEELS"/anki-*.whl "$TMP/anki/"
    AQT=
else
    "$PYTHON" -m pip download -q --no-deps --only-binary :all: \
        --platform manylinux_2_35_x86_64 -d "$TMP/anki" "anki==$ANKI_PY_VERSION"
    AQT="aqt==$ANKI_PY_VERSION"
fi
"$PYTHON" -m pip download -q --no-deps --only-binary :all: \
    --platform any --python-version "$PYTHON_VERSION" --implementation py --abi none \
    -d "$TMP/wheels" -r "$TMP/pure.txt" $AQT
# -DD: today's time, not the wheel's fixed one (2020-02-02 in Anki's wheels),
# so a file of the same size in a new release isn't skipped by rsync -a
for w in "$TMP"/wheels/*.whl "$TMP"/anki/*.whl; do unzip -qo -DD "$w" -d "$SITE"; done
find "$SITE" -name '*.so' -delete
# Kioku RWKV: the fork ships every RWKV model it has tried (~94 MB); keep
# the default ones (shared/rwkv.env KIOKU_RWKV_MODELS) and the notice on
# their terms (WEIGHTS-NOTICE.md). Its PyTorch reference model (.pth) only
# serves its benchmarks.
RWKV=$SITE/aqt/rwkv_inference
if [ -d "$RWKV" ] && [ -n "${KIOKU_RWKV_MODELS:-}" ]; then
    rm -rf "$RWKV"/*.pth
    for name in $KIOKU_RWKV_MODELS; do
        [ -d "$RWKV/$name" ] || { echo "the fork has no RWKV model $name" >&2; exit 1; }
    done
    for dir in "$RWKV"/sm*/; do
        case " $KIOKU_RWKV_MODELS " in *" $(basename "$dir") "*) ;; *) rm -rf "$dir" ;; esac
    done
fi

# What differs in Kioku's Python code between the apps (kioku/flavor.py)
if [ -n "${KIOKU_FLAVOR:-}" ]; then
    cat > "$SITE/kioku_flavor.py" <<EOF_FLAVOR
"""Written by shared/tools/prepare_site.sh from shared/$KIOKU_FLAVOR.env."""
SCHEME = "$KIOKU_SCHEME"
RELEASES = "$KIOKU_RELEASES_URL"
EOF_FLAVOR
fi

cp -R "$SDIST/markupsafe-$MARKUPSAFE_VERSION/src/markupsafe" "$SITE/"
rm -f "$SITE/markupsafe/_speedups.c"
cp -R "$SDIST/orjson-$ORJSON_VERSION/pysrc/orjson" "$SITE/"
