"""The app icons: two flashcards with a symbol, flat, on white, different
enough to be told apart on one home screen:

  kioku   blue, a star                      Kioku (iOS, Android, web, desktop)
  termux  the same with a small terminal    Kioku in Termux
          at the bottom right
  rwkv    purple, a network                 Kioku RWKV (shared/rwkv.env)

One geometry (a 100×100 design grid) gives every icon file:
  shared/icon/kioku-1024.png                     AltStore source
  shared/icon/kioku.svg, kioku-termux.svg, kioku-rwkv.svg
                                                 READMEs (rounded white tile)
  docs/manual/src/images/icon-<app>.svg          the manual (same SVGs)
  termux/rootfs-overlay/share/ankidx/theme/kioku.svg
                                                 logo in the Termux desktop's
                                                 Settings (Termux's SVG)
  ios/res/Assets.xcassets/AppIcon.appiconset/icon-1024.png
  ios/res/Assets.xcassets/AppIcon-rwkv.appiconset/icon-1024.png
                                                 iOS app icons (full square, no
                                                 transparency; iOS rounds them)
  android/package/res/drawable/ic_launcher_foreground.xml
  android/package-rwkv/res/drawable/ic_launcher_foreground.xml
  termux/app/src/main/res/drawable/ic_launcher_foreground.xml
                                                 Android adaptive icon layer,
                                                 scaled into the 66 dp safe zone
  termux/app/src/main/res/mipmap-xxhdpi/ic_launcher.png
                                                 Termux app's icon before
                                                 Android 8 (144 px)

Usage: python3 shared/tools/make_icon.py   (from anywhere; rewrites the files;
needs Pillow)
"""

import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKGROUND = "#FFFFFF"
SYMBOL = "#FFFFFF"
# app: (back card, front card)
CARDS = {
    "kioku": ("#BFDBFE", "#2563EB"),
    "termux": ("#BFDBFE", "#2563EB"),
    "rwkv": ("#DDD6FE", "#7C3AED"),
}

# (box x0, y0, x1, y1, corner radius, rotation in degrees) in the 100 grid
BACK = ((36, 17, 76, 73), 7, 9)
FRONT = ((24, 27, 64, 83), 7, -5)
STAR_CENTER, STAR_OUTER, STAR_INNER, STAR_ROTATION = (44, 56), 14.5, 6.2, -5
STAR_ROUNDING = 2.6  # stroke width that rounds the star's points

# Termux's terminal: a dark tile with >_, a white gap around it
BADGE, BADGE_RADIUS, BADGE_GAP, BADGE_COLOR = (57.5, 60.5, 81.5, 84.5), 6, 2.6, "#0F172A"


def rounded_rect(box, r, angle, steps=12):
    x0, y0, x1, y1 = box
    points = []
    for cx, cy, start in ((x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270),
                          (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90)):
        for i in range(steps + 1):
            a = math.radians(start + 90 * i / steps)
            points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return rotate(points, (x0 + x1) / 2, (y0 + y1) / 2, angle)


def rotate(points, cx, cy, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in points]


def star():
    cx, cy = STAR_CENTER
    points = []
    for i in range(10):
        radius = STAR_OUTER if i % 2 == 0 else STAR_INNER
        a = math.radians(-90 + STAR_ROTATION + i * 36)
        points.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
    return points


def symbol(app):
    """What is drawn on the front card (tilted like it) or on the badge: lines
    (points, width, with round ends) and dots (center, radius). The star of
    Kioku and Termux is drawn apart from these."""
    def tilt(*points):
        return rotate(points, 44, 55, FRONT[2])

    if app == "termux":  # >_
        return [([(63, 67), (68.5, 72.5), (63, 78)], 3.4), ([(71, 78.3), (76, 78.3)], 3.4)], []
    if app == "rwkv":
        center, others = (43.5, 55.5), ((33.5, 49), (34.5, 63), (53.5, 45.5), (54, 65.5))
        return ([(tilt(center, p), 2.8) for p in others],
                [(tilt(center)[0], 5)] + [(tilt(p)[0], 3.9) for p in others])
    return [], []


def png(size, app="kioku"):
    from PIL import Image, ImageDraw, ImageFilter

    back, front = CARDS[app]
    big = size * 4
    k = big / 100

    def scaled(points):
        return [(x * k, y * k) for x, y in points]

    def dot(d, center, radius):
        (x, y), = scaled([center])
        d.ellipse([x - radius * k, y - radius * k, x + radius * k, y + radius * k], fill=SYMBOL)

    img = Image.new("RGB", (big, big), BACKGROUND)
    d = ImageDraw.Draw(img)
    d.polygon(scaled(rounded_rect(*BACK)), fill=back)
    d.polygon(scaled(rounded_rect(*FRONT)), fill=front)
    if app != "rwkv":
        # round the star's points: blur a sharp star and threshold it
        mask = Image.new("L", (big, big), 0)
        ImageDraw.Draw(mask).polygon(scaled(star()), fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(STAR_ROUNDING / 2 * k)).point(
            lambda v: 255 if v > 140 else 0)
        img.paste(Image.new("RGB", (big, big), SYMBOL), (0, 0), mask)
    for points, color in badge(app):
        d.polygon(scaled(points), fill=color)
    lines, dots = symbol(app)
    for points, width in lines:
        d.line(scaled(points), fill=SYMBOL, width=round(width * k))
        for point in points:
            dot(d, point, width / 2)
    for center, radius in dots:
        dot(d, center, radius)
    return img.resize((size, size), Image.LANCZOS)


