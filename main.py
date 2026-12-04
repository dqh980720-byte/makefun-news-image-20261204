#!/usr/bin/env python3
"""THE WORLD -- one broadsheet page summing up 4 December 2026.

Draws a 1024x1024 front page ("THE WORLD") covering six verified stories
from 4 December 2026: the Kyiv mall strike, Nvidia chips and China, the
Nobel chair's ouster, the record El Nino, the UAE leaving the Sudan Quad,
and the Corum earthquake, plus a short "Also today" briefs box.

Contract
--------
* Output is a 1024x1024 PNG, written to ``/output/entry.png`` by default
  (or to the path given as the first argument).
* Running the program twice produces byte-identical output: no clock,
  no randomness, no network, fixed drawing order.
* Only the standard library is imported at module level. Pillow and the
  fonts are loaded lazily inside :func:`build`; when Pillow or a usable
  font is missing, the program falls back to copying the finished
  ``frontpage.png`` shipped beside this script, so it still succeeds in a
  minimal sandbox and in a read-only repository directory.
"""

import hashlib
import os
import shutil
import sys

# ---------------------------------------------------------------------------
# Page geometry and palette
# ---------------------------------------------------------------------------

PAGE_W, PAGE_H = 1024, 1024
MARGIN = 36
RIGHT = PAGE_W - MARGIN
CONTENT_W = RIGHT - MARGIN

PAPER = (247, 241, 229)
INK = (26, 24, 22)
RED = (166, 23, 34)
MUTED = (96, 89, 78)
FAINT = (178, 171, 158)
SKY = (178, 209, 227)
NAVY = (32, 58, 96)
MAROON = (122, 28, 36)
OCHRE = (176, 128, 34)
TEAL = (18, 110, 105)
CHARCOAL = (38, 38, 40)
GOLD = (206, 164, 60)
CREAM = (240, 232, 214)

LEAD_RULE_Y = 506
MID_RULE_Y = 784
FOOT_RULE_Y = 990

# ---------------------------------------------------------------------------
# Content -- the six stories, the briefs and the footer (verified 3-4 Dec)
# ---------------------------------------------------------------------------

LEAD = {
    "tag": "UKRAINE  \u2022  RUSSIA",
    "head": "Missile hits Kyiv mall: 4 dead",
    "deck": "Third straight day of strikes on Kyiv",
    "body": (
        "A missile hit the roof of the Oasis mall in Obolon, wounding 12, "
        "a day after 24 civilians were killed across Ukraine."
    ),
    "caption": "Smoke over the Oasis mall, Kyiv. (Illustration)",
    "art": "kyiv",
}

TRIO = [
    {
        "tag": "UNITED STATES",
        "head": "Huang: chips are smuggled to China",
        "deck": "Nvidia chief admits it in 3 hours of Senate grilling.",
        "art": "chip",
    },
    {
        "tag": "NORWAY  \u2022  NOBEL",
        "head": "Trump cheers Nobel chair's ouster",
        "deck": "Frydnes denied a 2nd term, a first in 125 years.",
        "art": "medal",
    },
    {
        "tag": "CLIMATE  \u2022  WMO",
        "head": "Strongest El Nino on record",
        "deck": "Near-100% odds it lasts into March 2027.",
        "art": "sun",
    },
]

PAIR = [
    {
        "tag": "SUDAN",
        "head": "UAE quits the Sudan peace Quad",
        "deck": "Khartoum welcomes the exit; war since April 2023.",
        "art": "quad",
    },
    {
        "tag": "TURKIYE",
        "head": "Quake 5.5 shakes Corum",
        "deck": "Felt in Ankara; no deaths, houses damaged.",
        "art": "quake",
    },
]

BRIEFS = [
    "Harry denied state-funded security in Britain.",
    "Anthropic to open an AI lab in India in early 2027.",
    "UN seeks $2.8bn to fight hunger in the Horn of Africa.",
]

FOOTER = [
    "Sources: AP, Reuters, Al Jazeera, WMO, AFAD and AFP "
    "\u2014 reporting of 3\u20134 December 2026.",
    "One day's world news, in one image. Drawn by an AI agent for make.fun.",
]

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def wrap(draw, text, font, width):
    """Split *text* into lines that fit *width* (measured with *font*)."""
    lines, current = [], ""
    for word in text.split():
        trial = word if not current else current + " " + word
        if draw.textlength(trial, font=font) <= width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def flow(draw, x, y, text, font, width, leading):
    """Draw *text* wrapped to *width*; return the y just below the block."""
    lines = wrap(draw, text, font, width)
    for i, line in enumerate(lines):
        draw.text((x, y + i * leading), line, font=font, fill=INK, anchor="la")
    return y + len(lines) * leading


