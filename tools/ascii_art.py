"""Convert an image to ASCII art for the profile card.

Usage:
  python tools/ascii_art.py photo.jpg > ascii.txt
  python tools/ascii_art.py --logo > ascii.txt   (draws the RC ring logo)

Needs Pillow (pip install pillow). Only run locally; the daily workflow
reads ascii.txt and does not need Pillow.
"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

COLS, ROWS = 40, 25
# Dark to light. The card text is light on dark, so dense glyphs = bright pixels.
RAMP = " .,:;'`^!|ijlrtfkmMH%N@"


def logo():
    size = 800
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    d.ellipse([40, 40, size - 40, size - 40], outline=255, width=46)
    d.ellipse([130, 130, size - 130, size - 130], outline=150, width=10)
    font = None
    for name in ("DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf", "Georgia Bold.ttf"):
        try:
            font = ImageFont.truetype(name, 330)
            break
        except OSError:
            continue
    font = font or ImageFont.load_default()
    d.text((size / 2, size / 2), "RC", font=font, fill=255, anchor="mm")
    return im


def to_ascii(im):
    im = ImageOps.exif_transpose(im).convert("L")
    w, h = im.size
    side = min(w, h)
    im = im.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2))
    im = ImageOps.autocontrast(im)
    # Monospace cells are about twice as tall as wide.
    im = im.resize((COLS, ROWS), Image.LANCZOS)
    px = im.load()
    lines = []
    for y in range(ROWS):
        row = "".join(RAMP[px[x, y] * (len(RAMP) - 1) // 255] for x in range(COLS))
        lines.append(row.rstrip())
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = logo() if sys.argv[1] == "--logo" else Image.open(sys.argv[1])
    print(to_ascii(src))
