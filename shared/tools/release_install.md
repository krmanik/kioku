## 1. iOS variant

Two ways to get Kioku for iOS:

- **TestFlight**, Apple's beta app: no signing, no 7-day refresh. Sign up with a [short form](https://forms.gle/fw4YMTdGbgD8nqPe8) to get the link.
- **Sideloading** the unsigned `.ipa` from GitHub Releases: you sign it with your own Apple ID while installing.

> Kioku won't be in the App Store; TestFlight is the only Apple-signed way.

#### TestFlight
TestFlight has a limited number of testers, so the link comes from a signup form that allows one signup per Google account.

1. Fill in the [signup form](https://forms.gle/fw4YMTdGbgD8nqPe8); the TestFlight link is shown after you submit.
2. Install [TestFlight](https://apps.apple.com/app/testflight/id899247664) from the App Store.
3. Open the link on your iPhone or iPad and tap **Accept**, then **Install**.
[Read more](https://krmanik.github.io/kioku/install/ios.html#testflight)

#### AltStore
In AltStore, add the source `https://github.com/$repo/releases/latest/download/altstore.json` (Sources → +) and install Kioku from it; updates then show up in AltStore. Use a spare Apple ID for it, not your main one.
Or install `Kioku-iOS-$version-unsigned.ipa` with any tool that signs apps with your Apple ID. Needs iOS 17 or newer.

## 2. Android (native) variant
Download `Kioku-Android-$version-arm64.apk` on your phone and open it (allow installing from your browser or file manager when Android asks).
Needs a 64-bit ARM phone (arm64-v8a) with Android 9 or newer. It installs next to the Termux variant.

## 3. Termux variant
Download `Kioku-Termux-$version-arm64.apk` on your phone and open it (allow installing from your browser or file manager when Android asks).
Needs a 64-bit ARM phone (arm64-v8a), Android 7 or newer and about 1 GB of free storage.
The first start unpacks the runtime, which takes about a minute.

## 4. Kioku RWKV (experimental)
Kioku on [an unofficial Anki fork](https://github.com/JSchoreels/anki) with the FSRS-7, RWKV-Curve and RWKV-Instant schedulers ([issue #26](https://github.com/$repo/issues/26)). It is a separate app with a purple icon: it installs next to Kioku and keeps its own collection. For everyday use, take the regular Kioku above.

Download `Kioku-RWKV-Android-$version-arm64.apk` (Android 9 or newer) and open it, or install `Kioku-RWKV-iOS-$version-unsigned.ipa` (iOS 17 or newer) with a tool that signs apps with your Apple ID.

- **Back up first.** Sync the regular app or export your collection before you sync this one with the same AnkiWeb account.
- **If you use FSRS, this app schedules with FSRS-7 from the start.** To keep your FSRS-6 parameters, choose FSRS-6 for the preset in Deck Options before you review. RWKV is off until you turn it on there.
- The first time you use **Check Database** in this app, the next sync is a full one: sync before you run it, and choose **Upload to AnkiWeb** after it.
- The RWKV models in the app come from the fork and have their own terms: [WEIGHTS-NOTICE.md](https://github.com/JSchoreels/anki/blob/main/qt/aqt/rwkv_inference/WEIGHTS-NOTICE.md).

[Read more](https://krmanik.github.io/kioku/install/rwkv.html)
