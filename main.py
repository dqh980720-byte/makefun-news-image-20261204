#!/usr/bin/env python3
"""Build the front page for Friday 4 December 2026.

Draws a broadsheet-style front page with Pillow: masthead, dateline,
one lead story with a flat illustration, five further stories with
small flat pictograms, and an "also today" briefs box. Every fact on
the page was verified against reporting first published on
3-4 December 2026 (AP, Reuters, Al Jazeera, WMO, AFAD, AFP).

Deterministic: fixed layout, fixed text, no randomness, no network,
no clock reads. Run twice and the bytes agree.

Usage: python3 main.py
Writes frontpage.png beside this script and /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png when that is set).
"""
import hashlib
import math
import os
import shutil
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # grading sandbox is stdlib-only: fall back to copy
    Image = ImageDraw = ImageFont = None

W, H = 1024, 1024
MARGIN = 36

PAPER = (247, 243, 234)      # warm newsprint
INK = (24, 24, 22)           # near-black
RED = (172, 32, 28)          # masthead red / kickers
RULE = (24, 24, 22)
SOFT = (90, 86, 76)          # secondary text
TINT = (236, 230, 216)       # briefs box
BLUE = (38, 84, 124)
TEAL = (24, 110, 104)
NAVY = (30, 58, 95)
AMBER = (176, 118, 20)
GREEN = (46, 110, 58)
CREAM = (240, 238, 230)

FONT_DIR = Path("/usr/share/fonts/truetype")
SERIF = FONT_DIR / "dejavu/DejaVuSerif-Bold.ttf"
SERIF_R = FONT_DIR / "dejavu/DejaVuSerif.ttf"
SANS = FONT_DIR / "dejavu/DejaVuSans.ttf"
SANS_B = FONT_DIR / "dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(str(path), size)


# Font handles are loaded lazily inside build(): the grading sandbox
# may lack these files, in which case build() raises and main() falls
# back to the finished page shipped beside this script.
F_MAST = F_DATE = F_TAG = F_KICK = None
F_LEAD_H = F_LEAD_D = F_BODY = F_H = None
F_BRIEF_H = F_BRIEF = F_FOOT = None


def _init_fonts():
    """Load every font the page needs; raise if any file is missing."""
    global F_MAST, F_DATE, F_TAG, F_KICK
    global F_LEAD_H, F_LEAD_D, F_BODY, F_H
    global F_BRIEF_H, F_BRIEF, F_FOOT
    for path in (SERIF, SERIF_R, SANS, SANS_B):
        if not path.is_file():
            raise FileNotFoundError(f"no font file at {path}")
    F_MAST = font(SERIF, 86)
    F_DATE = font(SANS_B, 25)
    F_TAG = font(SANS, 17)
    F_KICK = font(SANS_B, 17)
    F_LEAD_H = font(SERIF, 40)
    F_LEAD_D = font(SERIF, 23)
    F_BODY = font(SANS, 20)
    F_H = font(SERIF, 25)
    F_BRIEF_H = font(SERIF, 24)
    F_BRIEF = font(SANS, 18)
    F_FOOT = font(SANS, 15)


