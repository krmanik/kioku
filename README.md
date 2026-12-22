<p align="center">
  <a href="https://krmanik.github.io/kioku/"><img src="shared/icon/kioku.svg" width="120" alt="Kioku icon"></a>
</p>

<h1 align="center">Kioku</h1>

<p align="center">
  <b>The real Anki desktop app on your phone, in your browser and on your own server.</b><br>
  Add-ons, the card browser and every desktop feature, made for a touch screen.
</p>

<p align="center">
  <a href="https://github.com/krmanik/kioku/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/krmanik/kioku?label=version"></a>
  <a href="https://krmanik.github.io/kioku/changes.html"><img alt="Anki version" src="https://img.shields.io/badge/dynamic/regex?url=https%3A%2F%2Fraw.githubusercontent.com%2Fkrmanik%2Fkioku%2Fmain%2Fshared%2Fversions.env&search=%5EANKI_PY_VERSION%3D(.%2B)%24&flags=m&replace=%241&label=Anki&color=2563EB"></a>
  <a href="https://github.com/krmanik/kioku"><img alt="Stars" src="https://img.shields.io/github/stars/krmanik/kioku?style=flat"></a>
</p>

<p align="center">
  <a href="#download"><b>Download</b></a> ·
  <a href="https://krmanik.github.io/kioku/">User manual</a> ·
  <a href="docs/screenshots.md">Screenshots</a> ·
  <a href="https://krmanik.github.io/kioku/changes.html">What's new</a> ·
  <a href="https://github.com/krmanik/kioku/issues">Issues</a>
</p>

## Download

<!-- the links to a version's files are updated by .github/workflows/release.yml -->

<table>
  <tr>
    <td align="center" width="130">
      <a href="https://krmanik.github.io/kioku/install/android.html"><img src="docs/images/platform-android.svg" width="52" alt="Android: how to install"></a><br>
      <b>Android</b>
    </td>
    <td width="1000">
      Android 9 or newer<br>
      <a href="https://github.com/krmanik/kioku/releases/download/v0.2.15/Kioku-Android-0.2.15-arm64.apk"><img src="https://img.shields.io/github/v/release/krmanik/kioku?label=Download&color=1E7F3C&labelColor=333333&style=for-the-badge" alt="Download Kioku for Android"></a><br>
      <a href="https://krmanik.github.io/kioku/install/android.html">Help</a> · or <a href="https://github.com/krmanik/kioku/releases/download/v0.2.15/Kioku-Termux-0.2.15-arm64.apk">Termux</a>: Kioku in a small Linux desktop, for Android 7 or newer
    </td>
  </tr>
  <tr>
    <td align="center" width="130">
      <a href="https://krmanik.github.io/kioku/install/ios.html"><img src="docs/images/platform-ios.svg" width="52" alt="iPhone, iPad: how to install"></a><br>
      <b>iPhone, iPad</b>
    </td>
    <td width="1000">
      iOS 17 or newer<br>
      <a href="https://forms.gle/fw4YMTdGbgD8nqPe8"><img src="https://img.shields.io/badge/TestFlight-join%20beta-0D96F6?labelColor=333333&style=for-the-badge" alt="Get Kioku with TestFlight"></a><br>
      <a href="https://krmanik.github.io/kioku/install/ios.html">Help</a> · or sideload it with <a href="https://krmanik.github.io/kioku/install/ios.html#altstore-recommended">AltStore</a> or the <a href="https://github.com/krmanik/kioku/releases/download/v0.2.15/Kioku-iOS-0.2.15-unsigned.ipa">.ipa file</a>
    </td>
  </tr>
  <tr>
    <td align="center" width="130">
      <a href="https://krmanik.github.io/kioku/install/web.html"><img src="docs/images/platform-web.svg" width="52" alt="Browser: how to install"></a><br>
      <b>Browser</b>
    </td>
    <td width="1000">
      Nothing to install, experimental<br>
      <a href="https://kioku.krmanik.workers.dev"><img src="https://img.shields.io/badge/Web-open%20Kioku-B45309?labelColor=333333&style=for-the-badge" alt="Open Kioku in the browser"></a><br>
      <a href="https://krmanik.github.io/kioku/install/web.html">Help</a> · or run it on <a href="https://krmanik.github.io/kioku/install/self-hosted.html">your own server</a> with Docker
    </td>
  </tr>
  <tr>
    <td align="center" width="130">
      <a href="https://krmanik.github.io/kioku/install/rwkv.html"><img src="shared/icon/kioku-rwkv.svg" width="52" alt="Kioku RWKV: how to install"></a><br>
      <b>Kioku RWKV</b>
    </td>
    <td width="1000">
      A separate, experimental app with the FSRS-7 and RWKV schedulers<br>
      <a href="https://github.com/krmanik/kioku/releases/download/v0.2.15/Kioku-RWKV-Android-0.2.15-arm64.apk"><img src="https://img.shields.io/badge/Android-APK-6D28D9?labelColor=333333&style=for-the-badge" alt="Download Kioku RWKV for Android"></a>
      <a href="https://github.com/krmanik/kioku/releases/download/v0.2.15/Kioku-RWKV-iOS-0.2.15-unsigned.ipa"><img src="https://img.shields.io/badge/iPhone,_iPad-.ipa-6D28D9?labelColor=333333&style=for-the-badge" alt="Download Kioku RWKV for iPhone and iPad"></a><br>
      <a href="https://krmanik.github.io/kioku/install/rwkv.html">Read this before you sync it</a>
    </td>
  </tr>