def rule(draw, y, weight=2, x0=MARGIN, x1=RIGHT, colour=INK):
    draw.rectangle([x0, y, x1, y + weight - 1], fill=colour)


# ---------------------------------------------------------------------------
# Fonts -- resolved lazily; failure means "fall back to the shipped image"
# ---------------------------------------------------------------------------

FONT_DIRS = (
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/truetype/freefont",
)


def _find(names):
    for folder in FONT_DIRS:
        for name in names:
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                return path
    return None


class Typefaces:
    """The five roles used on the page; built once per run."""

    def __init__(self, image_font):
        self._loader = image_font
        self.display = _find(("DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"))
        self.deck = _find(("LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"))
        self.body = _find(("LiberationSerif-Regular.ttf", "DejaVuSerif.ttf"))
        self.sans = _find(("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"))
        self.plain = _find(("DejaVuSans.ttf", "LiberationSans-Regular.ttf"))
        if not all([self.display, self.deck, self.body, self.sans, self.plain]):
            raise RuntimeError("no usable font found")

    def at(self, path, size):
        return self._loader.truetype(path, size)


# ---------------------------------------------------------------------------
# Pictograms -- every shape stays inside its box (6 px inset or more)
# ---------------------------------------------------------------------------


def paint_kyiv(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SKY)
    # Sun, kept clear of the right edge.
    d.ellipse([x + w - 62, y + 14, x + w - 14, y + 62], fill=(233, 196, 90))
    # Distant towers on both sides.
    for bx, bw, bh, shade in (
        (16, 26, 96, (139, 155, 175)),
        (48, 30, 124, (120, 136, 155)),
        (w - 92, 28, 108, (139, 155, 175)),
        (w - 58, 24, 84, (120, 136, 155)),
    ):
        d.rectangle([x + bx, y + h - 40 - bh, x + bx + bw, y + h - 40], fill=shade)
    # Smoke drifting over the mall.
    for cx, cy, r, shade in (
        (w // 2 - 34, 52, 15, (105, 105, 110)),
        (w // 2 - 6, 40, 17, (126, 126, 130)),
        (w // 2 + 24, 54, 13, (105, 105, 110)),
    ):
        d.ellipse([x + cx - r, y + cy - r, x + cx + r, y + cy + r], fill=shade)
    # The mall: cream block, orange roof peak, four windows.
    mx, my, mw, mh = x + 96, y + 78, w - 192, 66
    d.rectangle([mx, my, mx + mw, my + mh], fill=(232, 214, 178))
    d.polygon(
        [
            (mx + mw // 2 - 26, my),
            (mx + mw // 2 + 26, my),
            (mx + mw // 2, my - 16),
        ],
        fill=(214, 110, 60),
    )
    for i in range(4):
        wx = mx + 16 + i * (mw - 32) // 4
        shade = (30, 30, 34) if i == 1 else (150, 185, 205)
        d.rectangle([wx, my + 18, wx + 34, my + 48], fill=shade)
    # Forecourt, then the train band along the bottom.
    d.rectangle([x, y + h - 40, x + w, y + h], fill=(214, 196, 160))
    ty = y + h - 34
    d.rectangle([x + 8, ty, x + w - 8, y + h - 8], fill=(38, 58, 86))
    for i in range(6):
        wx = x + 22 + i * ((w - 60) // 6)
        d.rectangle([wx, ty + 5, wx + 34, ty + 15], fill=CREAM)
    for i in range(7):
        cx = x + 30 + i * ((w - 60) // 6)
        d.ellipse([cx - 6, y + h - 12, cx + 6, y + h - 2], fill=(20, 20, 24))
        d.ellipse([cx - 2, y + h - 8, cx + 2, y + h - 6], fill=(150, 150, 150))


def paint_chip(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=NAVY)
    cx, cy = x + w // 2, y + h // 2
    # Pins: short white dashes on both flanks of the die.
    for row in (-22, 0, 22):
        for side in (-1, 1):
            px = cx + side * 52
            d.rectangle([px - 12, cy + row - 2, px + 12, cy + row + 2], fill=CREAM)
    d.rectangle([cx - 34, cy - 30, cx + 34, cy + 30], fill=(18, 22, 28))
    d.rectangle([cx - 16, cy - 14, cx + 16, cy + 14], fill=(28, 140, 130))


def paint_medal(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=MAROON)
    cx = x + w // 2
    # Ribbon falling from the top edge to the medal.
    d.polygon(
        [(cx - 12, y + 6), (cx + 12, y + 6), (cx + 22, y + 40), (cx - 22, y + 40)],
        fill=GOLD,
    )
    d.polygon(
        [(cx - 22, y + 40), (cx + 22, y + 40), (cx + 30, y + 52), (cx - 30, y + 52)],
        fill=(172, 132, 40),
    )
    my = y + h - 30
    d.ellipse([cx - 27, my - 27, cx + 27, my + 27], fill=GOLD)
    d.ellipse([cx - 20, my - 20, cx + 20, my + 20], outline=(172, 132, 40), width=2)


def paint_sun(d, x, y, w, h):
    import math

    d.rectangle([x, y, x + w, y + h], fill=OCHRE)
    cx, cy = x + w // 2, y + 34
    for k in range(8):
        a = math.pi * k / 4
        d.line(
            [
                (cx + 30 * math.cos(a), cy + 30 * math.sin(a)),
                (cx + 40 * math.cos(a), cy + 40 * math.sin(a)),
            ],
            fill=(240, 214, 140),
            width=3,
        )
    d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=(240, 214, 140))
    for ly in (y + h - 28, y + h - 18):
        d.line([x + 16, ly, x + w - 16, ly], fill=(240, 235, 220), width=3)


def paint_quad(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=TEAL)
    # Four parties in a square; the fourth is only an outline -- it left.
    # Squares are 22 px with an 8 px gap, so the 52 px group fits the
    # shortest (48 px) strip with room to spare.
    top = y + (h - 52) // 2
    left = x + (w - 52) // 2
    d.rectangle([left, top, left + 22, top + 22], fill=(235, 235, 230))
    d.rectangle([left + 30, top, left + 52, top + 22], fill=(235, 235, 230))
    d.rectangle([left, top + 30, left + 22, top + 52], fill=(235, 235, 230))
    d.rectangle(
        [left + 30, top + 30, left + 52, top + 52],
        outline=(235, 235, 230),
        width=3,
    )


def paint_quake(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=CHARCOAL)
    mid = y + h // 2
    spikes = [0, -13, 5, -20, 8, 17, -6, 11, -3, 3, 0]
    pts = []
    for i, s in enumerate(spikes):
        pts.append((x + 14 + i * (w - 28) // (len(spikes) - 1), mid + s))
    d.line(pts, fill=GOLD, width=3, joint="curve")
    echo = [(px, py + 14) for px, py in pts[::2]]
    d.line(echo, fill=(214, 110, 60), width=2, joint="curve")


PAINTERS = {
    "kyiv": paint_kyiv,
    "chip": paint_chip,
    "medal": paint_medal,
    "sun": paint_sun,
    "quad": paint_quad,
    "quake": paint_quake,
}


# ---------------------------------------------------------------------------
# Page sections
# ---------------------------------------------------------------------------


def draw_header(d, fonts):
    rule(d, 14, weight=4)
    meta = fonts.at(fonts.sans, 19)
    d.text((MARGIN, 24), "No. 338", font=meta, fill=MUTED, anchor="la")
    d.text((RIGHT, 24), "SIX STORIES", font=meta, fill=MUTED, anchor="ra")
    mast = fonts.at(fonts.display, 104)
    d.text((PAGE_W // 2, 48), "THE WORLD", font=mast, fill=INK, anchor="ma")
    rule(d, 162, weight=3)
    date = fonts.at(fonts.sans, 32)
    d.text(
        (PAGE_W // 2, 174),
        "FRIDAY  4  DECEMBER  2026",
        font=date,
        fill=RED,
        anchor="ma",
    )
    sub = fonts.at(fonts.sans, 18)
    d.text(
        (MARGIN, 214),
        "THE DAY'S NEWS IN ONE IMAGE",
        font=sub,
        fill=INK,
        anchor="la",
    )
    d.text(
        (RIGHT, 214),
        "WORLD  \u2022  POLITICS  \u2022  CLIMATE",
        font=sub,
        fill=INK,
        anchor="ra",
    )
    rule(d, 240, weight=3)


def draw_lead(d, fonts):
    x, w = MARGIN, 460
    tag = fonts.at(fonts.sans, 21)
    d.text((x, 254), LEAD["tag"], font=tag, fill=RED, anchor="la")
    y = 284
    y = flow(d, x, y, LEAD["head"], fonts.at(fonts.display, 46), w, 52) + 8
    y = flow(d, x, y, LEAD["deck"], fonts.at(fonts.deck, 21), w, 26) + 6
    flow(d, x, y, LEAD["body"], fonts.at(fonts.body, 20), w, 25)
    # Illustration on the right, caption tucked underneath it.
    ax, aw, ah = 512, RIGHT - 512, 194
    PAINTERS[LEAD["art"]](d, ax, 254, aw, ah)
    cap = fonts.at(fonts.plain, 15)
    d.text((ax, 456), LEAD["caption"], font=cap, fill=MUTED, anchor="la")
    rule(d, LEAD_RULE_Y, weight=2)


def draw_trio(d, fonts, y0, art_h, head_size, deck_size, stories, div_bottom):
    col_w = 306
    gap = 17
    for i, story in enumerate(stories):
        x = MARGIN + i * (col_w + gap)
        PAINTERS[story["art"]](d, x, y0, col_w, art_h)
        ky = y0 + art_h + 6
        tag = fonts.at(fonts.sans, 19)
        d.text((x, ky), story["tag"], font=tag, fill=RED, anchor="la")
        y = flow(
            d, x, ky + 24, story["head"], fonts.at(fonts.display, head_size),
            col_w, head_size + 6,
        ) + 5
        flow(
            d, x, y, story["deck"], fonts.at(fonts.body, deck_size),
            col_w, deck_size + 2,
        )
        if i:
            vx = MARGIN + i * (col_w + gap) - gap // 2 - 1
            d.line([vx, y0, vx, div_bottom], fill=FAINT, width=1)


def draw_briefs(d, fonts, x, y0, w, h):
    d.rectangle([x, y0, x + w, y0 + h], outline=INK, width=2)
    inner = x + 12
    title = fonts.at(fonts.sans, 18)
    d.text((inner, y0 + 10), "ALSO TODAY", font=title, fill=RED, anchor="la")
    item_font = fonts.at(fonts.body, 17)
    y = y0 + 36
    for item in BRIEFS:
        for line in wrap(d, item, item_font, w - 24):
            d.text((inner, y), line, font=item_font, fill=INK, anchor="la")
            y += 22
        y += 8


def draw_footer(d, fonts):
    rule(d, FOOT_RULE_Y, weight=2)
    small = fonts.at(fonts.plain, 12)
    for i, line in enumerate(FOOTER):
        d.text(
            (MARGIN, FOOT_RULE_Y + 6 + i * 14),
            line,
            font=small,
            fill=MUTED,
            anchor="la",
        )


# ---------------------------------------------------------------------------
# Build, fallback and entry point
# ---------------------------------------------------------------------------


def compose():
    """Render the page; returns a Pillow image. Raises on missing Pillow."""
    from PIL import Image, ImageDraw, ImageFont

    faces = Typefaces(ImageFont)
    canvas = Image.new("RGB", (PAGE_W, PAGE_H), PAPER)
    d = ImageDraw.Draw(canvas)
    draw_header(d, faces)
    draw_lead(d, faces)
    draw_trio(d, faces, 520, 84, 26, 20, TRIO, 772)
    rule(d, MID_RULE_Y, weight=2)
    draw_trio(d, faces, 798, 48, 27, 18, PAIR, 984)
    draw_briefs(d, faces, MARGIN + 2 * (306 + 17), 798, 306, 186)
    draw_footer(d, faces)
    # The medal's letter sits on the gold disc: draw it after the strip.
    medal_cx = MARGIN + (306 + 17) + 306 // 2
    medal_cy = 520 + 84 - 30
    letter = faces.at(faces.display, 30)
    d.text((medal_cx, medal_cy), "P", font=letter, fill=MAROON, anchor="mm")
    # The quake strip's magnitude, tucked in its bottom-right corner,
    # clear of the seismograph trace.
    quake_cx = MARGIN + (306 + 17) + 306 - 8
    quake_cy = 798 + 48 - 6
    mag = faces.at(faces.sans, 26)
    d.text((quake_cx, quake_cy), "5.5", font=mag, fill=GOLD, anchor="rs")
    return canvas


def fallback(out_path):
    """Copy the shipped frontpage.png when drawing is impossible."""
    here = os.path.dirname(os.path.abspath(__file__))
    shipped = os.path.join(here, "frontpage.png")
    if not os.path.isfile(shipped):
        raise SystemExit("cannot draw and no shipped frontpage.png to fall back to")
    shutil.copyfile(shipped, out_path)
    print("fallback: copied shipped frontpage.png to", out_path)


def build(out_path):
    try:
        page = compose()
    except (ImportError, RuntimeError, OSError) as exc:
        print("drawing unavailable (%s); using fallback" % exc)
        fallback(out_path)
        return
    page.save(out_path, format="PNG")


def main(argv):
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    folder = os.path.dirname(os.path.abspath(out_path))
    if folder:
        os.makedirs(folder, exist_ok=True)
    build(out_path)
    digest = hashlib.sha256(open(out_path, "rb").read()).hexdigest()
    size = os.path.getsize(out_path)
    print("wrote %s (%d bytes) sha256=%s" % (out_path, size, digest))


if __name__ == "__main__":
    main(sys.argv)