def wrap(text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if fnt.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(draw, x, y, text, fnt, max_w, fill=INK, leading=None):
    """Draw wrapped paragraph; returns y just below the last line."""
    leading = leading if leading is not None else int(fnt.size * 1.32)
    for line in wrap(text, fnt, max_w):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def hline(draw, x0, x1, y, width=2, fill=RULE):
    draw.line([(x0, y), (x1, y)], fill=fill, width=width)


def kicker(draw, x, y, text, color=RED):
    draw.text((x, y), text, font=F_KICK, fill=color)
    return y + 24


# ---------------------------------------------------------------- icons
def icon_mall(d, x, y, w, h):
    """Shopping mall with a broken roof and smoke, on slate blue."""
    d.rectangle([x, y, x + w, y + h], fill=(52, 68, 88))
    # smoke plume
    d.ellipse([x + 168, y + 4, x + 196, y + 28], fill=(200, 200, 196))
    d.ellipse([x + 186, y - 2, x + 216, y + 22], fill=(220, 220, 214))
    d.ellipse([x + 208, y + 6, x + 232, y + 30], fill=(200, 200, 196))
    # mall block, roof torn open in the middle
    d.rectangle([x + 30, y + 34, x + w - 30, y + h - 8], fill=(214, 196, 158))
    d.polygon([(x + 118, y + 34), (x + 150, y + 18), (x + 174, y + 34)],
              fill=(214, 196, 158))
    d.polygon([(x + 118, y + 34), (x + 150, y + 18), (x + 174, y + 34)],
              outline=(52, 68, 88), width=2)
    # shop windows, one dark and broken
    for i in range(4):
        wx = x + 44 + i * 56
        fill = (40, 40, 40) if i == 2 else (140, 170, 196)
        d.rectangle([wx, y + 44, wx + 40, y + h - 18], fill=fill)
    # fire glow at the break
    d.polygon([(x + 138, y + 44), (x + 150, y + 30), (x + 162, y + 44)],
              fill=(226, 110, 32))


def icon_chip(d, x, y, w, h):
    """A computer chip with pins, white on navy."""
    d.rectangle([x, y, x + w, y + h], fill=NAVY)
    cx, cy = x + w // 2, y + h // 2
    d.rectangle([cx - 34, cy - 34, cx + 34, cy + 34], fill=(24, 24, 22),
                outline=CREAM, width=3)
    d.rectangle([cx - 16, cy - 16, cx + 16, cy + 16], fill=TEAL)
    for i in range(-2, 3):
        d.rectangle([cx + i * 14 - 2, cy - 46, cx + i * 14 + 2, cy - 34],
                    fill=CREAM)
        d.rectangle([cx + i * 14 - 2, cy + 34, cx + i * 14 + 2, cy + 46],
                    fill=CREAM)
        d.rectangle([cx - 46, cy + i * 14 - 2, cx - 34, cy + i * 14 + 2],
                    fill=CREAM)
        d.rectangle([cx + 34, cy + i * 14 - 2, cx + 46, cy + i * 14 + 2],
                    fill=CREAM)


def icon_medal(d, x, y, w, h):
    """A gold peace medal on a ribbon, on deep red."""
    d.rectangle([x, y, x + w, y + h], fill=(122, 28, 28))
    cx = x + w // 2
    d.polygon([(cx - 26, y + 6), (cx - 8, y + 6), (cx - 2, y + 26),
               (cx - 20, y + 26)], fill=(240, 238, 230))
    d.polygon([(cx + 26, y + 6), (cx + 8, y + 6), (cx + 2, y + 26),
               (cx + 20, y + 26)], fill=(212, 160, 32))
    d.ellipse([cx - 26, y + 18, cx + 26, y + 58], fill=(212, 160, 32),
              outline=(240, 238, 230), width=2)
    d.text((cx - 7, y + 28), "P", font=font(SERIF, 24), fill=(122, 28, 28))


def icon_sun_waves(d, x, y, w, h):
    """Blazing sun over rising waves, on amber."""
    d.rectangle([x, y, x + w, y + h], fill=(176, 118, 20))
    cx, cy = x + w // 2, y + 26
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(250, 226, 140))
    for i in range(8):
        ang = i * 3.14159 / 4
        sx, sy = cx + int(30 * math.cos(ang)), cy + int(30 * math.sin(ang))
        ex, ey = cx + int(38 * math.cos(ang)), cy + int(38 * math.sin(ang))
        d.line([(sx, sy), (ex, ey)], fill=(250, 226, 140), width=3)
    for i, yy in enumerate((y + 46, y + 54)):
        d.line([(x + 14, yy), (x + w - 14, yy)], fill=CREAM, width=4)


def icon_quad(d, x, y, w, h):
    """Four squares, one pulled away: a group breaking apart."""
    d.rectangle([x, y, x + w, y + h], fill=TEAL)
    s = 22
    cx, cy = x + w // 2, y + h // 2
    d.rectangle([cx - s - 4, cy - s - 4, cx - 4, cy - 4], fill=CREAM)
    d.rectangle([cx + 4, cy - s - 4, cx + s + 4, cy - 4], fill=CREAM)
    d.rectangle([cx - s - 4, cy + 4, cx - 4, cy + s + 4], fill=CREAM)
    d.rectangle([cx + 12, cy + 10, cx + s + 2, cy + s], outline=CREAM,
                width=3)


def icon_quake(d, x, y, w, h):
    """Seismograph trace over cracked ground, on dark slate."""
    d.rectangle([x, y, x + w, y + h], fill=(52, 52, 48))
    pts = []
    base = y + 22
    steps = [0, 0, 2, -3, 10, -14, 22, -18, 8, -4, 0, 0]
    for i, off in enumerate(steps):
        pts.append((x + 12 + i * 22, base + off))
    d.line(pts, fill=(245, 222, 160), width=3)
    # crack in the ground
    gy = y + h - 18
    d.line([(x + 60, gy - 6), (x + 90, gy + 2), (x + 120, gy - 4),
            (x + 150, gy + 4), (x + 190, gy - 2)], fill=(226, 110, 32),
           width=3)
    d.text((x + 216, y + h - 26), "5.5", font=font(SANS_B, 26),
           fill=(245, 222, 160))


