#!/bin/bash
# Build Kioku for the App Store and upload it to TestFlight.
#
#   KIOKU_TEAM=<team id> tools/testflight.sh                build, archive, upload
#   KIOKU_TEAM=<team id> tools/testflight.sh --upload-only  upload the last archive
#   KIOKU_TEAM=<team id> tools/testflight.sh --archive-only build and archive only
#                                                         (upload from Xcode's Organizer)
#
# Signs with your team's distribution certificate through Xcode's automatic
# signing, authenticated with an App Store Connect API key (no Xcode sign-in):
#   APP_STORE_KEY_ID, APP_STORE_ISSUER_ID   from the environment or ../.env
#   APP_STORE_KEY_PATH                      default ../AuthKey_<key id>.p8
# The app (bundle id io.ankidesk.kioku) must exist in App Store Connect.
# KIOKU_FLAVOR=rwkv: Kioku RWKV (shared/rwkv.env), an app of its own there
# (io.ankidesk.kioku.rwkv); its archive goes to build/testflight-rwkv.
# Env: KIOKU_VERSION (default: the latest v* tag, rwkv-v* for Kioku RWKV), KIOKU_BUILD (default: the
# number of commits; must grow with every upload of the same version)
#
# KIOKU_SIGN_PROFILE=<name of an App Store provisioning profile> signs by hand
# instead, with the "Apple Distribution" certificate in the keychain: for CI
# (.github/workflows/testflight.yml), where Xcode has no account to sign with.
set -euo pipefail
# never ship the dev-build marker (bundle_python.sh) because of an exported variable
unset KIOKU_DEV_BUILD
ROOT=$(cd "$(dirname "$0")/.." && pwd)
source "$ROOT/../shared/versions.env"
TEAM=${KIOKU_TEAM:?set KIOKU_TEAM to your Apple team id}
for var in APP_STORE_KEY_ID APP_STORE_ISSUER_ID; do
    if [ -z "${!var:-}" ] && [ -f "$ROOT/../.env" ]; then
        export "$var=$(sed -n "s/^$var=//p" "$ROOT/../.env" | tr -d "\"'")"
    fi
    [ -n "${!var:-}" ] || { echo "$var is not set" >&2; exit 1; }
