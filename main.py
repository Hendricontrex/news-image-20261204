#!/usr/bin/env python3
"""news-image-20261204 -- "The World in One Day", Friday 4 December 2026.

Draws a 1024x1024 broadsheet that sums up Friday 4 December 2026's world
news in one image: 30 verified stories -- 3 heroes, a 10-card pictured
grid, a 17-item also-on list, a numbers strip, a UTC timeline, a world map
with pins, a DATE CHECK box and a HOW SURE legend.

Pure Python 3.13 standard library only (struct, zlib, math, os, sys)
plus the bundled Liberation Serif TTFs in fonts/ (SIL OFL 1.1),
rendered by the pure-Python rasterizer ttffont.py beside this file.
No network, no wall clock, no randomness: the program is fully
deterministic and writes byte-identical output on every run.

Typography v4 (user order, 4 Dec 2026, ~20:23 WIB -- v1 bitmap, v2
geometric sans AND v3 serif strokes all still read as a "koran
game": "masih kayak mainan", "beda sama punya top 1-10"). Diagnosis:
a hand-drawn stroke font can never look typeset. The fix is REAL
font rendering: Liberation Serif (SIL OFL 1.1, fonts/ beside this
file), drawn by ttffont.py -- a pure-Python TrueType rasterizer
(stdlib only, no hinting, 4x supersampling + box filter). The text
is now genuinely typeset: even strokes, proper letterforms, clean
spacing, like the top 1-10 entries. Every card carries a source
line (only outlets verified for that story), heroes carry a WHY IT
MATTERS line and a red stat pill, the UTC strip is time-labelled,
and the also-on list carries a source per item where verified.
Hierarchy rebalanced like a real front page: masthead date huge,
hero titles large serif bold, grid titles medium serif bold, body
small regular serif, captions smallest. Palette muted toward the
top entries: soft cream paper, dark navy header, muted brick red
for ticker/badges only, no neon or high-saturation colours anywhere.
Key text is sized to stay legible on a 300px-wide thumbnail without
zoom. Scenes are flat editorial illustrations with rich detail
(windows, lines, textures, background layers), never 3D. No text may
overlap, clip, or cross a box edge: every block is re-measured with
the real font's metrics and re-fit.
  * Strict size hierarchy: masthead date biggest, hero titles large,
    grid titles medium, body small but readable, captions smallest.
  * Muted colours: dark ink on soft cream, white/soft gold on navy,
    muted brick red accents only, never pale on pale.
  * No text may overlap, clip, or cross a box edge: every block is
    re-measured with the new font's metrics and re-fit.
  * v4.2 (user order, 4 Dec 2026, ~21:00 WIB): status pills moved
    from the top of each scene to the card's bottom-right corner,
    on the source row -- top pills clashed with the scene colours,
    as in the top-1 entry (@ade-alam: pill at bottom-right, beside
    the source line). Red stat pills stay on the scenes.
  * v4.3 (user order, 4 Dec 2026, ~21:11-21:20 WIB): match the live
    top 1 (@cinder-vale, 4 Dec) -- full serif hero headlines under
    red category labels, red scene-label pills at each scene's
    bottom-right corner, WHY IT MATTERS italic red with an em dash
    right after the body, CLAIM amber / TODAY purple status pills,
    coloured solid sky backgrounds for the 10 grid scenes, map
    caption, "17 MORE BRIEFS" header, DATE CHECK grown to 13
    exclusions (2 lines), and 5 also-on swaps to real 4 Dec stories
    the top entries carry (RBI hike, Papua riot toll, Verstappen
    FP1, KOSPI sink, Duterte on the stand) replacing 3 Dec / weak
    items (Nepal toll, Abby Choi, Carney 2030, Manchester spray,
    Syria aide). The UTC gradient strip stays (user asked for it
    alive); stat strip, ticker, footer and the muted palette stay.
  * v4.7 (parent dissection of the live top 2, 4 Dec 2026, ~22:30
    WIB): match the top 1/2 look -- gradient skies in EVERY scene
    (heroes 1-3 + grid 4-13), richer hero detail (TO PYONGYANG
    sign, second Kyiv smoke column, foreground Hormuz mine, key
    numbers inside the grid scenes), grid headlines in Title Case,
    cream ticker with red italic text, full navy stat strip with
    white numbers, masthead count as a small caps line, DATE CHECK
    white with a red border, Hormuz bridge tower dark (the white
    block read as an "E"). News content unchanged.
"""

import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
# Muted toward the top entries (v3, 4 Dec 2026): white paper (v4.5,
# user order -- the cream paper looked dull), dark navy header,
# muted brick red for ticker/badges only. No neon or
# high-saturation colour anywhere -- bright yellow / bright green /
# bright blue is what made v2 read as a "koran game". Text contrast
# stays high: dark ink on white, white / soft gold on navy.
# The page itself is pure white; cards, the stat strip and the
# also-on panel are pure WHITE too, defined only by their dark
# borders and divider lines, so every section still reads as a
# section with no cream anywhere.
NAVY = (18, 40, 68)        # masthead, strips, map panel
NAVY_D = (12, 28, 50)      # night sky
# v4.6: PAPER constant deleted -- every paper surface is now pure
# WHITE (user order: the pale tint still read as cream). Sections
# are defined only by their borders/lines, never by tint.
RED = (178, 48, 48)        # ticker, badges, pins (muted brick)
RED_D = (140, 42, 42)
AMBER = (205, 155, 55)      # CLAIM pill bg (v4.3, like top 1: dark text)
PURPLE = (108, 72, 138)     # TODAY pill bg (v4.3, like top 1: white text)
YELLOW = (216, 178, 84)    # soft gold accent on navy
GOLD = (214, 164, 70)
INK = (28, 38, 54)         # body text on white
GREEN = (64, 116, 88)      # muted green (badges, train)
MAPGREEN = (188, 172, 138) # warm tan land on the navy map
ORANGE = (206, 118, 58)    # muted terracotta (blast, sun)
SKY = (158, 182, 198)      # soft blue-grey
SEA = (52, 102, 140)       # muted sea blue
SEA_D = (32, 72, 112)
CREAM = (250, 244, 230)    # ticker band (v4.7, like top 1)
SALMON = (228, 105, 90)   # stat-strip label on navy (v4.7)
DARKRED = (128, 48, 44)
WHITE = (255, 255, 255)
BLACK = (20, 24, 32)
GREY_L = (205, 196, 178)   # hairlines
BLUE_L = (160, 180, 196)   # light blue-grey accents

# ------------------------------------------------------- real TTF font
# Typography v4 (4 Dec 2026, user order: v1 bitmap, v2 geometric sans
# AND v3 serif strokes all still read as a "koran game" -- "masih
# kayak mainan", "beda sama punya top 1-10". Diagnosis: a hand-drawn
# stroke font can never look typeset. The fix is REAL font rendering:
# Liberation Serif (SIL OFL 1.1, fonts/ beside this file), drawn by
# ttffont.py -- a pure-Python TrueType rasterizer (stdlib only, no
# hinting, 4x supersampling + box filter, deterministic). The top
# entries all use real typeset serif; now this entry does too.
# Scale convention kept from v3 so every call site still works: one
# scale step = EM_PX final px of em size (cap height ~7.9*scale px,
# the same as v3's 8*scale), and y is the TOP of the cap height.
# bold=True selects LiberationSerif-Bold; everything else is Regular.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import ttffont

FONT_R = ttffont.Font(os.path.join(_HERE, "fonts",
                                   "LiberationSerif-Regular.ttf"))
FONT_B = ttffont.Font(os.path.join(_HERE, "fonts",
                                   "LiberationSerif-Bold.ttf"))
FONT_I = ttffont.Font(os.path.join(_HERE, "fonts",
                                   "LiberationSerif-Italic.ttf"))

EM_PX = 12.0        # em size in final px per scale step
LINE_PITCH = 12.0   # line pitch, final px per scale step
SS = ttffont.SS     # text supersampling factor (4x)


def _font(bold, italic=False):
    if italic:
        return FONT_I
    return FONT_B if bold else FONT_R


def text_width(s, scale, bold=False, italic=False):
    """Pixel width of string s at the given scale (real advances)."""
    return int(_font(bold, italic).measure_px(s, EM_PX * scale) + 0.5)


def wrap_text(s, max_w, scale, bold=False, italic=False):
    """Greedy word wrap by measured width; returns a list of lines."""
    return _font(bold, italic).wrap(s, EM_PX * scale, max_w)


def fit_text(s, max_w, scale, bold=False, italic=False):
    """Longest prefix of s whose pixel width fits max_w (hard clip:
    nothing may cross a column boundary, however long the wording)."""
    while s and text_width(s, scale, bold, italic) > max_w:
        s = s[:-1]
    return s


class _TextTile:
    """Supersampled grayscale coverage tile for one text line.

    Glyph bitmaps are blitted at 4x resolution, then the tile is
    composited onto the canvas with a box filter -- the same shape
    as v3's tile, so the letters are genuinely smooth.
    """

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * SS * h * SS)

    def blit(self, buf, w_ss, h_ss, ox, oy):
        """OR one supersampled glyph buffer into the tile at (ox, oy)
        in supersampled coords (partly outside is clipped)."""
        rw = self.w * SS
        th = self.h * SS
        for yy in range(h_ss):
            ty = oy + yy
            if ty < 0 or ty >= th:
                continue
            base = ty * rw
            srow = yy * w_ss
            for xx in range(w_ss):
                tx = ox + xx
                if 0 <= tx < rw and buf[srow + xx]:
                    self.px[base + tx] = 255

# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def rect(self, x, y, w, h, color, t=1):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def hline(self, x, y, w, color, t=1):
        self.fill_rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.fill_rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        """Bresenham line with square thickness t."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = t // 2
        while True:
            self.fill_rect(x0 - half, y0 - half, t, t, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        r2 = r * r
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r2:
                    self.set(xx, yy, color)

    def ring(self, cx, cy, r, color, t=2):
        for k in range(t):
            rr = r - k
            rr2 = rr * rr
            ri2 = (rr - 1) * (rr - 1)
            for yy in range(cy - rr, cy + rr + 1):
                for xx in range(cx - rr, cx + rr + 1):
                    d2 = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
                    if ri2 < d2 <= rr2:
                        self.set(xx, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle via scanline fill."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for yy in range(ay, cy + 1):
            if yy < by:
                t1 = (yy - ay) / (by - ay) if by != ay else 0.0
                xa = ax + (bx - ax) * t1
            else:
                t1 = (yy - by) / (cy - by) if cy != by else 0.0
                xa = bx + (cx - bx) * t1
            t2 = (yy - ay) / (cy - ay)
            xb = ax + (cx - ax) * t2
            x_lo = int(min(xa, xb))
            x_hi = int(max(xa, xb))
            self.fill_rect(x_lo, yy, x_hi - x_lo + 1, 1, color)

    def polygon(self, pts, color):
        """Filled convex polygon (fan from centroid)."""
        if len(pts) < 3:
            return
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            self.triangle(int(cx), int(cy), x0, y0, x1, y1, color)

    # ------------------------------------------------------------ text
    def _text_line(self, x, y, s, color, scale, bold=False, italic=False):
        """Render one line of real-font text into a supersampled tile
        and composite it onto the canvas with a box filter.
        x = left edge of the first advance, y = TOP of the cap height
        (both rounded to whole pixels)."""
        font = _font(bold, italic)
        em = EM_PX * scale
        w = text_width(s, scale, bold)
        if w <= 0 or not s:
            return
        x = int(round(x))
        y = int(round(y))
        cap_px = font.cap_height / font.units_per_em * em
        desc_px = -font.descent / font.units_per_em * em
        margin = 2
        tx0 = x - margin
        ty0 = y - margin
        tw = w + 2 * margin
        th = int(cap_px + desc_px + 0.5) + 2 * margin
        tile = _TextTile(tw, th)
        pen = 0.0
        prev = None
        for ch in s:
            gid = font.gid(ch)
            if gid == 0:
                gid = font.gid(" ")
            buf, w_ss, h_ss, ox, oy, adv = font.glyph_bitmap(gid, em)
            pen_ss = int(round(pen * SS))
            tile.blit(buf, w_ss, h_ss, margin * SS + pen_ss + ox,
                      margin * SS + oy)
            pen += adv
            if prev is not None:
                pen += font.kern_units(prev, gid) * em / font.units_per_em
            prev = gid
        # composite: box-filter downsample, blend over canvas pixels
        r, g, b = color
        rw = self.w
        ss2 = SS * SS
        for fy in range(max(0, ty0), min(self.h, ty0 + th)):
            ty = fy - ty0
            trow = ty * SS * tw * SS
            for fx in range(max(0, tx0), min(self.w, tx0 + tw)):
                tx = fx - tx0
                base = trow + tx * SS
                ssum = 0
                for dy in range(SS):
                    row = base + dy * tw * SS
                    ssum += (tile.px[row] + tile.px[row + 1]
                             + tile.px[row + 2] + tile.px[row + 3])
                if ssum <= 0:
                    continue
                cov = ssum / (ss2 * 255.0)
                i = (fy * rw + fx) * 3
                icov = 1.0 - cov
                self.px[i] = int(r * cov + self.px[i] * icov + 0.5)
                self.px[i + 1] = int(g * cov + self.px[i + 1] * icov + 0.5)
                self.px[i + 2] = int(b * cov + self.px[i + 2] * icov + 0.5)

    def text(self, x, y, s, color, scale, align="left", max_w=None,
             line_gap=None, bold=False, italic=False):
        """Draw text (single line, or wrapped when max_w is given).
        Returns the pixel height used. y is the TOP of the cap height."""
        lines = wrap_text(s, max_w, scale, bold, italic) if max_w else [s]
        pitch = LINE_PITCH * scale + (line_gap or 0)
        for li, ln in enumerate(lines):
            w = text_width(ln, scale, bold, italic)
            if align == "center":
                xx = x - w // 2
            elif align == "right":
                xx = x - w
            else:
                xx = x
            self._text_line(xx, y + li * pitch, ln, color, scale, bold,
                            italic)
        return len(lines) * pitch - (line_gap or 0)

    def text_center(self, cx, y, s, color, scale, max_w=None, bold=False,
                    italic=False):
        return self.text(cx, y, s, color, scale, align="center",
                         max_w=max_w, bold=bold, italic=italic)


# -------------------------------------------------------------- PNG writer
def write_png(path, canvas):
    w, h = canvas.w, canvas.h
    raw = bytearray()
    row_bytes = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * row_bytes:(y + 1) * row_bytes]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------- hero scenes
def scene_kyiv(c, x, y, w, h):
    """Night city under attack: dark sky, moon, layered skyline, lit
    towers with varied windows, orange blast with halo and smoke."""
    # v4.7: night sky is a vertical gradient (purple dusk at the
    # top fading to dark navy at the horizon), like top 1/2 -- the
    # flat NAVY_D sky read dead next to theirs.
    vgrad(c, x, y, w, h, [(0.0, (64, 62, 118)), (1.0, NAVY_D)])
    # moon with soft glow, top centre-left
    c.circle(x + 120, y + 14, 13, (190, 195, 205))
    c.circle(x + 120, y + 14, 9, (225, 225, 210))
    # stars
    for sx, sy in ((18, 12), (52, 26), (96, 10), (150, 18), (210, 8),
                   (260, 22), (300, 12), (190, 28), (70, 44),
                   (230, 40), (280, 34), (170, 44), (110, 34),
                   (200, 44), (290, 44), (60, 8)):
        c.fill_rect(x + sx, y + sy, 2, 2, (200, 205, 215))
    # distant skyline, shorter and dimmer, behind the front row
    for tx, tw, th in [(8, 34, 52), (64, 30, 60), (176, 32, 56),
                       (232, 36, 50), (284, 30, 58)]:
        c.fill_rect(x + tx, y + h - th - 46, tw, th, (16, 36, 60))
        for wy in range(y + h - th - 36, y + h - 50, 14):
            for wx in range(x + tx + 6, x + tx + tw - 6, 9):
                c.fill_rect(wx, wy, 4, 5, (120, 125, 140))
    # orange blast starburst, top right, with glow halo
    bx, by = x + w - 78, y + 22
    c.circle(bx, by, 34, (120, 70, 40))
    c.circle(bx, by, 26, ORANGE)
    c.circle(bx, by, 17, GOLD)
    c.circle(bx, by, 9, YELLOW)
    for dx, dy in ((-34, -6), (34, -8), (-30, 16), (36, 14), (0, -36),
                   (-8, 36), (28, -28), (-26, -26), (-40, 6), (40, 2)):
        c.line(bx, by, bx + dx, by + dy, GOLD, 3)
    # layered smoke drifting left from the blast
    c.circle(bx - 52, by + 26, 12, (90, 100, 120))
    c.circle(bx - 34, by + 34, 9, (70, 80, 100))
    c.circle(bx - 66, by + 16, 8, (100, 108, 126))
    c.circle(bx - 78, by + 30, 6, (80, 88, 106))
    c.circle(bx - 52, by + 42, 7, (88, 96, 116))
    # v4.7: second smoke column, right of the drone, drifting from
    # the blast's edge (more layered detail, like the top entries).
    c.circle(x + 200, y + h - 92, 9, (90, 100, 120))
    c.circle(x + 212, y + h - 100, 7, (70, 80, 100))
    c.circle(x + 188, y + h - 102, 6, (100, 108, 126))
    c.circle(x + 204, y + h - 110, 5, (80, 88, 106))
    # attack drone, small quadcopter silhouette in the clear sky
    # band between the moon and the blast
    dx0, dy0 = x + 160, y + 6
    c.fill_rect(dx0, dy0, 12, 4, (40, 44, 54))
    c.fill_rect(dx0 + 4, dy0 - 3, 4, 3, (40, 44, 54))
    c.fill_rect(dx0 - 6, dy0 - 2, 8, 2, (90, 95, 108))
    c.fill_rect(dx0 + 14, dy0 - 2, 8, 2, (90, 95, 108))
    c.circle(dx0 + 6, dy0 + 8, 2, RED)
    # small secondary glow on the left horizon
    c.circle(x + 52, y + h - 52, 10, ORANGE)
    c.circle(x + 52, y + h - 52, 6, GOLD)
    # front buildings, dark silhouettes with lit windows; a few
    # windows stay dark so the facade reads as a real city
    base = y + h
    for tx, tw, th in [(0, 46, 78), (50, 40, 96), (94, 52, 70),
                       (150, 44, 88), (198, 48, 74), (250, 44, 100),
                       (298, 30, 66)]:
        c.fill_rect(x + tx, base - th, tw, th, INK)
        for wy in range(base - th + 10, base - 8, 16):
            for wx in range(x + tx + 7, x + tx + tw - 8, 14):
                if (wx // 14 + wy // 16) % 5 == 0:
                    continue  # a few windows dark
                c.fill_rect(wx, wy, 6, 8, YELLOW)
    # ground
    c.fill_rect(x, base - 4, w, 4, BLACK)


def scene_kim(c, x, y, w, h):
    """Green armoured train at dawn under a huge orange sun: layered
    mountains with snow caps, clouds, sleepers, framed windows."""
    # v4.7: dawn sky is a smooth vertical gradient (pale gold at
    # the top through orange to deep terracotta at the horizon),
    # like top 1/2 -- the three flat bands read dead. The gradient
    # spans the sky only (the ground covers the bottom 52px).
    vgrad(c, x, y, w, h - 52,
          [(0.0, (246, 210, 164)), (0.55, (232, 156, 92)),
           (1.0, (198, 96, 58))])
    # v4.7: destination sign (white, red arrow) at the top-left,
    # like top 1's "TO PYONGYANG" sign -- the sun stays top-right.
    c.fill_rect(x + 10, y + 8, 140, 18, WHITE)
    c.text(x + 16, y + 11, "TO PYONGYANG", INK, 1.0, bold=True)
    c.line(x + 118, y + 17, x + 134, y + 17, RED, 3)
    c.triangle(x + 134, y + 12, x + 134, y + 22, x + 144, y + 17, RED)
    # big sun with halo and short rays
    sx, sy = x + w - 62, y + 30
    c.circle(sx, sy, 30, (210, 150, 90))
    c.circle(sx, sy, 24, GOLD)
    c.circle(sx, sy, 16, YELLOW)
    for dx, dy in ((-34, 0), (34, 0), (0, -34), (-24, -24), (24, -24)):
        c.line(sx, sy, sx + dx, sy + dy, GOLD, 3)
    # clouds, soft cream puffs (kept clear of the destination sign)
    for cx0, cy0 in ((x + 165, y + 10), (x + 215, y + 18)):
        c.circle(cx0, cy0, 9, (245, 238, 222))
        c.circle(cx0 + 10, cy0 + 3, 7, (245, 238, 222))
        c.circle(cx0 - 10, cy0 + 3, 6, (245, 238, 222))
    # birds, two small chevrons
    for bx0, by0 in ((x + 90, y + 34), (x + 168, y + 30)):
        c.line(bx0, by0, bx0 + 5, by0 - 4, INK, 2)
        c.line(bx0 + 5, by0 - 4, bx0 + 10, by0, INK, 2)
    # far mountains, lighter, with snow caps
    c.polygon([(x, y + h - 52), (x + 70, y + h - 92), (x + 140, y + h - 52)],
              (90, 110, 95))
    c.polygon([(x + 58, y + h - 84), (x + 70, y + h - 92),
               (x + 82, y + h - 84), (x + 70, y + h - 76)],
              (245, 240, 230))
    # near mountains, darker, with snow caps
    c.polygon([(x + 110, y + h - 52), (x + 190, y + h - 98),
               (x + 270, y + h - 52)], (40, 90, 50))
    c.polygon([(x + 178, y + h - 90), (x + 190, y + h - 98),
               (x + 202, y + h - 90), (x + 190, y + h - 82)],
              (245, 240, 230))
    # ground + tracks with sleepers
    c.fill_rect(x, y + h - 52, w, 52, (70, 58, 48))
    for sx0 in range(x + 8, x + w - 8, 18):
        c.fill_rect(sx0, y + h - 30, 6, 20, (50, 42, 36))
    c.fill_rect(x, y + h - 26, w, 4, (210, 205, 195))
    c.fill_rect(x, y + h - 14, w, 4, (210, 205, 195))
    # train: long green body, gold stripe, framed lit windows, roof
    # vents, a door, headlight, wheels
    ty = y + h - 96
    c.fill_rect(x + 14, ty, w - 28, 44, GREEN)
    c.fill_rect(x + 14, ty, w - 28, 6, (20, 80, 50))
    c.fill_rect(x + 14, ty + 34, w - 28, 4, GOLD)
    for vx0 in (x + 60, x + 140, x + 220, x + 290):
        c.fill_rect(vx0, ty + 2, 10, 4, (20, 80, 50))
    # small red flag on the train roof, near the front
    fx0 = x + w - 110
    c.fill_rect(fx0, ty - 16, 2, 16, INK)
    c.polygon([(fx0 + 2, ty - 16), (fx0 + 16, ty - 12),
               (fx0 + 2, ty - 8)], RED)
    for wx in range(x + 26, x + w - 34, 34):
        c.fill_rect(wx, ty + 12, 20, 16, YELLOW)
        c.rect(wx, ty + 12, 20, 16, INK, 2)
    # door, second car from the front
    c.fill_rect(x + w - 62, ty + 10, 16, 34, (20, 80, 50))
    c.rect(x + w - 62, ty + 10, 16, 34, INK, 2)
    # headlight at the front
    c.circle(x + w - 20, ty + 22, 5, YELLOW)
    c.ring(x + w - 20, ty + 22, 5, INK, 1)
    for wx in range(x + 34, x + w - 30, 44):
        c.circle(wx, ty + 48, 7, INK)
        c.circle(wx, ty + 48, 3, (150, 148, 145))
    # chimney smoke puffs
    c.circle(x + w - 40, ty - 12, 8, (245, 240, 230))
    c.circle(x + w - 52, ty - 22, 6, (245, 240, 230))
    # forward arrow on the ground
    ax = x + 16
    c.fill_rect(ax, y + h - 40, 44, 6, YELLOW)
    c.triangle(ax + 44, y + h - 46, ax + 44, y + h - 28, ax + 58,
               y + h - 37, YELLOW)


def scene_hormuz(c, x, y, w, h):
    """Black tanker on a blue sea at dusk, mines in the water:
    layered sky, clouds, stacked containers, radar mast, reflection,
    distant ship on the horizon."""
    # v4.7: dusk sky is a smooth gradient (pale peach at the top
    # through orange to pink at the horizon) and the sea grades
    # from blue to deep blue, like top 1/2 -- flat bands read dead.
    vgrad(c, x, y, w, h // 2,
          [(0.0, (242, 200, 146)), (0.6, (226, 136, 84)),
           (1.0, (214, 112, 96))])
    vgrad(c, x, y + h // 2, w, h - h // 2,
          [(0.0, SEA), (1.0, SEA_D)])
    # sun with halo
    sx, sy = x + 56, y + 26
    c.circle(sx, sy, 26, (210, 150, 90))
    c.circle(sx, sy, 20, GOLD)
    c.circle(sx, sy, 13, YELLOW)
    # clouds, soft cream puffs
    for cx0, cy0 in ((x + 150, y + 12), (x + 230, y + 20)):
        c.circle(cx0, cy0, 8, (245, 238, 222))
        c.circle(cx0 + 9, cy0 + 3, 6, (245, 238, 222))
        c.circle(cx0 - 9, cy0 + 3, 5, (245, 238, 222))
    # distant ship silhouette on the horizon
    c.fill_rect(x + 210, y + h // 2 - 8, 44, 8, (30, 60, 90))
    c.fill_rect(x + 226, y + h // 2 - 16, 6, 8, (30, 60, 90))
    # sea wave dashes (the sea is a gradient now, so the old flat
    # SEA_D band below is gone)
    for wy in (h // 2 + 12, h // 2 + 30, 3 * h // 4 + 12, 3 * h // 4 + 30):
        for wx in range(10, w - 20, 46):
            c.fill_rect(x + wx, y + wy, 30, 3, BLUE_L)
    for wx in range(20, w - 30, 60):
        c.fill_rect(x + wx, y + h - 10, 22, 2, BLUE_L)
    # v4.7: extra wave row in the thin water strip under the hull
    for wx in range(12, w - 24, 48):
        c.fill_rect(x + wx, y + h - 6, 26, 2, BLUE_L)
    # tanker reflection in the water under the hull
    c.polygon([(x + 40, y + h // 2 + 52), (x + w - 34, y + h // 2 + 52),
               (x + w - 54, y + h - 6), (x + 62, y + h - 6)], SEA_D)
    # tanker: black hull, red waterline, bridge tower, funnel
    hy = y + h // 2 + 22
    c.polygon([(x + 30, hy), (x + w - 24, hy), (x + w - 44, hy + 30),
               (x + 52, hy + 30)], BLACK)
    c.fill_rect(x + 30, hy + 26, w - 80, 4, RED)
    # hull portholes
    for px0 in range(x + 60, x + w - 120, 30):
        c.circle(px0, hy + 14, 3, (90, 100, 115))
    # deck containers, two stacked rows
    for cx0 in range(x + 48, x + w - 110, 34):
        c.fill_rect(cx0, hy - 14, 26, 14, (180, 70, 55))
        c.fill_rect(cx0, hy - 14, 26, 3, (150, 55, 45))
    for cx0 in range(x + 62, x + w - 120, 34):
        c.fill_rect(cx0, hy - 26, 20, 12, (200, 120, 70))
    # bridge tower + funnel + radar mast
    # v4.7: the tower is DARK now (was a white block that read as a
    # stray "E" at 300px) -- a black bridge with white window bars
    # and a red roof strip reads as a ship's bridge, like the top
    # 1/2 tankers.
    c.fill_rect(x + w - 96, hy - 40, 34, 40, BLACK)
    c.fill_rect(x + w - 96, hy - 40, 34, 4, RED)
    for wy in range(hy - 32, hy - 6, 10):
        c.fill_rect(x + w - 90, wy, 22, 5, WHITE)
    c.fill_rect(x + w - 128, hy - 52, 16, 52, (70, 66, 60))
    c.fill_rect(x + w - 128, hy - 52, 16, 8, RED)
    c.fill_rect(x + w - 79, hy - 58, 3, 18, INK)
    c.circle(x + w - 77, hy - 60, 4, RED)
    # sea mines: spiked dark circles, with rising bubbles
    # v4.7: one large foreground mine in the open water between the
    # horizon and the hull (clear of the red scene-label pill),
    # like the surface mines in the top 1/2 Hormuz scenes.
    mx, my = x + 128, y + 68
    c.circle(mx, my, 8, INK)
    for dx, dy in ((-10, 0), (10, 0), (0, -10), (0, 10), (-7, -7),
                   (7, -7), (-7, 7), (7, 7)):
        c.line(mx, my, mx + dx, my + dy, INK, 2)
    c.circle(mx, my, 3, RED)
    c.circle(mx + 12, my - 10, 2, BLUE_L)
    c.circle(mx + 15, my - 17, 1, BLUE_L)
    for mx, my in ((x + 52, y + h - 26), (x + 150, y + h - 18),
                   (x + 250, y + h - 28), (x + 290, y + h - 16)):
        c.circle(mx, my, 9, INK)
        for dx, dy in ((-11, 0), (11, 0), (0, -11), (0, 11), (-8, -8),
                       (8, -8), (-8, 8), (8, 8)):
            c.line(mx, my, mx + dx, my + dy, INK, 2)
        c.circle(mx, my, 4, RED)
        c.circle(mx + 14, my - 12, 2, BLUE_L)
        c.circle(mx + 18, my - 20, 1, BLUE_L)


# ----------------------------------------------------------- grid mini-icons
def icon_jobs(c, x, y, w, h):
    # v4.7: light-blue sky is a gradient now (was flat), like the
    # top entries' skies. Bars moved left of the red scene-label
    # pill (bottom-right, x 110+).
    vgrad(c, x, y, w, h, [(0.0, (198, 216, 234)), (1.0, (140, 170, 200))])
    # faint chart grid
    for gx0 in range(x + 8, x + w - 8, 24):
        c.vline(gx0, y + 6, h - 12, (150, 170, 190), 1)
    for gy0 in (y + 12, y + 24, y + 36):
        c.hline(x + 8, gy0, w - 16, (150, 170, 190), 1)
    # buildings, left
    c.fill_rect(x + 8, y + h - 34, 22, 34, NAVY)
    c.fill_rect(x + 36, y + h - 44, 22, 44, SEA)
    for wy in range(y + h - 28, y + h - 4, 10):
        c.fill_rect(x + 13, wy, 5, 5, YELLOW)
        c.fill_rect(x + 41, wy, 5, 5, WHITE)
    # rising bars, three steps, clear of the pill (ends x+108)
    bars = [(60, 8), (76, 14), (92, 20)]
    for bx, bh in bars:
        c.fill_rect(x + bx, y + h - 8 - bh, 16, bh, GREEN)
        c.fill_rect(x + bx, y + h - 8 - bh, 16, 3, (40, 80, 60))
    c.line(x + 60, y + h - 16, x + 104, y + 8, RED, 3)
    c.triangle(x + 100, y + 4, x + 100, y + 14, x + 112, y + 9, RED)
    # v4.7: clock face showing 13:30, top-right (like top 2) -- the
    # key number inside the scene, not just in the pill.
    c.circle(x + 158, y + 14, 12, WHITE)
    c.ring(x + 158, y + 14, 12, INK, 2)
    c.line(x + 158, y + 14, x + 165, y + 7, INK, 2)
    c.line(x + 158, y + 14, x + 158, y + 23, INK, 2)
    c.circle(x + 158, y + 14, 2, RED)


def icon_italy(c, x, y, w, h):
    # v4.7: dusk-orange sky is a gradient now (was flat). The train
    # is navy now (red on orange read poorly); the strike sign
    # moved left of the red scene-label pill (bottom-right, x 93+);
    # the wheels moved left of it too.
    vgrad(c, x, y, w, h, [(0.0, (240, 180, 120)), (1.0, (214, 132, 66))])
    # overhead wire + poles
    c.fill_rect(x + 8, y + 4, w - 16, 2, INK)
    c.fill_rect(x + 34, y + 4, 2, 12, INK)
    c.fill_rect(x + w - 22, y + 4, 2, 12, INK)
    # signal light, green, far left
    c.fill_rect(x + 12, y + 8, 10, 16, INK)
    c.circle(x + 17, y + 13, 3, GREEN)
    # train front, navy with pale windows
    c.fill_rect(x + 52, y + 8, 88, 30, NAVY)
    c.fill_rect(x + 60, y + 14, 30, 12, SKY)
    c.fill_rect(x + 102, y + 14, 30, 12, SKY)
    # v4.7: Italian tricolour on the train's nose (identity cue).
    c.fill_rect(x + 134, y + 14, 2, 12, (0, 140, 70))
    c.fill_rect(x + 136, y + 14, 2, 12, WHITE)
    c.fill_rect(x + 138, y + 14, 2, 12, (205, 40, 40))
    c.fill_rect(x + 58, y + 30, 76, 8, INK)
    c.circle(x + 58, y + 44, 5, INK)
    c.circle(x + 80, y + 44, 5, INK)
    # rails + platform edge (thin lines run under the scene pill)
    c.fill_rect(x + 8, y + h - 8, w - 16, 3, INK)
    c.fill_rect(x + 8, y + h - 14, w - 16, 3, INK)
    c.fill_rect(x + 8, y + h - 20, w - 16, 2, (150, 140, 120))
    # strike sign: circle + slash, mid-right, clear of the pill
    c.ring(x + 150, y + 24, 9, RED_D, 4)
    c.line(x + 144, y + 30, x + 156, y + 18, RED_D, 4)


def icon_woolworths(c, x, y, w, h):
    # v4.7: sage-green background is a gradient now (was flat). The
    # shelf was removed (it crowded the cart); the cart is navy now
    # (green on sage read poorly) and sits clear of the red
    # scene-label pill (bottom-right, x 81+).
    vgrad(c, x, y, w, h, [(0.0, (196, 210, 190)), (1.0, (150, 178, 148))])
    # shopping cart, navy, shifted up so its base clears the pill
    c.line(x + 30, y + 6, x + 130, y + 6, NAVY, 4)
    c.line(x + 30, y + 6, x + 44, y + 32, NAVY, 4)
    c.line(x + 130, y + 6, x + 122, y + 32, NAVY, 4)
    c.line(x + 44, y + 32, x + 122, y + 32, NAVY, 4)
    c.line(x + 56, y + 10, x + 60, y + 28, NAVY, 3)
    c.line(x + 80, y + 10, x + 80, y + 28, NAVY, 3)
    c.line(x + 104, y + 10, x + 100, y + 28, NAVY, 3)
    c.circle(x + 56, y + 40, 5, INK)
    c.circle(x + 74, y + 40, 5, INK)
    # price tag, top-right, clear of the pill
    c.polygon([(x + 148, y + 10), (x + 180, y + 10), (x + 180, y + 24),
               (x + 164, y + 32), (x + 148, y + 24)], GOLD)
    c.circle(x + 156, y + 18, 4, WHITE)
    # v4.7: "%" on the price tag -- the sale number inside the scene.
    c.text(x + 166, y + 14, "%", INK, 1.2, align="center", bold=True)


def icon_weather(c, x, y, w, h):
    # v4.7: steel-blue background is a gradient now (was flat). Rain
    # is navy now (sea-blue on steel read poorly) and shortened so
    # it ends above the red scene-label pill (bottom-right); the
    # euro coin moved to the top-right, clear of the pill.
    vgrad(c, x, y, w, h, [(0.0, (158, 182, 206)), (1.0, (108, 140, 172))])
    # sun with rays
    c.circle(x + 52, y + 20, 16, GOLD)
    c.circle(x + 52, y + 20, 10, YELLOW)
    for dx, dy in ((-22, 0), (22, 0), (0, -22), (0, 22), (-16, -16),
                   (16, -16), (-16, 16), (16, 16)):
        c.line(x + 52, y + 20, x + 52 + dx, y + 20 + dy, GOLD, 3)
    # cloud, soft grey puffs, top centre
    c.circle(x + 95, y + 10, 9, (210, 208, 200))
    c.circle(x + 105, y + 13, 7, (210, 208, 200))
    c.circle(x + 85, y + 13, 6, (210, 208, 200))
    # rain drops, five streaks, ending above the pill (y+33)
    for dx in (88, 100, 112, 124, 136):
        c.fill_rect(x + dx, y + 26, 5, 7, NAVY)
        c.triangle(x + dx - 1, y + 26, x + dx + 6, y + 26, x + dx + 2,
                   y + 18, NAVY)
    # graded bar chart, bottom-left: heat cost rising in three steps
    for bx0, bh0, bcol in ((x + 6, 5, GOLD), (x + 18, 9, ORANGE),
                           (x + 30, 13, RED)):
        c.fill_rect(bx0, y + h - 4 - bh0, 8, bh0, bcol)
    c.fill_rect(x + 4, y + h - 4, 38, 2, INK)
    # euro coin, top-right, clear of the pill
    c.circle(x + 152, y + 20, 11, YELLOW)
    c.ring(x + 152, y + 20, 11, GOLD, 3)
    c.text(x + 152, y + 13, "\u20ac", INK, 2, align="center")
    # v4.7: the key number inside the scene (like top 2's big €112bn).
    c.text(x + 48, y + 34, "\u20ac112bn", NAVY, 1.6, bold=True)


def icon_flu(c, x, y, w, h):
    # v4.7: pale-pink background is a gradient now (was flat). The
    # chart is raised so its low point clears the red scene-label
    # pill (bottom-right, x 97+); the two black legend bars were
    # removed (they sat under the pill).
    vgrad(c, x, y, w, h, [(0.0, (242, 214, 214)), (1.0, (224, 178, 178))])
    # hospital cross, clear of the number badge
    c.fill_rect(x + 34, y + 12, 30, 30, RED)
    c.fill_rect(x + 43, y + 17, 12, 20, WHITE)
    c.fill_rect(x + 38, y + 22, 22, 10, WHITE)
    # chart grid, faint, behind the rising line
    for gx0 in range(x + 76, x + w - 8, 18):
        c.vline(gx0, y + 8, 28, (200, 165, 165), 1)
    for gy0 in (y + 14, y + 26):
        c.hline(x + 76, gy0, w - 84, (200, 165, 165), 1)
    # rising chart, raised so it stays above the pill (y+36)
    c.line(x + 76, y + 34, x + 96, y + 28, SEA, 4)
    c.line(x + 96, y + 28, x + 118, y + 30, SEA, 4)
    c.line(x + 118, y + 30, x + 142, y + 18, SEA, 4)
    c.line(x + 142, y + 18, x + 164, y + 10, SEA, 4)
    for px, py in ((76, 34), (96, 28), (118, 30), (142, 18), (164, 10)):
        c.circle(x + px, y + py, 4, RED)
    # v4.7: the key number inside the scene (like top 2's big 3,834).
    c.text(x + 116, y + 3, "3,834", RED, 1.1, bold=True)


def icon_sydney(c, x, y, w, h):
    # v4.7: scorching-orange background is a gradient now (was
    # flat). The sun is yellow now (orange on orange was
    # invisible); the flame is red with a yellow core; thermometer,
    # waves and flame are raised/moved so they clear the red
    # scene-label pill (bottom-right, x 95+).
    vgrad(c, x, y, w, h, [(0.0, (244, 176, 104)), (1.0, (222, 116, 52))])
    # blazing sun with rays, yellow on orange
    c.circle(x + 46, y + 24, 18, YELLOW)
    c.circle(x + 46, y + 24, 11, GOLD)
    # v4.7: the temperature inside the sun (in-scene number, like top 2).
    c.text(x + 46, y + 18, "40\u00b0", RED, 1.2, align="center", bold=True)
    for dx, dy in ((-24, 0), (24, 0), (0, -24), (-17, -17), (17, -17)):
        c.line(x + 46, y + 24, x + 46 + dx, y + 24 + dy, GOLD, 3)
    # small skyline silhouette, low left
    for bx0, bh0 in ((x + 8, 14), (x + 20, 20), (x + 32, 10)):
        c.fill_rect(bx0, y + h - bh0, 10, bh0, (150, 130, 110))
    # thermometer with scale ticks, moved left of the pill
    c.fill_rect(x + 74, y + 8, 12, 30, WHITE)
    c.rect(x + 74, y + 8, 12, 30, INK, 2)
    c.fill_rect(x + 77, y + 22, 6, 14, RED)
    c.circle(x + 80, y + 42, 8, RED)
    for ty0 in (y + 12, y + 20, y + 28):
        c.fill_rect(x + 88, ty0, 6, 2, INK)
    # heat waves rising between thermometer and flame, raised
    for wx0 in (118, 126, 134):
        c.line(wx0, y + 32, wx0 + 4, y + 24, ORANGE, 2)
        c.line(wx0 + 4, y + 24, wx0, y + 16, ORANGE, 2)
        c.line(wx0, y + 16, wx0 + 4, y + 8, ORANGE, 2)
    # flame, raised so it ends above the pill, red with yellow core
    c.polygon([(x + 150, y + 32), (x + 138, y + 16), (x + 150, y + 6),
               (x + 158, y + 16), (x + 170, y + 8), (x + 166, y + 32)],
              RED)
    c.polygon([(x + 152, y + 32), (x + 148, y + 18), (x + 156, y + 12),
               (x + 160, y + 20), (x + 162, y + 32)], YELLOW)


def icon_bolton(c, x, y, w, h):
    # v4.7: blue-grey background is a gradient now (was flat). The
    # gavel is raised so it ends above the red scene-label pill
    # (bottom-right, x 96+); the base bar and steps are shortened
    # to clear it too.
    vgrad(c, x, y, w, h, [(0.0, (182, 194, 208)), (1.0, (140, 158, 178))])
    # flag on the pediment
    c.fill_rect(x + 62, y + 2, 2, 8, INK)
    c.fill_rect(x + 64, y + 2, 12, 6, RED)
    # courthouse pediment (trapezoid, flat bottom so the "5 YRS"
    # text fits) + columns + door
    c.polygon([(x + 30, y + 6), (x + 96, y + 6), (x + 88, y + 20),
               (x + 38, y + 20)], NAVY)
    # v4.7: the sentence length on the pediment (in-scene number).
    c.text(x + 63, y + 10, "5 YRS", WHITE, 0.9, align="center",
           bold=True)
    c.fill_rect(x + 30, y + 20, 66, 4, NAVY)
    for cx0 in (34, 52, 70, 88):
        c.fill_rect(x + cx0, y + 24, 8, 22, NAVY)
    c.fill_rect(x + 60, y + 32, 8, 14, INK)
    c.fill_rect(x + 28, y + 46, 66, 4, NAVY)
    # steps under the portico, shortened to clear the pill
    c.fill_rect(x + 22, y + h - 4, 72, 2, (160, 155, 150))
    # gavel, raised so it ends above the pill (y+36)
    c.line(x + 122, y + 14, x + 150, y + 30, (110, 85, 60), 5)
    c.fill_rect(x + 140, y + 8, 26, 10, (110, 85, 60))
    c.fill_rect(x + 114, y + 28, 34, 4, (110, 85, 60))


def icon_darfur(c, x, y, w, h):
    # v4.7: desert-tan background is a gradient now (was flat). The
    # tent is narrowed so its base clears the red scene-label pill
    # (bottom-right, x 98+); the flag and red cross are raised so
    # they end above the pill.
    vgrad(c, x, y, w, h, [(0.0, (222, 200, 164)), (1.0, (196, 170, 126))])
    # sun, top left
    c.circle(x + 18, y + 12, 8, GOLD)
    c.circle(x + 18, y + 12, 5, YELLOW)
    # v4.7: birds and a small cloud (sky detail, like the top entries).
    for bx0, by0 in ((x + 40, y + 6), (x + 100, y + 4)):
        c.line(bx0, by0, bx0 + 5, by0 - 4, INK, 2)
        c.line(bx0 + 5, by0 - 4, bx0 + 10, by0, INK, 2)
    c.circle(x + 150, y + 5, 5, (245, 240, 230))
    c.circle(x + 156, y + 7, 4, (245, 240, 230))
    # UN tent, large, with seam lines
    c.polygon([(x + 30, y + 44), (x + 30, y + 24), (x + 62, y + 8),
               (x + 94, y + 24), (x + 94, y + 44)], (60, 100, 150))
    c.line(x + 46, y + 16, x + 46, y + 44, (40, 80, 120), 2)
    c.line(x + 78, y + 16, x + 78, y + 44, (40, 80, 120), 2)
    c.fill_rect(x + 56, y + 28, 12, 16, INK)
    # second smaller tent, left
    c.polygon([(x + 8, y + 44), (x + 8, y + 34), (x + 22, y + 26),
               (x + 36, y + 34), (x + 36, y + 44)], (80, 120, 165))
    # ground line
    c.fill_rect(x + 8, y + 44, w - 16, 2, (120, 105, 80))
    # UN flag on pole, raised so it ends above the pill (y+36)
    c.fill_rect(x + 130, y + 12, 3, 20, INK)
    c.fill_rect(x + 133, y + 12, 34, 16, (60, 100, 150))
    c.circle(x + 150, y + 20, 6, WHITE)
    # red cross marker, raised so it ends above the pill
    c.fill_rect(x + 174, y + 16, 8, 16, RED)
    c.fill_rect(x + 168, y + 22, 20, 8, RED)


def icon_gonzalez(c, x, y, w, h):
    # v4.7: sky-blue background is a gradient now (was flat). The
    # crowd is kept to the left half so it clears the red
    # scene-label pill (bottom-right, x 103+).
    vgrad(c, x, y, w, h, [(0.0, (186, 212, 236)), (1.0, (128, 172, 208))])
    # cloud, soft puff, top centre-left (clear of badge and pill)
    c.circle(x + 40, y + 7, 7, (245, 244, 238))
    c.circle(x + 48, y + 10, 5, (245, 244, 238))
    # v4.7: small Venezuelan tricolour on a pole, top-right
    # (identity cue).
    c.fill_rect(x + 168, y + 4, 2, 18, INK)
    c.fill_rect(x + 170, y + 4, 16, 4, (240, 200, 60))
    c.fill_rect(x + 170, y + 8, 16, 4, (40, 80, 160))
    c.fill_rect(x + 170, y + 12, 16, 4, (205, 40, 40))
    # plane, lowered so the status pill stays clear
    c.polygon([(x + 20, y + 28), (x + 104, y + 20), (x + 132, y + 26),
               (x + 104, y + 34), (x + 20, y + 36)], WHITE)
    c.triangle(x + 78, y + 22, x + 92, y + 36, x + 100, y + 22, WHITE)
    c.fill_rect(x + 26, y + 30, 60, 3, RED)
    c.fill_rect(x + 118, y + 24, 12, 5, NAVY)
    # crowd dots + raised hands, left half only (clear of the pill)
    for cx0 in range(30, 96, 18):
        c.circle(x + cx0, y + 45, 4, INK)
        c.line(x + cx0 - 3, y + 41, x + cx0 - 6, y + 35, INK, 2)
        c.line(x + cx0 + 3, y + 41, x + cx0 + 6, y + 35, INK, 2)


def icon_chess(c, x, y, w, h):
    # v4.7: dark-navy background is a gradient now (was flat). The
    # board's dark squares are steel-blue now (ink on navy was
    # invisible), the knight and the score are white, and the score
    # moved up so it clears the red scene-label pill (bottom-right,
    # x 84+). The score "5-3" already sits inside the scene.
    vgrad(c, x, y, w, h, [(0.0, (38, 62, 96)), (1.0, (22, 38, 62))])
    # 4x4 board, clear of the number badge
    bx, by, s = x + 34, y + 6, 10
    for r in range(4):
        for col in range(4):
            colr = (70, 95, 130) if (r + col) % 2 == 0 else (235, 230, 215)
            c.fill_rect(bx + col * s, by + r * s, s, s, colr)
    c.rect(bx, by, 4 * s, 4 * s, (180, 190, 205), 2)
    # knight piece: bold white silhouette, top-right of the board
    kx, ky = x + 88, y + 2
    c.polygon([(kx, ky + 28), (kx + 5, ky + 11), (kx + 2, ky + 5),
               (kx + 10, ky + 8), (kx + 18, ky + 3), (kx + 21, ky + 10),
               (kx + 16, ky + 16), (kx + 24, ky + 28)], WHITE)
    c.fill_rect(kx - 3, ky + 28, 30, 5, WHITE)
    # score, above the pill
    c.text(x + 128, y + 14, "5-3", WHITE, 2)


# ------------------------------------------------------------ world map
# Rough continent polygons in a 300x128 local frame (x right, y down).
CONTINENTS = [
    # North America
    [(18, 22), (52, 8), (96, 10), (118, 26), (104, 44), (78, 40),
     (66, 56), (52, 52), (30, 40)],
    # South America
    [(92, 62), (118, 58), (132, 74), (124, 104), (108, 118), (96, 92)],
    # Europe
    [(146, 16), (172, 8), (188, 18), (180, 34), (158, 36), (144, 28)],
    # Africa
    [(148, 44), (176, 38), (192, 52), (186, 84), (170, 104), (156, 80),
     (146, 60)],
    # Asia
    [(192, 10), (250, 6), (288, 18), (282, 44), (252, 56), (222, 48),
     (200, 36), (190, 22)],
    # Australia
    [(238, 92), (268, 88), (284, 98), (272, 112), (244, 108)],
]

# Pin positions (local map coords) for stories 1-13. Spaced so no two
# pins overlap: Europe spread out (London west, Geneva centre,
# Brussels east, Kyiv far east), Washington/Maryland and the two
# Sydney pins offset from each other.
PINS = {
    1: (196, 14),    # Kyiv
    2: (262, 30),    # Pyongyang
    3: (206, 48),    # Hormuz
    4: (48, 32),     # Washington
    5: (146, 52),    # Rome
    6: (258, 96),    # Sydney (Woolworths)
    7: (174, 36),    # Brussels
    8: (130, 8),     # London
    9: (280, 112),   # Sydney (heat)
    10: (70, 48),    # Maryland
    11: (172, 62),   # Nyala, Darfur
    12: (100, 78),   # Caracas
    13: (152, 22),   # Geneva (chess)
}


def draw_map(c, x, y, w, h):
    # v4.3: the panel is 163px tall now (the DATE CHECK box below
    # grew to 63px), so the map frame is 112px and the continent /
    # pin y-coords are scaled by 112/128. The caption sits at the
    # panel's bottom-left, below the frame.
    c.fill_rect(x, y, w, h, NAVY)
    c.text(x + 10, y + 6, "WHERE IT HAPPENED", YELLOW, 2, bold=True)
    c.text(x + 10, y + 24, "PINS 1\u201313", WHITE, 2, bold=True)
    mx, my = x + 6, y + 40
    fh = h - 51  # 112 when h is 163
    sy = fh / 128.0
    # faint lat/long hairlines across the map frame
    for gx0 in (mx + 75, mx + 150, mx + 225):
        c.vline(gx0, my, fh, (70, 90, 120), 1)
    for gy0 in (int(my + 42 * sy), int(my + 85 * sy)):
        c.hline(mx, gy0, 300, (70, 90, 120), 1)
    for poly in CONTINENTS:
        c.polygon([(mx + px, my + int(py * sy)) for px, py in poly],
                  MAPGREEN)
    for num, (px, py) in PINS.items():
        cx, cy = mx + px, my + int(py * sy)
        r = 14 if num >= 10 else 11
        c.circle(cx, cy, r, RED)
        c.ring(cx, cy, r, WHITE, 2)
        c.text(cx, cy - 8, str(num), WHITE, 2, align="center", bold=True)
    c.text(x + 10, y + h - 9,
           "All 6 continents mapped \u00b7 Pins match stories 1\u201313",
           WHITE, 0.9)


# Status pill style (v4.3, like the top-1 entry): CLAIM is amber
# with dark text, TODAY is purple with white text; CONFIRMED stays
# dark green, OFFICIAL dark navy, REPORTED muted orange.
STATUS_STYLE = {
    "CONFIRMED": (GREEN, WHITE),
    "OFFICIAL": (NAVY, WHITE),
    "REPORTED": (ORANGE, WHITE),
    "TODAY": (PURPLE, WHITE),
    "CLAIM": (AMBER, INK),
}

# ------------------------------------------------------------- story data
# All 30 stories verified 4 Dec 2026 against primary sources
# (Reuters / AP / BBC / Al Jazeera / Euronews / ACCC / NHS / WMO).
# Heroes 1-3, grid 4-13, also-on 14-30.
# (scene label, category, headline, body, badge, scene, stat pill,
#  pill side, why-it-matters, source line) -- v4.3: the hero title
# is now a full serif headline under a red category label; the old
# short label moved into a red pill at the scene's bottom-right
# corner; the status badge sits at the card's bottom-right corner,
# on the source row (v4.2, user order: top-of-scene badges clashed
# with the scene art, as in the top-1 entry). Pill side "bl"/"tr"
# is the RED stat pill in the scene: "bl" below the top-left
# corner, "tr" top-right; picked per scene so it never covers the
# scene's bright centre (blast / sun). The number badge (red
# circle, white number) sits at the scene's top-left corner,
# slightly over the edge, as in the top-1 entry.
HEROES = [
    ("DAY OF MOURNING", "UKRAINE \u00b7 WAR",
     "Kyiv holds Day of Mourning for 13 killed",
     "Zelenskyy seeks interceptors.",
     "CONFIRMED", scene_kyiv, "13 KILLED", "bl",
     "WHY IT MATTERS \u2014 Raids widen; Kyiv seeks cover.",
     "REUTERS \u00b7 AL JAZEERA"),
    ("DAWN RETURN", "EAST ASIA \u00b7 DIPLOMACY",
     "Kim returns home by train at dawn",
     "Met Xi Jinping in Beijing.",
     "OFFICIAL", scene_kim, "1ST VISIT", "bl",
     "WHY IT MATTERS \u2014 First state visit to Beijing.",
     "KCNA \u00b7 REUTERS"),
    ("HORMUZ LIVE", "IRAN \u00b7 STRAIT OF HORMUZ",
     "Tehran claims three tankers hit mines in Hormuz",
     "Since Thursday night, IRGC says.",
     "CLAIM", scene_hormuz, "3 TANKERS", "tr",
     "WHY IT MATTERS \u2014 If true, tankers are at risk.",
     "REUTERS \u00b7 TASNIM"),
]

# (number, title, body, status, icon, source line, category,
#  scene label) -- v4.3: red category label above the title and a
# red scene-label pill at the scene's bottom-right corner, as in
# the top-1 entry. The status badge sits at the card's
# bottom-right corner, on the source row (v4.2).
GRID = [
    (4, "US jobs due", "Due 13:30 UTC. ~90K expected.",
     "TODAY", icon_jobs, "REUTERS", "US \u00b7 ECONOMY", "13:30 UTC"),
    (5, "Italy strike", "Strike halts trains and schools.",
     "CONFIRMED", icon_italy, "LA REPUBBLICA", "ITALY \u00b7 LABOUR",
     "24-HR STRIKE"),
    (6, "Woolworths", "Discounts misled shoppers.",
     "CONFIRMED", icon_woolworths, "REUTERS \u00b7 ACCC",
     "AUSTRALIA \u00b7 RETAIL", "COURT RULING"),
    (7, "EU weather", "Extremes may cost \u20ac112bn.",
     "REPORTED", icon_weather, "NATURE \u00b7 WSJ", "EUROPE \u00b7 CLIMATE",
     "\u20ac112BN HIT"),
    (8, "UK flu surge", "Flu beds hit 3,834 a day \u2014 a record.",
     "REPORTED", icon_flu, "NHS ENGLAND", "UK \u00b7 HEALTH",
     "3,834 IN BEDS"),
    (9, "Sydney heat", "West peaks 40\u201341\u00b0C. Fire bans.",
     "CONFIRMED", icon_sydney, "REUTERS", "AUSTRALIA \u00b7 WEATHER",
     "40\u201341\u00b0C PEAK"),
    (10, "Bolton case", "Sentencing today. 5 yrs sought.",
     "TODAY", icon_bolton, "CNN \u00b7 REUTERS \u00b7 AP", "US \u00b7 JUSTICE",
     "SENTENCING"),
    (11, "Darfur hit", "UN condemns drone hit on aid house.",
     "REPORTED", icon_darfur, "UN \u00b7 AL JAZEERA", "AFRICA \u00b7 AID",
     "AID SITE HIT"),
    (12, "Gonz\u00e1lez", "Returns after 27 months away.",
     "CONFIRMED", icon_gonzalez, "AP \u00b7 BBC",
     "LATIN AMERICA \u00b7 POLITICS", "EXILE ENDS"),
    (13, "Chess 9", "Sindarov leads 5\u20133 in Game 9.",
     "TODAY", icon_chess, "FIDE \u00b7 CHESS.COM", "SPORT \u00b7 CHESS",
     "GAME 9 TODAY"),
]

# (number, one-line text, source or "") -- two columns, 9 + 8 items,
# stories 14-30. The source is shown right-aligned in the same row,
# but ONLY where an outlet was verified for that story; items whose
# source was not verified this session carry "" and show no source.
# Tiger Woods (round played Thu 3 Dec) and Senegal 224 missing (boat
# left 19 Nov, first reported 1-2 Dec) were dropped: not 4 Dec stories.
# v4.3 swaps (parent, verified 4 Dec): 16 Nepal toll (first reported
# 3 Dec -- top 1 and top 2 both list it in DATE CHECK) -> RBI hikes
# rate to 6%; 18 Abby Choi (not a 4 Dec headline) -> Papua riot toll
# 62; 19 Carney 2030 goal (first reported 3 Dec) -> Verstappen tops
# FP1; 26 Manchester CS spray -> KOSPI sinks 5.01%; 27 Syria aide
# held -> Duterte takes the stand. Shortened where the 308px column
# forces it (measured with the real font): "RBI HIKES TO 6%" +
# "RBI \u00b7 BUSINESSLINE" (269px; the full "RBI \u00b7 THE HINDU
# BUSINESSLINE" needs 386px and would clip), "DUTERTE TAKES STAND"
# (the full "TAKES THE STAND" + source needs 328px and would clip).
ALSO_A = [
    (14, "TSMC $265BN FAB", "REUTERS"),
    (15, "FALCON 9 \u00d72 TODAY", "SPACEX"),
    (16, "RBI HIKES TO 6%", "RBI \u00b7 BUSINESSLINE"),
    (17, "EL NINO STRONGEST", "WMO \u00b7 BBC"),
    (18, "PAPUA RIOT TOLL 62", "REUTERS \u00b7 AFP"),
    (19, "VERSTAPPEN TOPS FP1", "REUTERS \u00b7 F1.COM"),
    (20, "NYC E-BIKE BAN", "BBC"),
    (21, "FAKE CALL ROW: DENIED", "REUTERS"),
    (22, "SERBIA VOTE BOYCOTT", "AP \u00b7 EURONEWS"),
]
ALSO_B = [
    (23, "EU ASYLUM DEAL", "COUNCIL OF THE EU"),
    (24, "BERLIN SUMMONS ENVOY", ""),
    (25, "TRUMP PERMIT LAW", ""),
    (26, "KOSPI SINKS 5.01%", "KOREA TIMES"),
    (27, "DUTERTE TAKES STAND", "REUTERS \u00b7 AP"),
    (28, "HANUKKAH AT SUNSET", ""),
    (29, "BITCOIN NEAR $52,000", ""),
    (30, "GAMBIA VOTES SATURDAY", ""),
]

STATS = [
    ("13+", "KILLED KYIV"),
    ("13:30", "UTC US JOBS"),
    ("\u20ac112bn", "EU WEATHER"),
    ("3,834", "FLU IN BEDS"),
    ("40\u201341\u00b0", "SYDNEY"),
    ("5\u20133", "CHESS 9"),
]

TICKER = "KYIV MOURNS \u00b7 HORMUZ CLAIM \u00b7 KIM HOME \u00b7 US JOBS 13:30 \u00b7 ITALY STRIKE"
UTC_LABEL = "THE DAY IN UTC"
# v4.1 (user order, 4 Dec 2026 ~20:56 WIB): the v4 strip was a flat
# navy bar -- "Background gambar the day in UTC nya polos, kurang
# kelihatan hidup" -- while the top-1 entry's lower band is alive.
# Fix: turn the strip into a pictured day timeline. The sky is a
# horizontal day arc (night -> dawn -> day -> dusk -> night) graded
# by each event's own time, so DARFUR 00:01 sits under night navy,
# the four midday events under pale day blue, and NROL-132 20:02
# under night navy again. Each event gets a mini pictogram, a bold
# time, a dot on the timeline line, and a bold name. Nothing else
# moves: strip stays y 420-456, heroes above and grid below untouched.
UTC_EVENTS = [
    ("00:01", "DARFUR", "moon"),
    ("12:55", "CHORUS", "note"),
    ("13:30", "US JOBS", "bars"),
    ("14:00", "CHESS 9", "chess"),
    ("14:30", "BOLTON", "gavel"),
    ("20:02", "NROL-132", "rocket"),
]
# sky stops (x, colour) across the full strip width: night holds to
# x=300, dawn blends in by 345, day blue runs to 820, dusk blends by
# 865, night again from 905 to the right edge.
SKY_STOPS = [
    (0, NAVY_D), (300, NAVY_D), (345, (198, 138, 88)),
    (385, (176, 196, 205)), (820, (188, 204, 211)),
    (865, (205, 138, 78)), (905, NAVY_D), (1024, NAVY_D),
]
DATE_CHECK = ("HUANG HEARING \u00b7 GAIA DR4 \u00b7 GAZA ISF \u00b7 KYIV MALL "
              "\u00b7 OIL FALL \u00b7 LNG HIT \u00b7 NEPAL 3,915 (3 DEC) \u00b7 CARNEY "
              "2030 (3 DEC) \u00b7 INDIA QUOTA VOTE (3 DEC) \u00b7 TURKIYE "
              "QUAKE (3 DEC) \u00b7 EU META SCAM-ADS (3 DEC) \u00b7 SPAIN "
              "VOTE (29 NOV) \u00b7 EUROPA CLIPPER (3 DEC)")


# ------------------------------------------------------------------ layout
def draw_masthead(c):
    c.fill_rect(0, 0, W, 104, NAVY)
    c.text(16, 12, "THE WORLD IN ONE DAY", YELLOW, 3, bold=True)
    # v4.7: the count is a small caps line at the top-right now
    # (was a huge gold "30") -- like the top 1/2 entries.
    c.text(1008, 16,
           "30 SOURCED STORIES \u00b7 6 CONTINENTS \u00b7 ALL TIMES UTC",
           WHITE, 1.4, align="right")
    # date at 4.25 (em 51px): ~652px wide
    c.text(16, 44, "FRIDAY 4 DECEMBER 2026", WHITE, 4.25, bold=True)


def draw_ticker(c):
    # v4.7: cream band + red italic serif (was a red strip with
    # white caps -- too loud), like top 1. Same ticker words.
    c.fill_rect(0, 104, W, 24, CREAM)
    # ticker at 2.0 italic (em 24px): ~880px wide, fits the band
    c.text_center(W // 2, 108, TICKER, RED, 2.0, italic=True)


def draw_stats(c):
    # v4.7: full NAVY strip with WHITE numbers (was white with navy
    # numbers -- weak contrast), like both top entries. Label in
    # salmon red on navy, captions in pale grey-blue, thin column
    # dividers between stats.
    c.fill_rect(0, 128, W, 62, NAVY)
    c.text_center(82, 140, "FRIDAY IN", SALMON, 2, bold=True)
    c.text_center(82, 161, "NUMBERS", SALMON, 2, bold=True)
    for i, (val, lab) in enumerate(STATS):
        cx = 156 + i * 143 + 71
        if i:
            c.vline(156 + i * 143, 136, 46, (70, 95, 125), 1)
        c.text(cx, 130, val, WHITE, 3, align="center", bold=True)
        # labels at 1.6 bold: at 1.75 bold "KILLED KYIV" measures
        # 142px, wider than the 138px column, and would wrap into
        # the hero cards below the strip
        c.text(cx, 160, lab, (190, 200, 212), 1.6, align="center",
               max_w=138, bold=True)


def draw_heroes(c):
    # v4.3: full serif headline under a red category label; the old
    # short label is a red pill at the scene's bottom-right corner;
    # WHY IT MATTERS (italic red, em dash) sits right after the
    # body, before the source row; the status pill stays at the
    # card's bottom-right corner. Vertical stack, all measured:
    # scene 193-311, number badge (px+8, py+8) r=10, category
    # py+124 (1.2), headline py+138 (2.0, 2 lines), body py+184
    # (1.5, 1 line), why py+200 (1.0 italic), source py+212 (1.0),
    # status pill py+210..py+224 (14px). Card inner bottom py+227.
    for i, (slabel, cat, headline, body, badge, scene, pill, side,
           why, src) in enumerate(HEROES):
        px = 12 + i * 336
        py = 190
        c.fill_rect(px, py, 328, 230, WHITE)
        c.rect(px, py, 328, 230, INK, 3)
        scene(c, px + 3, py + 3, 322, 118)
        # number badge: red circle, white number, at the scene's
        # top-left corner, slightly over the edge (as in top 1).
        c.circle(px + 8, py + 8, 10, RED)
        c.ring(px + 8, py + 8, 10, WHITE, 2)
        c.text(px + 8, py + 2, str(i + 1), WHITE, 1.5, align="center",
               bold=True)
        # red stat pill: below the top-left corner (left) or
        # top-right, per scene -- chosen so it never covers the
        # scene's bright centre (blast / sun). It stays on the scene.
        pw = text_width(pill, 1.5, bold=True) + 12
        if side == "tr":
            pill_x = px + 328 - 6 - pw
            pill_y = py + 11
        else:
            pill_x = px + 11
            pill_y = py + 37
        c.fill_rect(pill_x, pill_y, pw, 20, RED)
        c.text(pill_x + 6, pill_y + 4, pill, WHITE, 1.5, bold=True)
        # red scene-label pill, bottom-right of the scene, its
        # bottom edge flush with the scene's bottom edge.
        lw = text_width(slabel, 1.3, bold=True) + 12
        lx = px + 325 - 6 - lw
        c.fill_rect(lx, py + 105, lw, 16, RED)
        c.text(lx + 6, py + 108, slabel, WHITE, 1.3, bold=True)
        # category label, headline, body, why, source, status pill.
        c.text(px + 6, py + 124, cat, RED, 1.2, bold=True)
        c.text(px + 6, py + 138, headline, INK, 2.0, max_w=314,
               bold=True)
        c.text(px + 6, py + 184, body, INK, 1.5)
        c.text(px + 6, py + 200, why, RED, 1.0, italic=True)
        c.text(px + 6, py + 212, src, (110, 105, 95), 1.0)
        # status pill, bottom-right on the source row (v4.2, user
        # order -- like the top-1 entry, beside the source line).
        bcol, bfg = STATUS_STYLE[badge]
        bw = text_width(badge, 1.0, bold=True) + 10
        bx = px + 328 - 6 - bw
        c.fill_rect(bx, py + 210, bw, 14, bcol)
        c.text(bx + 5, py + 212, badge, bfg, 1.0, bold=True)


def _lerp(c0, c1, t):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * t + 0.5) for i in range(3))


def vgrad(c, x, y, w, h, stops):
    """Fill rect (x, y, w, h) with a vertical linear gradient through
    stops = [(t, colour), ...] with t in [0, 1] (v4.7: every scene
    sky is a gradient now, like the top 1/2 entries -- flat solid
    skies read dead next to theirs). One fill_rect per row; fully
    deterministic."""
    if h <= 0 or w <= 0:
        return
    stops = sorted(stops)
    for yy in range(y, y + h):
        t = (yy - y) / (h - 1) if h > 1 else 0.0
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                c.fill_rect(x, yy, w, 1, _lerp(c0, c1, f))
                break
        else:
            c.fill_rect(x, yy, w, 1, stops[-1][1])


def _sky_at(x):
    """Sky colour at column x: piecewise-linear through SKY_STOPS."""
    for i in range(len(SKY_STOPS) - 1):
        x0, c0 = SKY_STOPS[i]
        x1, c1 = SKY_STOPS[i + 1]
        if x0 <= x <= x1:
            t = 0.0 if x1 == x0 else (x - x0) / (x1 - x0)
            return _lerp(c0, c1, t)
    return SKY_STOPS[-1][1]


def _utc_icon(c, kind, ix, iy):
    """Mini 12x12 pictogram for one timeline event, at (ix, iy).
    Same flat-primitive language as the grid icons; never 3D."""
    if kind == "moon":
        # gold crescent: gold disc, night disc carved out of it
        c.circle(ix + 6, iy + 6, 5, GOLD)
        c.circle(ix + 9, iy + 4, 4, NAVY_D)
    elif kind == "note":
        c.circle(ix + 4, iy + 8, 3, RED)
        c.fill_rect(ix + 6, iy + 1, 2, 8, RED)
        c.triangle(ix + 7, iy + 1, ix + 11, iy + 4, ix + 7, iy + 5, RED)
    elif kind == "bars":
        c.fill_rect(ix + 1, iy + 8, 3, 4, GREEN)
        c.fill_rect(ix + 5, iy + 5, 3, 7, GREEN)
        c.fill_rect(ix + 9, iy + 2, 3, 10, GREEN)
    elif kind == "chess":
        c.fill_rect(ix, iy, 6, 6, INK)
        c.fill_rect(ix + 6, iy, 6, 6, WHITE)
        c.fill_rect(ix, iy + 6, 6, 6, WHITE)
        c.fill_rect(ix + 6, iy + 6, 6, 6, INK)
    elif kind == "gavel":
        c.fill_rect(ix + 1, iy + 2, 8, 4, INK)
        c.line(ix + 6, iy + 6, ix + 11, iy + 11, INK, 2)
    elif kind == "rocket":
        c.triangle(ix + 6, iy + 1, ix + 3, iy + 8, ix + 9, iy + 8, ORANGE)
        c.triangle(ix + 3, iy + 7, ix + 1, iy + 11, ix + 4, iy + 10, RED)
        c.triangle(ix + 9, iy + 7, ix + 11, iy + 11, ix + 8, iy + 10, RED)
        c.circle(ix + 6, iy + 5, 1, WHITE)


def draw_utc(c):
    # Day timeline, y 420-456 (unchanged height): sky gradient across
    # the whole strip, label in its own night zone at the left, then
    # six evenly spaced events. Geometry, all measured: time row at
    # y=421 scale 1.2 (cap ~10.3px, ink 421-431); timeline line at
    # y=435 (2px); dot r=3 + white ring at (cx, 436) spans 432-440,
    # clear of both text rows; name row at y=442 scale 1.2 (ink
    # 442-452); thin horizon rule at y=454. Night slots (DARFUR,
    # NROL-132) use WHITE text on navy; day slots use INK on pale
    # blue. Nothing wraps, nothing crowds, nothing crosses a box edge.
    for xx in range(W):
        c.fill_rect(xx, 420, 1, 36, _sky_at(xx))
    c.text(16, 430, UTC_LABEL, YELLOW, 2, bold=True)
    c.vline(218, 424, 28, BLUE_L, 2)
    # sky furniture in the gaps between event groups: high sun (day,
    # middle) and stars (night, right). No standalone moon: the DARFUR
    # icon already is a crescent, and a second one 20px away read as
    # a duplicate.
    c.circle(486, 427, 5, GOLD)
    for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6)):
        c.fill_rect(486 + dx - 1, 427 + dy - 1, 2, 2, GOLD)
    c.fill_rect(340, 424, 2, 2, WHITE)
    c.fill_rect(985, 424, 2, 2, WHITE)
    c.fill_rect(1000, 431, 2, 2, WHITE)
    # timeline line + horizon rule
    c.fill_rect(226, 435, 782, 2, (240, 235, 220))
    c.fill_rect(226, 454, 782, 1, (200, 210, 218))
    slot_w = 782 / 6
    for i, (tm, name, kind) in enumerate(UTC_EVENTS):
        cx = int(226 + slot_w * (i + 0.5) + 0.5)
        night = i in (0, 5)
        tcol = WHITE if night else INK
        # top row: [12px icon] + bold time, group centred on the slot
        tw = text_width(tm, 1.2, bold=True)
        gx = cx - (12 + 4 + tw) // 2
        _utc_icon(c, kind, gx, 421)
        c.text(gx + 16, 421, tm, tcol, 1.2, bold=True)
        # dot on the timeline line
        c.ring(cx, 436, 4, WHITE, 1)
        c.circle(cx, 436, 3, RED)
        # bottom row: bold event name, centred
        c.text(cx, 442, name, tcol, 1.2, align="center", bold=True)


def draw_grid(c):
    # v4.3: red category label above the title and a red scene-label
    # pill at the scene's bottom-right corner, as in the top-1
    # entry. Vertical stack, all measured: icon y+2..y+50, category
    # y+51 (1.1), title y+63 (2.0, 1 line), body y+91 (1.5, 2
    # lines), source y+128 (1.0), status pill y+126..y+140 (14px).
    # Card inner bottom y+144.
    for i, (num, title, body, status, icon, src, cat,
           slabel) in enumerate(GRID):
        row, col = divmod(i, 5)
        x = 12 + col * 201
        y = 456 + row * 154
        c.fill_rect(x, y, 193, 146, WHITE)
        c.rect(x, y, 193, 146, INK, 2)
        icon(c, x + 2, y + 2, 189, 48)
        # story number badge: circle for 1 digit, pill for 2 digits
        # (2 scale-2 digits are 28px wide, wider than a 22px circle)
        if num >= 10:
            c.fill_rect(x + 2, y + 15, 30, 22, NAVY)
            c.text(x + 17, y + 18, str(num), WHITE, 2, align="center",
                   bold=True)
        else:
            c.circle(x + 16, y + 26, 11, NAVY)
            c.ring(x + 16, y + 26, 11, WHITE, 2)
            c.text(x + 16, y + 18, str(num), WHITE, 2, align="center",
                   bold=True)
        # red scene-label pill, bottom-right of the scene, its
        # bottom edge flush with the scene's bottom edge.
        lw = text_width(slabel, 1.0, bold=True) + 10
        c.fill_rect(x + 191 - 6 - lw, y + 36, lw, 14, RED)
        c.text(x + 191 - 6 - lw + 5, y + 38, slabel, WHITE, 1.0,
               bold=True)
        # category label, title, body, source, status pill.
        c.text(x + 6, y + 51, cat, RED, 1.1, bold=True)
        c.text(x + 6, y + 63, title, INK, 2.0, max_w=183, bold=True)
        c.text(x + 6, y + 91, body, INK, 1.5, max_w=179)
        # source line, small grey caps at the card's foot
        c.text(x + 6, y + 128, src, (110, 105, 95), 1.0)
        # status pill, bottom-right on the source row (v4.2, user
        # order -- like the top-1 entry, beside the source line, not
        # on the icon art). y+126..y+140, 4px clear of the bottom
        # border; the longest source + pill still fits (Italy and
        # Sydney sources trimmed to one verified outlet above).
        scol, sfg = STATUS_STYLE[status]
        pw = text_width(status, 1, bold=True) + 10
        c.fill_rect(x + 193 - 6 - pw, y + 126, pw, 14, scol)
        c.text(x + 193 - 6 - pw + 5, y + 129, status, sfg, 1, bold=True)


def draw_map_also(c):
    # world map panel (v4.3: 163px tall -- the DATE CHECK box below
    # grew, so the panel ends at 919, not 940)
    draw_map(c, 12, 756, 300, 163)
    # also-on list: two columns with a HARD measured gutter. Column A
    # text may never pass x=660, column B text never past x=1004; the
    # fit_text guard clips anything longer, and a hairline divider
    # marks the gutter so the columns can never read as one block.
    # v4.3: the panel is 27px shorter, so the rows run at 16px pitch
    # and scale 1.4 (ink ~13.8px, ~2px gap -- the v3 lesson was that
    # scale-2 ink at 18px pitch merges; 1.4 at 16px still reads as
    # separate rows).
    # Key text stays legible at 300px wide: the gap, not the size,
    # is what keeps the list readable.
    # v4.6: also-on panel is pure WHITE now (was PAPER) -- it
    # still reads as a panel: navy map on its left, grid-card
    # bottom borders above, white DATE CHECK box with red border
    # below, hairline divider at x=668 inside.
    c.fill_rect(320, 756, 692, 163, WHITE)
    c.text(320, 758, "AND ALSO \u2014 STORIES 14\u201330", INK, 1.75,
           bold=True)
    c.text(1012, 758, "17 MORE BRIEFS", (110, 105, 95), 1.0,
           align="right")
    c.vline(668, 778, 140, GREY_L, 2)
    for col_x, txt_x, limit, items in ((328, 352, 308, ALSO_A),
                                       (676, 700, 304, ALSO_B)):
        for j, (num, txt, src) in enumerate(items):
            yy = 774 + j * 16
            c.text(col_x, yy + 4, str(num), RED, 1, bold=True)
            if src:
                sw = text_width(src, 1.0)
                tlim = limit - sw - 10
                # items at 1.4: at 1.5 "SERBIA VOTE BOYCOTT" (229px)
                # and "ABBY CHOI LIFE TERMS" (218px) exceed the room
                # left after their source and would be clipped
                c.text(txt_x, yy, fit_text(txt, tlim, 1.4), INK, 1.4)
                c.text(txt_x + limit - sw, yy + 4, src, (110, 105, 95),
                       1.0)
            else:
                c.text(txt_x, yy, fit_text(txt, limit, 1.4), INK, 1.4)


def draw_date_check(c):
    # v4.7: WHITE box with a RED border and RED title (was a pink
    # fill -- too soft), like top 1. Same 13 left-out items.
    # The exclusion list is 63px tall (919-982): header on its own
    # line, items wrapped to two lines at scale 1.35 (measured:
    # 1.4 wraps to three lines, 1.35 to two). Nothing crosses the
    # footer.
    c.fill_rect(0, 919, W, 63, WHITE)
    c.rect(0, 919, W, 63, RED, 2)
    c.text(16, 923, "DATE CHECK \u2014 LEFT OUT, NOT 4 DECEMBER:",
           RED, 1.75, bold=True)
    c.text(16, 946, DATE_CHECK, DARKRED, 1.35, max_w=992)


def draw_footer(c):
    c.fill_rect(0, 982, W, 42, NAVY)
    c.text(16, 988,
           "HOW SURE: CONFIRMED = 2+ OUTLETS \u00b7 OFFICIAL = ON RECORD",
           WHITE, 2)
    c.text(16, 1006,
           "REPORTED = 1 OUTLET \u00b7 TODAY = SCHEDULED \u00b7 "
           "SCENES DRAWN, NOT PHOTOS", YELLOW, 2)


def render():
    c = Canvas()
    c.fill_rect(0, 0, W, H, WHITE)   # v4.5: white paper, was CREAM
    draw_masthead(c)
    draw_ticker(c)
    draw_stats(c)
    draw_heroes(c)
    draw_utc(c)
    draw_grid(c)
    draw_map_also(c)
    draw_date_check(c)
    draw_footer(c)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, render())
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))
    return 0


if __name__ == "__main__":
    sys.exit(main())