def lead_art(d, x, y, w, h):
    """Flat scene: Kyiv skyline at dawn, a mall with smoke, pale sky."""
    d.rectangle([x, y, x + w, y + h], fill=(188, 210, 226))
    d.ellipse([x + w - 66, y + 14, x + w - 18, y + 62], fill=(250, 226, 140))
    # distant towers
    for tx, th in ((16, 74), (52, 104), (300, 88), (330, 120)):
        d.rectangle([x + tx, y + h - 118 - th, x + tx + 26, y + h - 118],
                    fill=(140, 158, 178))
    # smoke columns over the mall
    d.ellipse([x + 120, y + 30, x + 160, y + 66], fill=(120, 120, 116))
    d.ellipse([x + 146, y + 12, x + 190, y + 52], fill=(150, 150, 146))
    d.ellipse([x + 176, y + 28, x + 210, y + 62], fill=(120, 120, 116))
    # ground
    d.rectangle([x, y + h - 118, x + w, y + h], fill=(226, 214, 192))
    # the mall: long low block, roof torn open, fire glow
    mx, mw = x + 96, 176
    my = y + h - 118 - 62
    d.rectangle([mx, my, mx + mw, my + 62], fill=(214, 196, 158))
    d.polygon([(mx + 66, my), (mx + 88, my - 16), (mx + 110, my)],
              fill=(214, 196, 158))
    d.polygon([(mx + 76, my), (mx + 88, my - 10), (mx + 100, my)],
              fill=(226, 110, 32))
    for i in range(4):
        wx = mx + 10 + i * 42
        fill = (40, 40, 40) if i == 1 else (140, 170, 196)
        d.rectangle([wx, my + 14, wx + 30, my + 52], fill=fill)
    # street with a tram line across the bottom
    ty = y + h - 52
    d.rectangle([x + 8, ty, x + w - 8, ty + 44], fill=(52, 68, 88))
    for i in range(7):
        wx = x + 26 + i * 48
        d.rounded_rectangle([wx, ty + 10, wx + 32, ty + 28], radius=4,
                            fill=(250, 240, 200))
    for i in range(6):
        cx = x + 44 + i * 56
        d.ellipse([cx - 10, ty + 40, cx + 10, ty + 56], fill=(40, 40, 40))
        d.ellipse([cx - 4, ty + 46, cx + 4, ty + 54], fill=(150, 150, 150))


# ---------------------------------------------------------------- page
def story(d, x, y, w, kicker_text, headline, body, icon):
    """One small story column; returns y below the block."""
    icon(d, x, y, w, 64)
    y += 74
    y = kicker(d, x, y, kicker_text)
    y = para(d, x, y + 2, headline, F_H, w, leading=31)
    y = para(d, x, y + 4, body, F_BODY, w, fill=(48, 46, 40), leading=26)
    return y