def badge(app):
    """The tiles of Termux's terminal, back to front: (points, color)."""
    if app != "termux":
        return []
    x0, y0, x1, y1 = BADGE
    g = BADGE_GAP
    return [(rounded_rect((x0 - g, y0 - g, x1 + g, y1 + g), BADGE_RADIUS + g, 0), BACKGROUND),
            (rounded_rect(BADGE, BADGE_RADIUS, 0), BADGE_COLOR)]


def path(points, close=True):
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in points) + ("Z" if close else "")


def circle(center, radius):
    (x, y), r = center, f"{radius:.2f}"
    return (f"M{x - radius:.2f},{y:.2f}a{r},{r} 0,1 0,{2 * radius:.2f},0"
            f"a{r},{r} 0,1 0,-{2 * radius:.2f},0Z")


def android_vector(app="kioku"):
    # 108 dp canvas; content as large as fits in the 66 dp safe circle
    corners = rounded_rect(*BACK) + rounded_rect(*FRONT) + [p for t in badge(app)[1:] for p in t[0]]
    scale = 33 / max(math.hypot(x - 50, y - 50) for x, y in corners)
    center = 54

    def moved(points):
        return [(center + (x - 50) * scale, center + (y - 50) * scale) for x, y in points]

    def element(**attributes):
        lines = "\n".join(f'        android:{k}="{v}"' for k, v in attributes.items())
        return f"    <path\n{lines} />\n"

    back, front = CARDS[app]
    body = element(fillColor=back, pathData=path(moved(rounded_rect(*BACK))))
    body += element(fillColor=front, pathData=path(moved(rounded_rect(*FRONT))))
    if app != "rwkv":
        body += element(fillColor=SYMBOL, strokeColor=SYMBOL,
                        strokeWidth=f"{STAR_ROUNDING * scale:.2f}", strokeLineJoin="round",
                        pathData=path(moved(star())))
    for points, color in badge(app):
        body += element(fillColor=color, pathData=path(moved(points)))
    lines, dots = symbol(app)
    for points, width in lines:
        body += element(strokeColor=SYMBOL, strokeWidth=f"{width * scale:.2f}",
                        strokeLineCap="round", strokeLineJoin="round",
                        pathData=path(moved(points), close=False))
    for point, radius in dots:
        body += element(fillColor=SYMBOL, pathData=circle(moved([point])[0], radius * scale))
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Generated by shared/tools/make_icon.py; do not edit. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
{body}</vector>
"""


def svg(app="kioku"):
    back, front = CARDS[app]
    body = ""
    if app != "rwkv":
        body += (f'  <path fill="{SYMBOL}" stroke="{SYMBOL}" stroke-width="{STAR_ROUNDING}" '
                 f'stroke-linejoin="round" d="{path(star())}"/>\n')
    for points, color in badge(app):
        body += f'  <path fill="{color}" d="{path(points)}"/>\n'
    lines, dots = symbol(app)
    for points, width in lines:
        body += (f'  <path fill="none" stroke="{SYMBOL}" stroke-width="{width}" '
                 f'stroke-linecap="round" stroke-linejoin="round" d="{path(points, close=False)}"/>\n')
    for (x, y), radius in dots:
        body += f'  <circle fill="{SYMBOL}" cx="{x:.2f}" cy="{y:.2f}" r="{radius}"/>\n'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="200" height="200">
  <!-- Generated by shared/tools/make_icon.py; do not edit. -->
  <rect x="0.5" y="0.5" width="99" height="99" rx="22" fill="{BACKGROUND}" stroke="#E2E8F0"/>
  <path fill="{back}" d="{path(rounded_rect(*BACK))}"/>
  <path fill="{front}" d="{path(rounded_rect(*FRONT))}"/>
{body}</svg>
"""


# every file but the PNGs: {path: text} (shared/tests/test_icons.py)
TEXTS = {
    "shared/icon/kioku.svg": svg("kioku"),
    "shared/icon/kioku-termux.svg": svg("termux"),
    "shared/icon/kioku-rwkv.svg": svg("rwkv"),
    "docs/manual/src/images/icon-kioku.svg": svg("kioku"),
    "docs/manual/src/images/icon-termux.svg": svg("termux"),
    "docs/manual/src/images/icon-rwkv.svg": svg("rwkv"),
    "termux/rootfs-overlay/share/ankidx/theme/kioku.svg": svg("termux"),
    "android/package/res/drawable/ic_launcher_foreground.xml": android_vector("kioku"),
    "android/package-rwkv/res/drawable/ic_launcher_foreground.xml": android_vector("rwkv"),
    "termux/app/src/main/res/drawable/ic_launcher_foreground.xml": android_vector("termux"),
}
# {path: (size, app)}
PNGS = {
    "shared/icon/kioku-1024.png": (1024, "kioku"),
    "ios/res/Assets.xcassets/AppIcon.appiconset/icon-1024.png": (1024, "kioku"),
    "ios/res/Assets.xcassets/AppIcon-rwkv.appiconset/icon-1024.png": (1024, "rwkv"),
    "termux/app/src/main/res/mipmap-xxhdpi/ic_launcher.png": (144, "termux"),
}


if __name__ == "__main__":
    for name, text in TEXTS.items():
        (ROOT / name).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / name).write_text(text)
        print(name)
    for name, (size, app) in PNGS.items():
        (ROOT / name).parent.mkdir(parents=True, exist_ok=True)
        png(size, app).save(ROOT / name)
        print(name)
