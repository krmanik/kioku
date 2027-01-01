# Changes

All releases: [GitHub Releases](https://github.com/krmanik/kioku/releases).

## Next release

- iPhone, iPad: music from other apps goes on while Kioku is open and plays
  card audio or `{{tts}}`
  ([issue #47](https://github.com/krmanik/kioku/issues/47)). See
  [Sound and speech](using/native.md#sound-and-speech) for the exceptions.
- iPhone with an older iOS (18 and 26.2, for example): tapping a field in the
  Add or Edit window no longer closes the app. This was a bug in 0.2.15.
- iPad with iOS 27: the app no longer closes on a tap after a dialog was opened
  from a hardware keyboard.
- iPhone, iPad: the arrows beside the text and highlight colour buttons in the
  editor open the colour picker, also with a mouse or F8.
- iPhone, iPad: holding a deck's name and moving the finger no longer leaves a
  copy of the row over the deck list, or moves the deck into the one you tap
  next. A mouse or trackpad still drags decks.
- Preferences and other windows with tabs: tapping a button that closes the
  window no longer closes the app. This was seen on iPhone and iPad.
- iPhone: after the keyboard closed in Browse, the editor could stay in the
  middle of the screen with a blank area below. It moves down now. Browse
  also opens without the keyboard; tap the search box to type.
- Landscape iPads and phones: dialogs taller than the screen (the filtered
  deck options) scroll, and their buttons stay on the screen.
- iPhone, iPad: Kioku's page in Settings › General › iPhone Storage no longer
  freezes and closes Settings when a collection has thousands of media files.
  Open Kioku once after the update. The Files app no longer lists the
  `collection.media` folder; **Tools › Check Media › View Files** opens it.
- Check Media's report and other read-only texts scroll with a finger; a drag
  selected the text. Hold, then drag to select.
- iPhone, iPad: the app no longer closes when an add-on or a page uses the
  camera or saves a picture to Photos. iOS asks for permission the first time.
- iPad with a hardware keyboard: the page of the Edit window no longer stays
  scrolled away, with its toolbar gone and a blank area below.
- iPhone, Android: the keyboard for Custom Study's "Increase today's new card
  limit" and review limit has a minus key, to lower the limit.
- Kioku RWKV: Show Answer and the answer buttons were cut off at the bottom
  of the review screen, with only their times or the card counts showing
  ([issue #26](https://github.com/krmanik/kioku/issues/26)).
- Android, iPhone, iPad: there is no longer a blank area below the top bar
  after some starts. The bars follow their contents, also after a rotation.
- Small phones: the four answer buttons fit the screen; Easy ran off its
  right edge.
- Android: no more freeze when a window opens, such as the log-in window after
  tapping Sync, while an accessibility service (some password managers and
  phone makers' tools) is on
  ([issue #48](https://github.com/krmanik/kioku/issues/48)).
- Termux: when the app file on the phone is damaged, the first start says so
  and what to do; **Share log** then has the details
  ([issue #49](https://github.com/krmanik/kioku/issues/49)).
- Android: with **User interface size** (Preferences) or zoom (View) at
  anything but 100%, pages were laid out for a desktop's width and ran off
  the screen. They fit it now.

## 0.2.15

- New, experimental: **Kioku RWKV**, a separate app for Android, iPhone and
  iPad with the FSRS-7, RWKV-Curve and RWKV-Instant schedulers of an
  unofficial Anki fork
  ([issue #26](https://github.com/krmanik/kioku/issues/26)). It installs
  next to Kioku and keeps its own collection. Read
  [Kioku RWKV](install/rwkv.md) before you sync it.
- Termux: the app's icon has a small terminal in the corner, to tell it
  from the native Android app.
- Browse and all other lists scroll with a finger as in other phone apps:
  a drag scrolls smoothly and no longer selects the rows it passes, a tap
  selects. Hold a row and drag to select several; hold and let go for its
  menu. Rows in Browse are taller, easier to tap. On iPhone, iPad and
  Android, in the web version and in the Termux app.
- Dark mode: opening a finished deck, Statistics, Deck Options or Import no
  longer flashes light first
  ([issue #45](https://github.com/krmanik/kioku/issues/45)).
- iPhone: the bar with arrows and a check mark above the keyboard no
  longer takes space in the Add, Edit and other windows. While the
  keyboard is open, a button at the top right closes it. Number pads
  keep the bar
  ([issue #46](https://github.com/krmanik/kioku/issues/46)).
- iPad, iPhone: fixed a crash when Cancel or Done above a drop-down's list
  was tapped twice.
- iPad, iPhone: fixed a crash when iOS cancelled a touch (for example
  with a system gesture) on a button that opens a dialog, and the dialog
  was then tapped.
- iPad, iPhone: AnkiConnect answers again after Kioku was in the
  background. It could stop until Kioku was restarted, and used the battery
  meanwhile.
- iPad: the filtered deck options no longer lose their buttons (Build,
  Cancel, Help) in landscape after one of the fields had the keyboard.
  Windows no longer grow past the bottom of the screen when the keyboard
  opens.
- Android: cards zoom with two fingers, as in AnkiDroid
  ([issue #44](https://github.com/krmanik/kioku/issues/44)). The zoom
  stays from card to card and ends when you leave the review.
- iPhone, iPad, Android: a card template or add-on page that sends
  something to Anki the moment it opens no longer has it lost.
- Termux: starting the remote desktop no longer fails now and then with
  "The remote screen (Xvfb) didn't start".

## 0.2.14

Anki 26.11.

- Android: Enter in the typing field of card templates made for AnkiDroid
  (such as the Memrise templates) shows the answer, with a keyboard or the
  on-screen one; it did nothing. Kioku now has AnkiDroid's card functions
  (showAnswer, buttonAnswerEase1–4) that these templates call
  ([issue #37](https://github.com/krmanik/kioku/issues/37)).
- iPhone, iPad: Kioku no longer keeps one processor core busy (a hot
  phone and fast battery drain) after it comes back from the background.
  The old local web server, whose connection iOS had closed, now stops
  when Kioku starts a new one
  ([issue #42](https://github.com/krmanik/kioku/issues/42)).
- Android: Kioku no longer stops responding (or closes and loses the file)
  after a file is picked for File › Import on phones that close apps in
  the background to save memory. If Android closed Kioku's screen while
  the file picker was open, Kioku now starts again and opens the import
  screen with the picked file
  ([issue #38](https://github.com/krmanik/kioku/issues/38)).
- iPhone, iPad, Android: editing a card during review no longer plays its
  audio again after every change. The card is shown again once, with the
  changes, when the Edit window closes
  ([issue #41](https://github.com/krmanik/kioku/issues/41)).
- iPhone, iPad, Android: the bottom bar no longer goes missing at launch,
  with the home screen or a long card cut off until the device was
  rotated ([issue #40](https://github.com/krmanik/kioku/issues/40)).
- iPhone, iPad: Kioku no longer closes when iOS has no screen image to
  draw into (low on memory); the screen keeps its last image for that
  moment.
- iPhone, iPad: the editor's toolbar stays at the top while typing; it
  went off the top of the screen once the keyboard opened. In the Add,
  Edit and Browse windows the fields now end at the keyboard and scroll
  on their own, with Tags and the buttons above the keyboard.

## 0.2.13

Anki 26.09.5.

- Android: the Enter key of the on-screen keyboard checks a typed answer;
  it moved the focus instead
  ([issue #37](https://github.com/krmanik/kioku/issues/37)).
- iPhone, iPad: Kioku could close when a window opened (a loop between
  laying the window out and the screen's safe area).
- iPad: message boxes show all their text in landscape; on iPads wider
  than 1024 points the text ran past the box's right edge.
- iPad, iPhone with a large collection and little memory: the automatic
  backup no longer closes Kioku. If the collection doesn't fit in memory
  the backup is skipped, and File › Create Backup says so.
- iPhone, iPad: Kioku no longer closes when the system runs out of memory
  for an image it draws; it skips that image for a moment.
- Uses less battery with AnkiConnect installed: it checked for other apps
  40 times a second while none was connected; it now wakes when one
  connects ([issue #35](https://github.com/krmanik/kioku/issues/35)).
  Kioku also no longer wakes every second for nothing, and on iPhone and
  iPad a paused sound no longer wakes it 10 times a second.
- iPhone, iPad: uses less battery after you switch back to Kioku. Until
  something changed on screen, the system kept redrawing it at the full
  refresh rate; Kioku now redraws its window once it is back, and the
  system's drawing load drops from 5–7% of a processor core to under 1%.

## 0.2.12

- iPad, iPhone, Android: a JSON error with a very large document no
  longer closes the app; Anki shows the error instead.
- Web on iPhone and iPad: Install from file and Import can choose
  `.ankiaddon`, `.apkg` and `.colpkg` files; the file picker had greyed
  them out ([issue #34](https://github.com/krmanik/kioku/issues/34)).
- Android: the reviewer's Show Answer and answer buttons stay above the
  on-screen keyboard while you type in a card's answer box.
- Preferences › Hide bottom bar / Hide top bar during review on a touch
  screen: tap the card to show the hidden bars, tap again to hide them.
  Answering hides them again. Before, the answer buttons never came back
  without a mouse.
- Web: menus and the reviewer's buttons (Edit, More) work again. Each
  showed an error (`'WebView' has no attribute 'set_touchable'`). A tap
  on a page now closes an open menu, as in the apps.
- iPhone, iPad: after you answer from the bottom buttons, the next
  card's typing box takes the keyboard again, and the on-screen keyboard
  comes up for it
  ([issue #24](https://github.com/krmanik/kioku/issues/24)). Before, the
  box looked focused but typing went nowhere and a card's own key
  handlers got no keys until you tapped the card.
- iPhone, iPad with a keyboard: a card's own key handlers get the keys
  that no Anki shortcut uses, also when nothing on the card has focus,
  as on Anki desktop
  ([issue #31](https://github.com/krmanik/kioku/issues/31)).
- Android 14 and older: the Add window no longer flashes black around
  its editor when the keyboard opens or closes
  ([issue #4](https://github.com/krmanik/kioku/issues/4)).
- Android: the Add window's History button shows its down arrow (▾)
  instead of a box, and other symbols in Anki's windows draw too.
- Add-ons can hide the title bar of their windows, let them reach the
  screen's edges (under the status bar, the home indicator and, in
  landscape, the notch) and hide Anki's menu row
  ([issue #32](https://github.com/krmanik/kioku/issues/32)). See
  [Add-ons](using/addons.md#for-add-on-developers-windows-on-a-phone).
- Windows open at their full-screen size: they no longer show at their
  desktop size for a moment first
  ([issue #33](https://github.com/krmanik/kioku/issues/33)).
- iPhone in landscape: the title bar's **‹ Back** keeps clear of the
  notch.
- Safe mode on iPhone, iPad, Android and the web: Anki without add-ons,
  for an add-on that keeps Kioku from starting
  ([issue #32](https://github.com/krmanik/kioku/issues/32)). Touch and
  hold the app icon › **Start in Safe Mode**; after a start that didn't
  finish Kioku asks; on the web add `?safe=1`. See
  [A broken add-on](using/addons.md#a-broken-add-on).

## 0.2.11

- Sync server on the phone: collections over 300 MB sync normally.
  Before, the server asked for a full sync on every sync and then
  refused the upload with "collection exceeds size limit"
  ([issue #28](https://github.com/krmanik/kioku/issues/28)). The limit is
  now 3 GB.
- Android: no lag with accessibility services that aren't screen
  readers, such as password managers and the phone maker's own
  services. Qt's accessibility support now turns on only for TalkBack
  and other screen readers
  ([issue #22](https://github.com/krmanik/kioku/issues/22)).
- iPhone, iPad: the app declares the location purpose string App Store
  Connect asks for.
- Android 11 and older: Kioku no longer closes right after logging in
  to AnkiWeb, or when a sync ends at once. On a busy or slow phone the
  sync's notification was taken away before Android had shown it, and
  Android then closed the app.
- iPhone, iPad: fixed three crashes from TestFlight reports: after a tap
  on a menu item or button while a text field had the focus, when a
  dialog closed while scrolling with a trackpad or mouse, and when an
  add-on opened the list of a combo box that wasn't on screen.

## 0.2.10

- Manual: step-by-step guide for syncing a computer or tablet with the
  phone's sync server over Wi-Fi, the phone's hotspot or Tailscale, based
  on a tutorial shared in
  [issue #25](https://github.com/krmanik/kioku/issues/25). See
  [Sync server on the phone](features/sync-server.md).
- iOS, Android, Termux app: no "Preferences Corrupt" message after Kioku
  was closed during its first start, for example on the language
  question. Anki saves its settings only later, so the next start found
  an empty settings file. Kioku now starts as on a first run instead.
- iOS, Android, web: Kioku runs on the Python and Qt versions desktop
  Anki uses (Python 3.13, Qt 6.11). Before, it used Python 3.14, and some
  add-ons failed to load there, such as AnkiHub.
- Android: after answering a card, the next card has the keyboard focus
  again, so a `{{type:}}` box and add-ons that listen for keys get the
  typing ([issue #24](https://github.com/krmanik/kioku/issues/24)).
- Android: with a hardware keyboard, Anki's shortcuts (Space, Enter,
  1–4 in the reviewer, and the others) work after you tap a page. Before,
  the page kept every key. Keys still reach text fields and cards that
  listen for them.
- Phones and tablets: the buttons under the deck list (Get Shared,
  Create Deck, Import File) and under a deck's overview are bigger and
  easier to tap.
- iPhone, iPad: **View › Zoom In** and **Zoom Out** make pages bigger
  and smaller again, as do add-ons that zoom. Before, the text stayed the
  same size and the page only moved to the right, which also pushed
  add-ons' charts such as Review Heatmap off the screen.
  **Preferences › User interface size** now also zooms the pages.
- Android: **View › Zoom In** and **Zoom Out**, add-ons that zoom and
  **Preferences › User interface size** zoom the whole page. Before, only
  the text got bigger.
- iPhone, iPad: add-ons find the bundled programs (FFmpeg, MeCab,
  Tesseract, eSpeak NG and the others) when they look for them with
  `shutil.which()`. On a device it found none of them, so such add-ons
  said the program was missing; running them worked.
- Android: Kioku no longer keeps Qt's shader cache. With some graphics
  drivers one cache file grew to almost 2 GB; Kioku read it at every
  start, used 3 GB of memory and stopped responding (seen on the Android
  emulator at a tablet's size).
- Android: the editor's MathJax buttons (Equations menu) work with recent
  versions of Android System WebView. The equation stayed plain text.
- Termux app: Anki starts again inside the desktop. 0.2.9 left out a file
  Preferences › Advanced needs, so the desktop came up without Anki
  ([issue #13](https://github.com/krmanik/kioku/issues/13)). The Termux
  app no longer shows the Gamepad settings: its desktop gets no
  controller input.
- Termux app: Anki runs on the Python and PyQt versions desktop Anki
  uses (Python 3.13, PyQt 6.11), like the iPhone, iPad and Android apps.
  Before, it used Termux's Python 3.14, and add-ons that don't work there
  failed to load, such as AnkiBrain
  ([issue #23](https://github.com/krmanik/kioku/issues/23)).
- iOS: add-ons that other apps connect to, such as AnkiConnect, can keep
  answering after you leave Kioku. Turn on **Preferences › Advanced ›
  Background › Keep running in the background** (off by default). iOS
  pauses apps a few seconds after they leave the screen, so dictionary and
  reader apps couldn't reach AnkiConnect and kept spinning. The option uses
  location updates to keep Kioku running, at the lowest accuracy and
  approximate by default. Kioku ignores the location: nothing is saved or
  sent. Only Kioku's own location request works: add-ons and web pages
  that ask for location get nothing
  ([Add-ons that other apps connect to](using/addons.md#add-ons-that-other-apps-connect-to-iphone-ipad),
  [issue #21](https://github.com/krmanik/kioku/issues/21)).
- iOS, Android: pictures and sounds keep downloading after a sync with
  AnkiWeb when the connection drops. On iPhone, leaving Kioku or locking
  the screen during the download stopped it with "Connection timed out"
  (or an `HttpError` message): the cards were there, but most pictures,
  image occlusion ones included, were missing until the next manual
  sync. Kioku now tries again by itself, and again when you come back
  to it, until the download completes. While it runs, the Sync button
  shows how many files came down.
- iOS: a sync keeps running for a short while after you leave Kioku,
  and the screen doesn't lock while one runs.
- iOS, Android: show and hide the browser's columns with touch, in
  **View › Columns**. Anki offers them in the column headers' context
  menu, which needs a right-click
  ([issue #20](https://github.com/krmanik/kioku/issues/20)).
- iPhone: number fields, such as Custom Study's "Increase today's new
  card limit by", get a **Done** button above the number pad. The pad
  has no Return key, so the keyboard couldn't be closed and covered the
  OK button.

## 0.2.9

- iOS, Android: gamepads and game controllers (Bluetooth or USB: Xbox,
  PlayStation, Switch Pro, 8BitDo…) study and move around Kioku. A shows
  the answer, then answers Good; B, X and Y answer Again, Hard and Easy;
  the d-pad moves through the deck list, dialogs and menus. Set each
  action's buttons by pressing them, per card side, as in AnkiDroid, or
  turn it off, in **Preferences › Advanced › Gamepad › Controls…**
  ([Gamepads and Controllers](features/gamepad.md),
  [issue #18](https://github.com/krmanik/kioku/issues/18)).
- iOS: the editor's formatting buttons work on selected text: bold,
  italic, underline, superscript, subscript, text colour, highlight and
  remove formatting. MathJax and cloze keep the selected text
  ([issue #17](https://github.com/krmanik/kioku/issues/17)).
- iOS: add-ons can record from the microphone, for example with
  `AVAudioRecorder` through rubicon-objc. iOS asks for access the first
  time; before, it closed Kioku
  ([issue #19](https://github.com/krmanik/kioku/issues/19)).
- iOS: a field keeps its caret when it gets the focus back without a tap
  (Tab with a keyboard, back from a dialog); the caret went to the end.
- Self-hosted server (Docker): FFmpeg is in the image, so add-ons that
  use `ffmpeg`, `ffprobe` or `ffplay` work without installing it
  ([issue #15](https://github.com/krmanik/kioku/issues/15)).
- Self-hosted server (Docker): `INSTALL_PACKAGES` installs Debian
  packages that add-ons need when the container starts, such as
  `INSTALL_PACKAGES: "imagemagick sox"`. A restart finds them installed
  and downloads nothing
  ([issue #15](https://github.com/krmanik/kioku/issues/15)).
- Phones with a narrow screen (such as 720 px wide ones) or a larger
  interface size: the main screen fits the screen. The top bar, the
  deck list and the buttons under it were shifted right and cut off
  ([issue #14](https://github.com/krmanik/kioku/issues/14)).
- Android phones with an older system WebView (before Chrome 105, such
  as Android 11's built-in one without updates): the deck list fits the
  screen again; its Learn and Due columns ran off the right side.
- iOS, Android: add-ons with a hidden page, such as Contanki, no longer
  leave a white box over the top left of the main window.
- Phones: the top bar's buttons wrap to a second row when their labels
  are too long for the screen (Russian, German). They ran off both sides.
- iOS: no crash after shaking the device and choosing Undo. Shake to
  undo and the three-finger undo gestures are off; use Anki's Undo
  (Edit menu or Cmd-Z).
- iPad: no crash on a touch after using an Apple Pencil.
- iPad (iPadOS 26): the iPad's menu bar (swipe down from the top of the
  screen) has Anki's menus, with their ⌘ shortcuts, instead of empty File,
  Edit, Format, View, Window and Help menus. Browse's menus are there while
  Browse is open. Anki's own menu row stays; with the iPad's menu bar
  always shown, turn it off with **View › Show Menu Row**. Anki's View ›
  Full Screen is called **Hide Toolbars** on the iPad, next to the iPad's
  own Window › Full Screen.
- iOS, Android: `kioku://` links let other apps and Shortcuts add notes,
  sync and search, with AnkiMobile's actions and parameters
  ([kioku:// links](features/links.md)).

## 0.2.8

Anki 26.09.4.

- Termux: Kioku 0.2.7 didn't start ("the sip module implements ABI v13.0
  to v13.12"): a Termux update of PyQt6 needed a newer sip module than the
  one in the app. The build now picks the sip module PyQt6 needs.
- Android: turning the sync server on and off again quickly no longer
  closes the app.

## 0.2.7

- Pictures and sounds attached with the paperclip or recorded with the
  microphone show in the field right away. They used to show only after
  opening the field's HTML editor (`<>`).
- Pictures copied in another app can be pasted into a field on Android, and
  pictures, sounds and videos can be dropped onto a field.
- Anki Leaderboard's table on the home screen scrolls sideways in its own
  box on phones, like the deck list. It used to make the whole home screen
  wider than the screen and zoom it out.
- Card preview on phones shows the whole answer: an image occlusion card's
  Toggle Masks button and Back Extra were cut off under the picture.
- Kioku Web shows pictures whose file name contains `#` or `%` (they were
  missing, e.g. on image occlusion cards).
- Android 14 and older: the edges of the Add, Edit and Browse windows no
  longer flash black when the keyboard opens or closes.
- Tapping next to a field (just above or below it, or between two fields)
  moves to that field instead of closing the keyboard: on iPhone the keyboard
  used to pop up and go down again.
- iPhone and iPad in dark mode: pages no longer flash white when they open
  (the deck list at start, Add, Browse).

## 0.2.6

Add-ons that start programs, read PDFs or import native packages now work on
iOS and Android.

- The apps include FFmpeg, MeCab, KAKASI, Tesseract (English, Japanese,
  Chinese, Korean), eSpeak NG, LAME and cwebp, the programs add-ons such as
  Japanese Support, AJT Media Converter and OCR add-ons start. An add-on's
  own copy of one of them (made for Windows, macOS or Linux) is replaced by
  Kioku's.
- numpy, Pillow and cryptography for add-ons that import them.
- PDF add-ons such as Incremento: `PyQt6.QtPdf` and PyMuPDF 1.28 are built
  in, and add-ons' pdf.js readers can open local files (also Termux).
- Chinese word segmentation (jieba), code highlighting (Pygments),
  Tesseract's OCR languages and eSpeak NG's voices are not in the app. Kioku
  offers to download them when an add-on needs them, and
  **Tools › Add-ons › Extra Files…** downloads, updates and removes them.
  [Details](using/addons.md#extra-files-for-add-ons)
- Smaller app despite all this: about 215 MB installed on iPhone, a 94 MB
  APK on Android.
- On phone screens, add-on panels that open on the side go under the main
  view; several panels become tabs, and ▲ / ▼ expand a panel or split the
  screen again (also Termux).
- Syncing with AnkiWeb keeps going when you leave the app, with a
  notification while it runs. Leaving during the first download used to fail
  it with a network error and leave the deck list empty (Android).
- A sync error while switching profiles is now shown. It used to stay hidden
  and block the app until a restart (Android).
- HTTPS (sync, downloads) no longer fails after Android frees storage by
  clearing app caches (Android).
- Menus opened from a page (the review screen's **More**) show where you
  tapped and close on a tap outside them (iOS, Android).
- A hardware keyboard's Space and Return turn cards over after a tap on the
  card (iOS).
- Database writes from some add-ons no longer fail with "SQL statements in
  progress" (iOS).
- The first-run language list shows the selected row in dark mode (Android).

## Self-hosted server (Docker)

New: `ghcr.io/krmanik/kioku-desktop`, Anki desktop 26.09.3 on your server
or NAS, used from any browser. Your collection, media and add-ons stay on
the server; the browser only shows Anki's screen.
[Guide](install/self-hosted.md).

## 0.2.5

- Preferences › User interface size works (50–200%), and Preferences pages
  scroll instead of squeezing their rows (iOS, Android).
- No black flash when the keyboard opens in Add and Browse; the Add
  window's tags and buttons stay above the keyboard (Android).
- **Sync server on the phone** and **AnkiDroid's media** (Termux), like the
  native variants.
- Remote desktop: a custom screen size from 640 × 480 to 7680 × 4320, and
  its own interface size (Termux).
- Fixed a crash on a tap after a window or dialog closed (iOS).

## 0.2.4

- Add-on pages fit the phone screen; the deck list no longer flickers from
  desktop to phone layout (iOS, Android).
- Browse: add-on buttons next to the search box get their own row, and the
  sidebar edge is wider and easier to drag (iOS, Android).
- The progress window has a Cancel button and shows as a small card (iOS,
  Android).
- No more freezes at start or when opening Preferences or a menu while an
  accessibility service (a password manager, Switch Access) is on (Android).

## 0.2.3

Anki 26.09.3.

- **TestFlight** builds for iPhone and iPad ([sign up](https://forms.gle/fw4YMTdGbgD8nqPe8)).
- Full screen: swipe right to get **Exit Full Screen** (iOS, Android).
- Add-on side panels and pop-ups fit the phone; tooltips fit its width
  (iOS, Android).
- Anki's update prompt points to Kioku's releases.

## 0.2.2

Anki 26.08.1.

New:

- **Sync server on the phone** (iOS, Android, Preferences › Advanced): AnkiDroid,
  Kioku's profiles and Anki on your computers can sync with the phone instead
  of AnkiWeb. [Guide](features/sync-server.md).
- **AnkiDroid's media** (Android): a profile can use AnkiDroid's media folder, and
  syncs when you switch between the apps. [Guide](features/ankidroid.md).
- **Remote desktop** (Termux): use the phone's Anki from a computer's web browser
  or VNC viewer. [Guide](features/remote-desktop.md).
- **`{{tts}}` text-to-speech** with the phone's voices (iOS, Android).
- **Statistics › Save PDF** on iPhone (iOS).
- **Ogg/Opus card audio** on iPhone (iOS).
- The review screen's **Edit** and **More** are in the Edit menu (iOS, Android).

Fixed:

- Crash right after choosing the language on first start with VoiceOver or
  another accessibility feature on, and on iOS 18 (iOS).
- The keyboard's Enter key now submits Browse's search, prompts and the login
  (Android).
- Status and navigation bars disappeared after another app's popup, such as
  the "Open with" chooser (Android).
- Power off in the Termux desktop didn't end the session (Termux).

iOS = iPhone/iPad, Android = Android native, Termux = Android Termux.

## Earlier

See [GitHub Releases](https://github.com/krmanik/kioku/releases).
