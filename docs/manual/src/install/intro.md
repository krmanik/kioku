# Installing & Updating

Every release is on [GitHub Releases](https://github.com/krmanik/kioku/releases/latest):

| Icon | File | Variant |
| --- | --- | --- |
| <img src="../images/icon-kioku.svg" width="40" alt="Blue card with a star"> | `Kioku-iOS-<version>-unsigned.ipa` | [iPhone and iPad](ios.md) |
| <img src="../images/icon-kioku.svg" width="40" alt="Blue card with a star"> | `Kioku-Android-<version>-arm64.apk` | [Android, native](android.md) |
| <img src="../images/icon-termux.svg" width="40" alt="Blue card with a star and a small terminal"> | `Kioku-Termux-<version>-arm64.apk` | [Android, Termux](termux.md) |
| <img src="../images/icon-rwkv.svg" width="40" alt="Purple card with a network"> | `Kioku-RWKV-Android-<version>-arm64.apk`, `Kioku-RWKV-iOS-<version>-unsigned.ipa` | [Kioku RWKV](rwkv.md) (experimental) |

Kioku RWKV is a separate app, to try the FSRS-7 and RWKV schedulers. If you
aren't sure which file to take, it isn't this one.

Without installing an app:

| Where | |
| --- | --- |
| [kioku.krmanik.workers.dev](https://kioku.krmanik.workers.dev) | [Web browser](web.md) (experimental) |
| `ghcr.io/krmanik/kioku-desktop` | [Self-hosted server](self-hosted.md) (Docker) |

Kioku isn't in the App Store or Google Play. On iPhone and iPad it's also on
[TestFlight](ios.md#testflight) ([sign up](https://forms.gle/fw4YMTdGbgD8nqPe8)).

**Updating keeps your data.** Install the new version over the old one:
collections, media, add-ons and settings stay. Don't uninstall first:
uninstalling deletes the app's data, unless you synced or exported it.

**Before a big update**, sync with AnkiWeb or make a backup (File › Create
Backup), as you would on a computer.
