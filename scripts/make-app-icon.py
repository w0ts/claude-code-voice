#!/usr/bin/env python3
"""Renders the app icon (Finder, Login Items, the installer) into Shared/Assets.xcassets/AppIcon.appiconset.

Same picture as the menu bar icon (scripts/make-icons.py): a starburst with two sound waves, in Claude's orange on
a dark macOS squircle. The burst is drawn here as vectors, since the tray PNGs in Claude.app are only 72 px.
Layout follows Apple's macOS grid: a 1024 canvas, an 824 squircle at 100, a soft shadow in the margin."""
import json, math, os
from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "Shared", "Assets.xcassets", "AppIcon.appiconset")
SS = 4                                          # supersampling
CANVAS, BOX, INSET = 1024, 824, 100             # Apple's macOS icon grid
ORANGE = (217, 119, 87, 255)                    # #d97757, as on the site
TOP, BOTTOM = (44, 43, 40), (20, 20, 19)        # background gradient
UNIT = 23                                       # one menu bar point, in 1024-canvas pixels (26 x 18 points -> ~600 px)
SPOKES = (1.00, 0.86, 0.95, 0.82, 1.00, 0.90, 0.84, 0.97, 0.88, 1.00, 0.83, 0.93)   # irregular, hand-drawn feel


def squircle_mask(size: int, inset: float, box: float) -> Image.Image:
    """A superellipse (n = 5) close to Apple's continuous-corner icon shape."""
    mask = Image.new("L", (size, size), 0)
    a, cx, n = box / 2, inset + box / 2, 5
    pts = []
    for i in range(720):
        t = 2 * math.pi * i / 720
        c, s = math.cos(t), math.sin(t)
        pts.append((cx + a * math.copysign(abs(c) ** (2 / n), c), cx + a * math.copysign(abs(s) ** (2 / n), s)))
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    return mask


def stroke(d: ImageDraw.ImageDraw, p0: tuple, p1: tuple, width: float, fill: tuple) -> None:
    """A line with round caps."""
    d.line([p0, p1], fill=fill, width=int(width))
    for x, y in (p0, p1):
        d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=fill)


def arc(d: ImageDraw.ImageDraw, centre: tuple, r: float, width: float, fill: tuple, half_angle: float = 40) -> None:
    cx, cy = centre
    outer = r + width / 2                       # Pillow strokes an arc inward from its box
    d.arc([cx - outer, cy - outer, cx + outer, cy + outer], -half_angle, half_angle, fill=fill, width=int(width))
    for a in (-half_angle, half_angle):
        x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        d.ellipse([x - width / 2, y - width / 2, x + width / 2, y + width / 2], fill=fill)


def render_master() -> Image.Image:
    s, u = CANVAS * SS, UNIT * SS
    mask = squircle_mask(s, INSET * SS, BOX * SS)

    bg = Image.new("RGBA", (s, s))
    grad = ImageDraw.Draw(bg)
    for y in range(s):
        k = y / (s - 1)
        grad.line([(0, y), (s, y)], fill=tuple(round(TOP[i] + (BOTTOM[i] - TOP[i]) * k) for i in range(3)) + (255,))

    art = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    left = (INSET + (BOX - 24.5 * UNIT) / 2) * SS     # burst left edge to outer wave: ~24.5 points
    mx, my, r = left + 9 * u, s / 2, 9 * u
    for i, length in enumerate(SPOKES):
        t = math.radians(i * 360 / len(SPOKES) - 90 + 7)
        tip = r * length - 0.8 * u
        stroke(d, (mx + 0.9 * u * math.cos(t), my + 0.9 * u * math.sin(t)),
               (mx + tip * math.cos(t), my + tip * math.sin(t)), 1.7 * u, ORANGE)
    for radius in (4, 7):
        arc(d, (mx + 7.5 * u, my), radius * u, 1.5 * u, ORANGE)

    tile = Image.alpha_composite(bg, art)
    tile.putalpha(ImageChops.multiply(tile.getchannel("A"), mask))

    shadow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    shadow.putalpha(mask.point(lambda v: v * 0.35))
    shadow = shadow.transform((s, s), Image.AFFINE, (1, 0, 0, 0, 1, -10 * SS)).filter(ImageFilter.GaussianBlur(14 * SS))
    return Image.alpha_composite(shadow, tile).resize((CANVAS, CANVAS), Image.LANCZOS)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    master = render_master()
    images = []
    for pt in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            px = pt * scale
            fn = f"icon_{pt}x{pt}{'' if scale == 1 else '@2x'}.png"
            (master if px == CANVAS else master.resize((px, px), Image.LANCZOS)).save(os.path.join(OUT, fn))
            images.append({"idiom": "mac", "size": f"{pt}x{pt}", "scale": f"{scale}x", "filename": fn})
    with open(os.path.join(OUT, "Contents.json"), "w") as f:
        json.dump({"images": images, "info": {"version": 1, "author": "xcode"}}, f, indent=2)


if __name__ == "__main__":
    main()
