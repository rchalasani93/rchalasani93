"""Convert an image to ASCII art for the profile card.

Usage:
  python tools/ascii_art.py photo.jpg > ascii.txt
  (a PNG with a transparent background gives the cleanest result)
  python tools/ascii_art.py --logo > ascii.txt   (draws the RC ring logo)

Needs Pillow (pip install pillow). Only run locally; the daily workflow
reads ascii.txt and does not need Pillow.
"""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

COLS, ROWS = 64, 46  # card draws the art at 9.6px, 11px line height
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
    """Square-ish crop for plain images; a cut-out PNG (transparent background)
    keeps its own framing. Crop to roughly 368x506 (64x46 cells of 5.76x11 px)."""
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA"):
        alpha = im.getchannel("A")
        gray = im.convert("L")
    else:
        gray = im.convert("L")
        w, h = gray.size
        cw = min(w, int(h * 368 / 506))
        ch = int(cw * 506 / 368)
        box = ((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)
        gray = gray.crop(box)
        alpha = Image.new("L", gray.size, 255)
    gray = ImageOps.equalize(gray, mask=alpha.point(lambda a: 255 if a > 128 else 0))
    gray = gray.filter(ImageFilter.UnsharpMask(radius=8, percent=220, threshold=1))
    gray = gray.resize((COLS, ROWS), Image.LANCZOS)
    alpha = alpha.resize((COLS, ROWS), Image.LANCZOS)
    g, a = gray.load(), alpha.load()
    top = len(RAMP) - 1
    lines = []
    for y in range(ROWS):
        row = ""
        for x in range(COLS):
            if a[x, y] < 110:
                row += " "  # background stays empty
            else:
                # start at index 1 so dark hair still draws as a faint outline
                row += RAMP[1 + g[x, y] * (top - 1) // 255]
        lines.append(row.rstrip())
    return "\n".join(lines)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = logo() if sys.argv[1] == "--logo" else Image.open(sys.argv[1])
    print(to_ascii(src))
