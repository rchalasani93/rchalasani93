"""Generate the static README art in assets/: wave header/footer and the
typing-text banner. Run once after editing; the files are committed.

  python tools/make_assets.py
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
AMBER, AMBER_DEEP = "#e0a73f", "#b07d22"

TYPING_LINES = [
    "Hi, I'm Rajesh Chalasani",
    "Java Full Stack Developer",
    "Spring Boot · Angular · AWS",
    "8+ years building web apps",
]


def wave(flip):
    w, h = 1200, 120
    back = "M0,0 H1200 V58 C1010,110 820,22 600,62 C390,100 190,36 0,78 Z"
    front = "M0,0 H1200 V40 C980,96 800,8 590,48 C380,88 170,18 0,60 Z"
    tf = ' transform="matrix(1 0 0 -1 0 {})"'.format(h) if flip else ""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        'preserveAspectRatio="none" role="img" aria-label="">\n'
        '<g{tf}>\n<path d="{back}" fill="{deep}" opacity="0.55"/>\n<path d="{front}" fill="{amber}"/>\n</g>\n</svg>\n'
    ).format(w=w, h=h, tf=tf, back=back, front=front, deep=AMBER_DEEP, amber=AMBER)


def typing():
    width, height, size = 620, 54, 26
    char_w = size * 0.6  # monospace advance; textLength pins it
    type_s, hold_s, erase_s, gap_s = 1.6, 1.6, 0.7, 0.3
    slot = type_s + hold_s + erase_s + gap_s
    total = slot * len(TYPING_LINES)

    def kt(t):
        return round(t / total, 4)

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        'role="img" aria-label="{label}">'.format(w=width, h=height, label=escape(" / ".join(TYPING_LINES))),
        "<defs>",
    ]
    body = []
    for i, line in enumerate(TYPING_LINES):
        tw = round(len(line) * char_w, 1)
        x0 = round((width - tw) / 2, 1)
        s = i * slot
        times = [0, s, s + type_s, s + type_s + hold_s, s + type_s + hold_s + erase_s, total]
        widths = [0, 0, tw, tw, 0, 0]
        # drop the leading duplicate for the first line
        if s == 0:
            times, widths = times[1:], widths[1:]
        key_times = ";".join(str(kt(t)) for t in times)
        w_vals = ";".join(str(v) for v in widths)
        x_vals = ";".join(str(round(x0 + v, 1)) for v in widths)
        on_from, on_to = kt(s), kt(s + type_s + hold_s + erase_s)
        op_times = "0;{};{};1".format(on_from, on_to) if on_from > 0 else "0;{};1".format(on_to)
        op_vals = "0;1;0;0" if on_from > 0 else "1;0;0"
        parts.append(
            '<clipPath id="c{i}"><rect x="{x0}" y="0" width="0" height="{h}">'
            '<animate attributeName="width" dur="{d}s" repeatCount="indefinite" keyTimes="{kt}" values="{wv}"/>'
            "</rect></clipPath>".format(i=i, x0=x0, h=height, d=total, kt=key_times, wv=w_vals)
        )
        body.append(
            '<text x="{x0}" y="36" textLength="{tw}" lengthAdjust="spacingAndGlyphs" clip-path="url(#c{i})">{t}</text>'.format(
                x0=x0, tw=tw, i=i, t=escape(line))
        )
        body.append(
            '<rect y="12" width="3" height="30" fill="{a}" opacity="0">'
            '<animate attributeName="x" dur="{d}s" repeatCount="indefinite" keyTimes="{kt}" values="{xv}"/>'
            '<animate attributeName="opacity" dur="{d}s" repeatCount="indefinite" calcMode="discrete" '
            'keyTimes="{ot}" values="{ov}"/></rect>'.format(
                a=AMBER, d=total, kt=key_times, xv=x_vals, ot=op_times, ov=op_vals)
        )
    parts.append("</defs>")
    parts.append(
        '<g font-family="Consolas, Menlo, \'DejaVu Sans Mono\', monospace" font-size="{}" fill="{}">'.format(size, AMBER)
    )
    parts.extend(body)
    parts.append("</g>\n</svg>\n")
    return "\n".join(parts)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, svg in [("header.svg", wave(False)), ("footer.svg", wave(True)), ("typing.svg", typing())]:
        with open(os.path.join(OUT, name), "w") as f:
            f.write(svg)
        print("wrote", name)
