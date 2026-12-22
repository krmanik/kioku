**Experimental.** Kioku RWKV is Kioku on [an Anki fork]($anki_repo) that adds the FSRS-7, RWKV-Curve and RWKV-Instant schedulers ([issue #26](https://github.com/$repo/issues/26)). It is a separate app: it installs next to Kioku and keeps its own collection. For everyday use, take [the regular Kioku](https://github.com/$repo/releases/latest).

Anki: [$anki_tag]($anki_repo/releases/tag/$anki_tag_url)

| Platform | Download |
| --- | --- |
| **Android** (Android 9+, arm64) | [Kioku-RWKV-Android-$version-arm64.apk](https://github.com/$repo/releases/download/rwkv-v$version/Kioku-RWKV-Android-$version-arm64.apk) |
| **iPhone, iPad** (iOS 17+), sideload | [Kioku-RWKV-iOS-$version-unsigned.ipa](https://github.com/$repo/releases/download/rwkv-v$version/Kioku-RWKV-iOS-$version-unsigned.ipa) |

## Before you use it

- **Back up first.** Sync the regular app or export your collection before you sync this one with the same AnkiWeb account.
- **If you use FSRS, this app schedules with FSRS-7 from the start**, with the fork's default parameters until you optimize the preset again. To keep your FSRS-6 parameters, choose FSRS-6 for the preset in Deck Options before you review. RWKV is off until you turn it on there.
- The first time you use **Check Database** in this app, the next sync is a full one: sync before you run it, and choose **Upload to AnkiWeb** after it.
- Other Anki apps that sync the same collection keep scheduling with their own FSRS.
- RWKV replays your review history when it loads. With a large collection, choose the **Tiny** model.
- The fork may ask you to donate your review history to its RWKV data campaign. That is the fork's campaign, not Kioku's, and it is optional.
- Links to this app start with `kioku-rwkv://` instead of `kioku://`.

More in [the manual](https://krmanik.github.io/kioku/install/rwkv.html).

## RWKV models

The app contains the fork's RWKV models. They are not under the fork's code license; their terms are in `WEIGHTS-NOTICE.md` in [the fork's source]($anki_repo/blob/$anki_tag_url/qt/aqt/rwkv_inference/WEIGHTS-NOTICE.md).
