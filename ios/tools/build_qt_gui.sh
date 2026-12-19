#!/bin/bash
# Rebuild the sources of QtGui that ios/patches/qtgui-*.patch change
# (qtgui/CMakeLists.txt) and replace their objects in the arm64 slice of the
# prebuilt static QtGui.framework in deps/qt, keeping that as QtGui.orig.
# Skips when nothing changed. Only the Release library is patched. The
# Simulator's Qt is built from source with the same patches (build_qt_sim.sh).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/../shared/versions.env"
QT=$ROOT/deps/qt/$QT_VERSION
SRC=$ROOT/deps/qtgui-src-$QT_VERSION
BUILD=$ROOT/build/qtgui
LIB=$QT/ios/lib/QtGui.framework/QtGui
ORIG=$QT/ios/lib/QtGui.framework/QtGui.orig
STAMP=$QT/ios/lib/QtGui.framework/QtGui.kioku

INPUTS=$(cat "$0" "$ROOT/qtgui/CMakeLists.txt" "$ROOT/patches/"qtgui-*.patch | shasum)
if [ -f "$STAMP" ] && [ "$(cat "$STAMP")" = "$INPUTS" ]; then
    exit 0
fi

if [ ! -d "$SRC" ]; then
    git -c advice.detachedHead=false clone -q --depth 1 --branch "v$QT_VERSION" --filter=blob:none --sparse \
        https://github.com/qt/qtbase.git "$SRC"
fi
git -C "$SRC" sparse-checkout set src/gui/rhi src/gui/kernel
git -C "$SRC" checkout -q -- .
for p in "$ROOT/patches/"qtgui-*.patch; do
    git -C "$SRC" apply "$p"
done

mkdir -p "$ROOT/build"
rm -rf "$BUILD"
"$QT/ios/bin/qt-cmake" -S "$ROOT/qtgui" -B "$BUILD" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DQT_HOST_PATH="$QT/macos" -DQTBASE_SRC="$SRC" \
    -DCMAKE_OSX_SYSROOT=iphoneos -DCMAKE_OSX_ARCHITECTURES=arm64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=17.0 -DQT_NO_PRIVATE_MODULE_WARNING=ON \
    > "$ROOT/build/qtgui-cmake.log"
cmake --build "$BUILD" > "$ROOT/build/qtgui-build.log" 2>&1 || {
    grep -E 'error:|FAILED|undefined' -A3 "$ROOT/build/qtgui-build.log" | head -40
    exit 1
}

[ -f "$ORIG" ] || cp "$LIB" "$ORIG"
WORK=$BUILD/archive
mkdir -p "$WORK"
lipo "$ORIG" -thin arm64 -output "$WORK/arm64.a"
lipo "$ORIG" -thin x86_64 -output "$WORK/x86_64.a"
# the archive's members are named after their sources (qrhimetal.mm.o), like
# the objects CMake builds, so `ar r` replaces them
OBJECTS=$(find "$BUILD/CMakeFiles/qtgui.dir" -name '*.o')
for o in $OBJECTS; do
    ar t "$WORK/arm64.a" | grep -qx "$(basename "$o")" || {
        echo "$(basename "$o") is not a member of QtGui" >&2
        exit 1
    }
done
(cd "$WORK" && cp $OBJECTS . && ar r arm64.a $(for o in $OBJECTS; do basename "$o"; done) \
    && ranlib arm64.a)
lipo -create "$WORK/arm64.a" "$WORK/x86_64.a" -output "$LIB"
echo "$INPUTS" > "$STAMP"
echo "Patched $LIB"
