# Kioku RWKV (experimental)

> **Applies to:** iPhone and iPad (sideloaded), Android native

Kioku RWKV is Kioku built on an
[unofficial Anki fork](https://github.com/JSchoreels/anki) that adds three
schedulers: **FSRS-7**, **RWKV-Curve** and **RWKV-Instant**
([issue #26](https://github.com/krmanik/kioku/issues/26)). Everything else
works as in Kioku.

<img src="../images/icon-rwkv.svg" width="64" alt="Kioku RWKV's icon: a purple card with a network">

It is a separate app with a purple icon. It installs next to Kioku and keeps
its own collection, add-ons and settings. For everyday use, take the
[regular Kioku](intro.md).

## Install

It has the same version as Kioku and is in the same release on
[GitHub Releases](https://github.com/krmanik/kioku/releases/latest):

| File | For |
| --- | --- |
| `Kioku-RWKV-Android-<version>-arm64.apk` | Android 9 or newer, arm64: install it like [Kioku's APK](android.md) |
| `Kioku-RWKV-iOS-<version>-unsigned.ipa` | iOS or iPadOS 17 or newer: install it with a [sideloading tool](ios.md#other-sideloading-tools) |

It isn't in Kioku's AltStore source. To update, download the new file and
install it over the old one; your data stays. There is no Termux, web or
Docker version.

## Before you sync

**Make a backup first**: in Kioku, File › Create Backup, or export the
collection. Then sync both apps with AnkiWeb as usual.

**If you use FSRS, this app schedules with FSRS-7 from the start**, with the
fork's default parameters until you optimize the preset again. To keep the
FSRS-6 parameters you have, choose FSRS-6 for the preset in Deck Options
before you review. RWKV is off until you turn it on.

The first time you use **Check Database** in this app, the next sync is a
full one. Sync before you run it, and choose **Upload to AnkiWeb** after it.

Only this app and the fork's desktop version schedule with FSRS-7 and RWKV.
Your other Anki apps show the due dates that were synced, and schedule the
cards you answer there with their own scheduler.

## Turn on a scheduler

In **Deck Options**, choose RWKV-Curve, RWKV-Instant or an FSRS version for
the preset. What they do is in the fork's
[RWKV questions and answers](https://github.com/JSchoreels/anki/blob/main/RWKV_FAQ.md).

RWKV learns from your review history. The first time, the app offers to
build its state from all your reviews; keep the app open until it is done.
After that it loads the saved state at start.

**Large collection, or an older phone:** choose the **Tiny** model
(Deck Options › RWKV › Advanced), and turn on **Use one model for RWKV** if
you use both RWKV schedulers. Building the state takes the most memory, and
iOS and Android close an app that takes too much.

## The data campaign

The fork may ask you to donate your review history to its RWKV research.
That is the fork's campaign, not Kioku's, and nothing is sent unless you
agree. **Later** closes the question.

## Links

This app's links start with `kioku-rwkv://` instead of
[`kioku://`](../features/links.md), so a link always opens the app you meant.

## The RWKV models

The models inside the app come from the fork and are not under its code's
license. Their terms are in the fork's
[WEIGHTS-NOTICE.md](https://github.com/JSchoreels/anki/blob/main/qt/aqt/rwkv_inference/WEIGHTS-NOTICE.md).