done
KEY=${APP_STORE_KEY_PATH:-$ROOT/../AuthKey_$APP_STORE_KEY_ID.p8}
[ -f "$KEY" ] || { echo "API key not found: $KEY" >&2; exit 1; }
KEY=$(cd "$(dirname "$KEY")" && pwd)/$(basename "$KEY")
APP_ID=${KIOKU_APP_ID:-io.ankidesk.kioku}
APP_NAME=${KIOKU_APP_NAME:-Kioku}
SUFFIX=${KIOKU_FLAVOR:+-$KIOKU_FLAVOR}
SITE=$ROOT/build/site$SUFFIX
DIST=$ROOT/build/xcode-dist$SUFFIX
TAG_PREFIX=${KIOKU_FLAVOR:+$KIOKU_FLAVOR-}v
TAG=$(git -C "$ROOT" describe --tags --abbrev=0 --match "$TAG_PREFIX*" 2>/dev/null || echo "$TAG_PREFIX$ANKI_PY_VERSION")
VERSION=${KIOKU_VERSION:-${TAG#"$TAG_PREFIX"}}
BUILD_NUMBER=${KIOKU_BUILD:-$(git -C "$ROOT" rev-list --count HEAD)}
QT=$ROOT/deps/qt/$QT_VERSION
OUT=$ROOT/build/testflight$SUFFIX
PROFILE=${KIOKU_SIGN_PROFILE:-}
if [ -n "$PROFILE" ]; then
    SIGNING=(-DCMAKE_PROJECT_INCLUDE="$ROOT/tools/manual_signing.cmake" -DKIOKU_SIGN_PROFILE="$PROFILE")
else
    SIGNING=(-UCMAKE_PROJECT_INCLUDE -UKIOKU_SIGN_PROFILE)
fi
AUTH=(-allowProvisioningUpdates -authenticationKeyPath "$KEY"
      -authenticationKeyID "$APP_STORE_KEY_ID" -authenticationKeyIssuerID "$APP_STORE_ISSUER_ID")

if [ "${1:-}" != --upload-only ]; then
    "$ROOT/tools/fetch_deps.sh"
    "$ROOT/tools/build_qt_plugin.sh"
    "$ROOT/tools/build_qt_gui.sh"
    "$ROOT/tools/build_rust.sh" aarch64-apple-ios
    "$ROOT/tools/gen_pyqt.sh" > /dev/null
    "$ROOT/../shared/tools/prepare_site.sh" "$ROOT/.venv/bin/python" "$ROOT/deps/sdist" "$SITE"
    # the same extras as tools/build.sh
    "$ROOT/../shared/tools/build_pymupdf.sh" ios > "$ROOT/build/pymupdf.log" 2>&1 || {
        tail -30 "$ROOT/build/pymupdf.log"; exit 1; }
    rsync -a "$ROOT/../build/pymupdf/ios/site/" "$SITE/"
    "$ROOT/../shared/tools/build_programs.sh" ios > "$ROOT/build/programs.log" 2>&1 || {
        tail -30 "$ROOT/build/programs.log"; exit 1; }
    rsync -a --delete "$ROOT/../build/programs/data/" "$SITE/kioku_programs_data/"
    "$ROOT/../shared/tools/build_wheels.sh" ios > "$ROOT/build/wheels.log" 2>&1 || {
        tail -30 "$ROOT/build/wheels.log"; exit 1; }
    rsync -a "$ROOT/../build/wheels/ios/site/" "$SITE/"

    "$ROOT/../shared/tools/cmake_fresh.sh" "$DIST" "$QT/ios"
    "$QT/ios/bin/qt-cmake" -S "$ROOT" -B "$DIST" -G Xcode \
        -DQT_HOST_PATH="$QT/macos" -DCMAKE_OSX_SYSROOT=iphoneos -DCMAKE_OSX_ARCHITECTURES=arm64 \
        -DKIOKU_TEAM="$TEAM" -DKIOKU_VERSION="$VERSION" -DKIOKU_BUILD="$BUILD_NUMBER" \
        -DKIOKU_ANKI_SRC_NAME="${ANKI_SRC_NAME:-anki}" -DKIOKU_APP_ID="$APP_ID" -DKIOKU_APP_NAME="$APP_NAME" \
        -DKIOKU_SCHEME="${KIOKU_SCHEME:-kioku}" -DKIOKU_APPICON="${KIOKU_APPICON:-AppIcon}" -DKIOKU_SITE="$SITE" "${SIGNING[@]}" > /dev/null

    rm -rf "$OUT" && mkdir -p "$OUT"
    echo "Archiving $APP_NAME $VERSION ($BUILD_NUMBER)"
    xcodebuild archive -project "$DIST/Kioku.xcodeproj" -scheme Kioku \
        -configuration Release -destination generic/platform=iOS \
        -archivePath "$OUT/Kioku.xcarchive" "${AUTH[@]}" > "$ROOT/build/xcode-archive.log" 2>&1 || {
        grep -E 'error:|^ld: |Undefined' "$ROOT/build/xcode-archive.log" | sort -u | head -40
        exit 1
    }
    # The archive's dSYMs folder came out empty (the CMake project writes the
    # dSYM next to the app in xcode-dist), and the next archive replaced that
    # one: TestFlight crash reports of older builds could not be symbolicated.
    # Put it into the archive (Organizer keeps it, the upload sends it to App
    # Store Connect) and keep a copy per build.
    DSYM="$DIST/Release-iphoneos/Kioku.app.dSYM"
    BIN="$OUT/Kioku.xcarchive/Products/Applications/Kioku.app/Kioku"
    uuid() { dwarfdump --uuid "$1" | awk '/arm64/ {print $2; exit}'; }
    if [ ! -d "$DSYM" ] || [ "$(uuid "$DSYM")" != "$(uuid "$BIN")" ]; then
        echo "no dSYM matching the archived Kioku binary ($DSYM)"; exit 1
    fi
    DSYMS=$ROOT/build/dsyms/$VERSION-$BUILD_NUMBER$SUFFIX
    mkdir -p "$OUT/Kioku.xcarchive/dSYMs" "$DSYMS"
    rsync -a "$DSYM" "$OUT/Kioku.xcarchive/dSYMs/"
    rsync -a "$DSYM" "$DSYMS/"
    echo "dSYM $(uuid "$DSYM") in the archive and $DSYMS"
fi
if [ "${1:-}" = --archive-only ]; then
    echo "Archived $OUT/Kioku.xcarchive"
    exit 0
fi

if [ -n "$PROFILE" ]; then
    SIGNING_OPTIONS="<key>signingStyle</key>
    <string>manual</string>
    <key>signingCertificate</key>
    <string>Apple Distribution</string>
    <key>provisioningProfiles</key>
    <dict>
        <key>$APP_ID</key>
        <string>$PROFILE</string>
    </dict>"
else
    SIGNING_OPTIONS="<key>signingStyle</key>
    <string>automatic</string>"
fi
cat > "$OUT/ExportOptions.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>method</key>
    <string>app-store-connect</string>
    <key>destination</key>
    <string>upload</string>
    <key>teamID</key>
    <string>$TEAM</string>
    $SIGNING_OPTIONS
    <key>manageAppVersionAndBuildNumber</key>
    <false/>
</dict>
</plist>
EOF
echo "Uploading to App Store Connect"
xcodebuild -exportArchive -archivePath "$OUT/Kioku.xcarchive" \
    -exportOptionsPlist "$OUT/ExportOptions.plist" -exportPath "$OUT" \
    "${AUTH[@]}" > "$ROOT/build/xcode-upload.log" 2>&1 || {
    grep -iE 'error|failed' "$ROOT/build/xcode-upload.log" | sort -u | head -40
    exit 1
}
echo "Uploaded $APP_NAME $VERSION ($BUILD_NUMBER). It shows up in TestFlight after Apple processes it."
