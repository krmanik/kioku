#!/bin/bash
# Build the aqt and anki wheels from an Anki source checkout with Anki's own
# build (./ninja wheels), for an Anki that publishes none on PyPI (the fork
# Kioku RWKV builds on, shared/rwkv.env). Built again only when the checkout
# or the patches applied to it change. Prints the folder holding the wheels.
# Usage: anki_wheels.sh <anki dir>
set -euo pipefail
DIR=$(cd "$1" && pwd)
# the patches add files too, which git diff wouldn't show
PATCHES=$(cd "$(dirname "$0")/../patches" && cat anki-*.patch | shasum | cut -c1-12)
STAMP="$(git -C "$DIR" rev-parse HEAD) $PATCHES"
if [ "$(cat "$DIR/out/wheels.stamp" 2> /dev/null)" != "$STAMP" ] \
    || ! ls "$DIR"/out/wheels/aqt-*.whl > /dev/null 2>&1; then
    rm -rf "$DIR/out/wheels"
    (cd "$DIR" && ./ninja wheels) > "$DIR/out-wheels.log" 2>&1 || {
        tail -30 "$DIR/out-wheels.log" >&2
        exit 1
    }
    echo "$STAMP" > "$DIR/out/wheels.stamp"
fi
echo "$DIR/out/wheels"