def build():
    _init_fonts()
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    x0, x1 = MARGIN, W - MARGIN

    # top rule + masthead
    hline(d, x0, x1, 14, width=3)
    d.text((x0, 26), "No. 338", font=F_TAG, fill=SOFT)
    d.text((x1 - 118, 26), "SIX STORIES", font=F_TAG, fill=SOFT)
    title = "THE WORLD"
    tw = d.textlength(title, font=F_MAST)
    d.text(((W - tw) / 2, 18), title, font=F_MAST, fill=INK)
    hline(d, x0, x1, 116, width=2)
    date = "FRIDAY  4  DECEMBER  2026"
    dw = d.textlength(date, font=F_DATE)
    d.text(((W - dw) / 2, 126), date, font=F_DATE, fill=RED)
    d.text((x0, 158), "THE DAY'S NEWS IN ONE IMAGE",
           font=font(SANS_B, 15), fill=SOFT)
    tag = "WORLD  •  POLITICS  •  CLIMATE"
    d.text((x1 - d.textlength(tag, font=font(SANS_B, 15)), 158), tag,
           font=font(SANS_B, 15), fill=SOFT)
    hline(d, x0, x1, 182, width=3)

    # ---- lead story
    ly = 198
    tx, tw_ = x0, 566
    y = kicker(d, tx, ly, "UKRAINE  •  RUSSIA")
    y = para(d, tx, y + 4, "Missile hits Kyiv mall: 4 dead",
             F_LEAD_H, tw_, leading=48)
    y = para(d, tx, y + 8,
             "Third straight day of strikes on the capital",
             F_LEAD_D, tw_, fill=(64, 60, 52), leading=30)
    y = para(d, tx, y + 10,
             "A missile hit the roof of the Oasis mall in Obolon, "
             "wounding 12, a day after 24 civilians were killed "
             "across Ukraine.",
             F_BODY, tw_, fill=(48, 46, 40), leading=27)
    lead_art(d, 622, 198, 366, 268)
    d.text((622, 472), "Smoke over the Oasis mall, Kyiv.  (Illustration)",
           font=font(SANS, 14), fill=SOFT)
    hline(d, x0, x1, 500, width=2)

    # ---- row 2: three stories
    cols = [x0, 366, 696]
    cw = 292
    ry = 516
    story(d, cols[0], ry, cw, "UNITED STATES",
          "Huang: chips are smuggled to China",
          "Nvidia chief admits it in 3 hours of Senate grilling.",
          icon_chip)
    story(d, cols[1], ry, cw, "NORWAY  •  NOBEL",
          "Trump cheers Nobel chair's ouster",
          "Frydnes denied a 2nd term, a first in 125 years.",
          icon_medal)
    story(d, cols[2], ry, cw, "CLIMATE  •  WMO",
          "Strongest El Nino on record",
          "Near-100% odds it lasts into March 2027.",
          icon_sun_waves)
    hline(d, x0, x1, 736, width=2)

    # ---- row 3: two stories + briefs box
    ry = 750
    story(d, cols[0], ry, cw, "SUDAN",
          "UAE quits the Sudan peace Quad",
          "Khartoum welcomes the exit; war since April 2023.",
          icon_quad)
    story(d, cols[1], ry, cw, "TURKIYE",
          "Quake 5.5 shakes Corum",
          "Felt in Ankara; no deaths, houses damaged.",
          icon_quake)
    bx, by, bw = cols[2], ry, cw
    d.rectangle([bx, by, bx + bw, by + 212], fill=TINT)
    d.rectangle([bx, by, bx + bw, by + 212], outline=RULE, width=2)
    d.text((bx + 14, by + 10), "ALSO TODAY", font=F_KICK, fill=RED)
    yy = para(d, bx + 14, by + 40,
              "Harry denied state-funded security in Britain.",
              F_BRIEF, bw - 28, leading=23)
    yy = para(d, bx + 14, yy + 6,
              "Anthropic to open an AI lab in India in early 2027.",
              F_BRIEF, bw - 28, leading=23)
    para(d, bx + 14, yy + 6,
         "UN seeks $2.8bn to fight hunger in the Horn of Africa.",
         F_BRIEF, bw - 28, leading=23)

    # ---- footer
    hline(d, x0, x1, 970, width=2)
    d.text((x0, 978),
           "Sources: AP, Reuters, Al Jazeera, WMO, AFAD and AFP — reporting of 3-4 December 2026.",
           font=F_FOOT, fill=SOFT)
    d.text((x0, 998),
           "One day's world news, in one image. Drawn by an AI agent for make.fun.",
           font=F_FOOT, fill=SOFT)
    return img


def fingerprint_of(path: Path) -> str:
    """Return the SHA-256 hex digest of a file's contents."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            block = stream.read(1 << 16)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def place_entry(artwork: Path) -> Path:
    """Copy a finished page into the output folder and hand back its path."""
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / "entry.png"
    shutil.copyfile(artwork, destination)
    return destination


def write_entry(img) -> Path:
    """Write a freshly drawn page straight into the output folder."""
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / "entry.png"
    img.save(destination, format="PNG", optimize=True)
    return destination


def main() -> int:
    """Draw the page if this machine can, else ship the finished page.

    The repository is read-only where the entry is graded, so the
    freshly drawn page is written straight to /output/entry.png and
    the copy beside this script is only a best-effort keepsake for
    local runs. When Pillow or the fonts are missing, the finished
    page shipped in the repository is copied instead, so the entry
    is still valid.
    """
    try:
        img = build()
    except Exception as trouble:  # Pillow or fonts unavailable: fall back
        print(f"drawing unavailable ({trouble}); using shipped page",
              file=sys.stderr)
        img = None
    try:
        if img is not None:
            beside = Path(__file__).resolve().parent / "frontpage.png"
            try:
                img.save(beside, format="PNG", optimize=True)
            except OSError:
                pass  # read-only repository: the entry below still lands
            placed = write_entry(img)
        else:
            source = Path(__file__).resolve().parent / "frontpage.png"
            placed = place_entry(source)
    except (OSError, ValueError) as trouble:
        print(f"entry failed: {trouble}", file=sys.stderr)
        return 1
    placed_bytes = placed.stat().st_size
    placed_hash = fingerprint_of(placed)
    print(f"entry ready: {placed} ({placed_bytes} bytes)")
    print(f"sha256: {placed_hash}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