</table>

All but Kioku RWKV have the same Anki inside, and they sync with each other:
[Which one is for me?](https://krmanik.github.io/kioku/variants.html) To update, install the new version
over the old one: your data stays.

## What is Kioku?

AnkiDroid and AnkiMobile are great, but some things exist only in Anki
desktop: add-ons, and the desktop's own card browser, editors and tools.
Kioku runs the **unmodified Anki desktop app** (`aqt`, Qt 6, Anki's Rust
core) wherever you are: as an app on your phone, in a browser tab, or on
your own server, used from any browser. (Kioku, 記憶, is Japanese for
"memory".)

<h3 align="center"><a href="https://krmanik.github.io/kioku/install/ios.html"><img src="docs/images/platform-ios.svg" width="28" align="top" alt=""></a> iPhone and iPad</h3>
<p align="center">
  <img src="docs/images/strip-ios.png" alt="iPhone: deck list, reviewing a Chinese card, reviewing a NeetCode card and Browse">
</p>
<h3 align="center"><a href="https://krmanik.github.io/kioku/install/android.html"><img src="docs/images/platform-android.svg" width="28" align="top" alt=""></a> Android, native</h3>
<p align="center">
  <img src="docs/images/strip-android.png" alt="Native Android: deck list, reviewing a Chinese card, Browse and Statistics">
</p>
<h3 align="center"><a href="https://krmanik.github.io/kioku/install/termux.html"><img src="shared/icon/kioku-termux.svg" width="28" align="top" alt=""></a> Android, Termux</h3>
<p align="center">
  <img src="docs/images/strip-termux.png" alt="Termux variant: the Kioku desktop, the deck list, reviewing a card and the Software page">
</p>

More, including the web and server variants: [screenshots](docs/screenshots.md).

## Features

- **Anki desktop, unmodified**: Anki's own Python code and Rust core, with a
  thin layer that fits it to a phone.
- **Desktop add-ons** from AnkiWeb, installed inside the app.
- **Made for touch**: big type, drag to scroll, the keyboard opens on text
  fields, windows fit the phone in portrait and landscape.
- **Your data stays with you**: on the phone, in your browser or on your
  server. AnkiWeb sync, import and export work as usual.
- **The phone as a sync server** for AnkiDroid, Kioku and Anki on your
  computers, and **AnkiDroid's media folder** shared with a Kioku profile
  (Android).
- **Remote desktop**: the phone's Anki in a computer's browser (Termux).
- **Self-hosting**: a Docker image runs Anki desktop on your server or NAS,
  with your add-ons and a large collection, and streams it to any browser.

How to install and use it: the **[Kioku manual](https://krmanik.github.io/kioku/)**
(source in [docs/manual/](docs/manual/src/SUMMARY.md)). Everything about
Anki itself is in [Anki's manual](https://docs.ankiweb.net/).

## Repository

| Folder | What's in it |
| --- | --- |
| [`ios/`](ios/) | iOS variant: Xcode build, WKWebView layer ([README](ios/README.md)) |
| [`android/`](android/) | native Android variant: CMake/Gradle build, Android web view, Qt patches |
| [`termux/`](termux/) | Termux variant: Android app, desktop shell, runtime build ([README](termux/README.md)) |
| [`web/`](web/) | web variant: Anki compiled to WebAssembly, Cloudflare hosting ([README](web/README.md)) |
| [`desktop/`](desktop/) | Docker image: Anki desktop on a server, streamed to the browser ([README](desktop/README.md)) |
| [`shared/`](shared/) | shared by the native variants: Python layer, versions, icon, patches, build tools |
| [`docs/`](docs/) | [user manual](docs/manual/), [fixes log](docs/fixes.md), [test results](docs/testing.md), [privacy](docs/privacy.md) |

## Building

| Variant | Build | Tests |
| --- | --- | --- |
| iOS | `cd ios && tools/build.sh` ([ios/README.md](ios/README.md)) | `shared/tests/run.sh` (the Python layer, on the host) |
| Android, native | `cd android && tools/build.sh` | same |
| Kioku RWKV (iOS and Android, experimental: FSRS-7 and RWKV from an Anki fork, [issue #26](https://github.com/krmanik/kioku/issues/26)) | the iOS and Android commands above with `KIOKU_FLAVOR=rwkv`: a separate app ([`shared/rwkv.env`](shared/rwkv.env)) | `KIOKU_FLAVOR=rwkv shared/tools/test_all.sh android` (or `ios-sim`) |
| Android, Termux | [termux/docs/building.md](termux/docs/building.md) | [termux/docs/](termux/docs/) |
| Web | [web/README.md](web/README.md#quick-start) | `web/tools/test/smoke.py` |
| Docker | `docker build --build-arg ANKI_PY_VERSION=… desktop` ([desktop/README.md](desktop/README.md)) | `desktop/test/run.sh` |

The Anki version for every variant is set in
[`shared/versions.env`](shared/versions.env). GitHub Actions build the apps
on a `v*` tag and attach them to the release; the Docker image is built,
tested and pushed to `ghcr.io/krmanik/kioku-desktop` on a release. Kioku and
Kioku RWKV are always built apart, each in its own job, on every change to
`main` and for a release, which carries both apps with the same version.

## Credits

Kioku stands on [Anki](https://apps.ankiweb.net), [Qt](https://www.qt.io) and
[PyQt](https://riverbankcomputing.com/software/pyqt/),
[BeeWare's Python builds](https://github.com/beeware/Python-Apple-support) and
[rubicon-objc](https://github.com/beeware/rubicon-objc),
[Termux](https://termux.dev) and its packages,
[Termux:X11](https://github.com/termux/termux-x11),
[JWM](https://joewing.net/projects/jwm/),
[Emscripten](https://emscripten.org), and LinuxServer.io's
[Selkies](https://github.com/linuxserver/docker-baseimage-selkies) image.
Anki is AGPL-3.0; see [termux/docs/distribution.md](termux/docs/distribution.md)
for the other licenses.

## License

Kioku is licensed under the [GNU Affero General Public License v3.0 or later](LICENSE),
the same license as Anki. Forks and redistributed builds must keep that license
and offer their source.

"Anki" is a trademark of Ankitects. Kioku is an independent project, not
affiliated with or endorsed by Ankitects.
