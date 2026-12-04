#!/usr/bin/env python3
"""ttffont.py -- pure-Python TrueType font loader + rasterizer.

Standard library only (struct, math). No network, no wall clock, no
randomness, no hinting: the same font file always renders the same
pixels, so the entry stays byte-identical across runs.

Why this file exists (news-image-20261204, typography v4): the user
rejected three hand-drawn stroke fonts in a row (v1 5x7 bitmap, v2
geometric sans, v3 serif strokes) -- all read as a "koran game", not
a printed newspaper. A hand-drawn font can never look typeset. The
fix is a real font: Liberation Serif (SIL OFL 1.1), shipped in
fonts/ beside this module, rendered here with a real TrueType
rasterizer.

What it does:
  * parses the offset table, head, hhea, maxp, hmtx, loca, cmap
    (formats 4, 6 and 12), kern (format 0) and glyf tables;
  * resolves simple glyphs (on/off-curve points, implicit midpoints)
    and composite glyphs (XY offsets, uniform / x-y / 2x2 scales);
  * flattens quadratic outlines to line segments (16 fixed steps per
    curve -- deterministic, no adaptive subdivision);
  * fills with a scanline non-zero-winding rule at 4x supersampling
    and box-filters down, so edges are genuinely anti-aliased;
  * measures text with hmtx advances + kern pairs and wraps by
    measured width.

Coordinates: font units are y-up with the baseline at 0. Device
coordinates are y-down with the CAP TOP at 0 (that is the y the
canvas text() call passes: y = top of the cap height, same
convention as the v3 stroke font, so every call site keeps working).
cap_height comes from the OS/2 table when present.
"""

import math
import struct

SS = 4  # supersampling factor (4x4 box filter)


class FontError(Exception):
    pass


def _u16(b, o):
    return struct.unpack_from(">H", b, o)[0]


def _i16(b, o):
    return struct.unpack_from(">h", b, o)[0]


def _u32(b, o):
    return struct.unpack_from(">I", b, o)[0]


def _i8(b, o):
    return struct.unpack_from(">b", b, o)[0]


def _f2dot14(b, o):
    return _i16(b, o) / 16384.0


class Font:
    def __init__(self, path):
        with open(path, "rb") as f:
            data = f.read()
        self.data = data
        if data[:4] not in (b"\x00\x01\x00\x00", b"true", b"OTTO"):
            raise FontError("not a TrueType file: %s" % path)
        n = _u16(data, 4)
        self.tables = {}
        for i in range(n):
            o = 12 + i * 16
            tag = data[o:o + 4].decode("latin-1")
            self.tables[tag] = (_u32(data, o + 8), _u32(data, o + 12))
        for t in ("head", "hhea", "maxp", "hmtx", "loca", "cmap", "glyf"):
            if t not in self.tables:
                raise FontError("missing table %s in %s" % (t, path))
        ho, _ = self.tables["head"]
        self.units_per_em = _u16(data, ho + 18)
        self.index_to_loc_format = _i16(data, ho + 50)
        hho, _ = self.tables["hhea"]
        self.ascent = _i16(data, hho + 4)
        self.descent = _i16(data, hho + 6)
        self.num_hmetrics = _u16(data, hho + 34)
        mpo, _ = self.tables["maxp"]
        self.num_glyphs = _u16(data, mpo + 4)
        # OS/2 sCapHeight (offset 88) when the table is long enough.
        self.cap_height = 1466
        if "OS/2" in self.tables:
            oo, ol = self.tables["OS/2"]
            if ol >= 90:
                ch = _i16(data, oo + 88)
                if ch > 0:
                    self.cap_height = ch
        # hmtx: advances + left side bearings.
        hmo, _ = self.tables["hmtx"]
        self.advances = []
        self.lsbs = []
        for g in range(self.num_glyphs):
            if g < self.num_hmetrics:
                self.advances.append(_u16(data, hmo + g * 4))
                self.lsbs.append(_i16(data, hmo + g * 4 + 2))
            else:
                self.advances.append(self.advances[-1])
                self.lsbs.append(_i16(data, hmo + self.num_hmetrics * 4
                                      + (g - self.num_hmetrics) * 2))
        # loca: glyph byte offsets into glyf.
        loo, _ = self.tables["loca"]
        self.loca = []
        if self.index_to_loc_format == 0:
            for g in range(self.num_glyphs + 1):
                self.loca.append(_u16(data, loo + g * 2) * 2)
        else:
            for g in range(self.num_glyphs + 1):
                self.loca.append(_u32(data, loo + g * 4))
        self.cmap = {}
        self._parse_cmap()
        self.kern_pairs = {}
        self._parse_kern()
        self._outline_cache = {}
        self._bitmap_cache = {}

    # ------------------------------------------------------------ tables
    def _parse_cmap(self):
        d = self.data
        co, _ = self.tables["cmap"]
        nsub = _u16(d, co + 2)
        best = None
        for i in range(nsub):
            off = _u32(d, co + 4 + i * 8 + 4)
            fmt = _u16(d, co + off)
            rank = {12: 3, 4: 2, 6: 1}.get(fmt, 0)
            if rank and (best is None or rank > best[0]):
                best = (rank, co + off, fmt)
        if best is None:
            raise FontError("no usable cmap subtable")
        _, so, fmt = best
        if fmt == 4:
            seg = _u16(d, so + 6) // 2
            end_o = so + 14
            start_o = end_o + 2 * seg + 2
            delta_o = start_o + 2 * seg
            range_o = delta_o + 2 * seg
            for i in range(seg):
                end = _u16(d, end_o + 2 * i)
                start = _u16(d, start_o + 2 * i)
                if start == 0xFFFF and end == 0xFFFF:
                    continue
                delta = _i16(d, delta_o + 2 * i)
                ro = _u16(d, range_o + 2 * i)
                for cp in range(start, end + 1):
                    if ro == 0:
                        gid = (cp + delta) & 0xFFFF
                    else:
                        addr = range_o + 2 * i + ro + 2 * (cp - start)
                        g = _u16(d, addr)
                        gid = (g + delta) & 0xFFFF if g else 0
                    if gid:
                        self.cmap[cp] = gid
        elif fmt == 12:
            n = _u32(d, so + 12)
            for i in range(n):
                o = so + 16 + i * 12
                start, end = _u32(d, o), _u32(d, o + 4)
                gid0 = _u32(d, o + 8)
                for cp in range(start, end + 1):
                    self.cmap[cp] = gid0 + (cp - start)
        elif fmt == 6:
            first = _u16(d, so + 6)
            count = _u16(d, so + 8)
            for i in range(count):
                gid = _u16(d, so + 10 + 2 * i)
                if gid:
                    self.cmap[first + i] = gid

    def _parse_kern(self):
        if "kern" not in self.tables:
            return
        ko, kl = self.tables["kern"]
        d = self.data
        if kl < 4:
            return
        ntab = _u16(d, ko + 2)
        o = ko + 4
        for _ in range(ntab):
            if o + 6 > ko + kl:
                break
            length = _u16(d, o + 2)
            coverage = _u16(d, o + 4)
            if length <= 0:
                break
            if (coverage >> 8) == 0:  # format 0, horizontal
                npairs = _u16(d, o + 6)
                po = o + 14
                for _i in range(npairs):
                    if po + 6 > ko + kl:
                        break
                    left = _u16(d, po)
                    right = _u16(d, po + 2)
                    val = _i16(d, po + 4)
                    if val:
                        self.kern_pairs[(left, right)] = val
                    po += 6
            o += length

    # ------------------------------------------------------------ glyphs
    def gid(self, ch):
        return self.cmap.get(ord(ch), 0)

    def advance_units(self, gid):
        if 0 <= gid < len(self.advances):
            return self.advances[gid]
        return 0

    def kern_units(self, g1, g2):
        return self.kern_pairs.get((g1, g2), 0)

    def outline(self, gid):
        """List of contours; each contour is a list of (x, y, on_curve)
        in font units, y up. Composite glyphs are flattened."""
        if gid in self._outline_cache:
            return self._outline_cache[gid]
        contours = self._outline(gid, 0)
        self._outline_cache[gid] = contours
        return contours

    def _outline(self, gid, depth):
        if gid == 0 or gid >= self.num_glyphs or depth > 4:
            return []
        go, _ = self.tables["glyf"]
        g0 = self.loca[gid]
        g1 = self.loca[gid + 1]
        if g1 <= g0:
            return []
        d = self.data
        base = go + g0
        ncont = _i16(d, base)
        if ncont >= 0:
            return self._simple_outline(base, ncont)
        # Composite glyph: components with optional transforms.
        o = base + 10
        out = []
        while True:
            flags = _u16(d, o)
            comp = _u16(d, o + 2)
            o += 4
            if flags & 0x0001:  # args are words
                a1 = _i16(d, o)
                a2 = _i16(d, o + 2)
                o += 4
            else:
                a1 = _i8(d, o)
                a2 = _i8(d, o + 1)
                o += 2
            if flags & 0x0002:  # args are x/y offsets
                dx, dy = a1, a2
            else:
                dx, dy = 0, 0  # point matching: not needed here
            if flags & 0x0008:  # uniform scale
                s = _f2dot14(d, o)
                o += 2
                m = (s, 0.0, 0.0, s)
            elif flags & 0x0040:  # x and y scales
                sx = _f2dot14(d, o)
                sy = _f2dot14(d, o + 2)
                o += 4
                m = (sx, 0.0, 0.0, sy)
            elif flags & 0x0080:  # 2x2 matrix
                m = (_f2dot14(d, o), _f2dot14(d, o + 2),
                     _f2dot14(d, o + 4), _f2dot14(d, o + 6))
                o += 8
            else:
                m = (1.0, 0.0, 0.0, 1.0)
            sub = self._outline(comp, depth + 1)
            for contour in sub:
                out.append([(x * m[0] + y * m[2] + dx,
                             x * m[1] + y * m[3] + dy, on)
                            for (x, y, on) in contour])
            if not (flags & 0x0020):  # MORE_COMPONENTS
                break
        return out

    def _simple_outline(self, base, ncont):
        d = self.data
        o = base + 10
        end_pts = [_u16(d, o + 2 * i) for i in range(ncont)]
        o += 2 * ncont
        instr_len = _u16(d, o)
        o += 2 + instr_len
        npts = end_pts[-1] + 1 if ncont else 0
        flags = []
        while len(flags) < npts:
            f = d[o]
            o += 1
            flags.append(f)
            if f & 0x08:  # REPEAT_FLAG
                rep = d[o]
                o += 1
                flags.extend([f] * rep)
        xs = []
        x = 0
        for f in flags:
            if f & 0x02:  # X_SHORT_VECTOR
                dx = d[o]
                o += 1
                x += dx if (f & 0x10) else -dx
            elif f & 0x10:  # X_IS_SAME_OR_POSITIVE_X_SHORT_VECTOR
                pass
            else:
                x += _i16(d, o)
                o += 2
            xs.append(x)
        ys = []
        y = 0
        for f in flags:
            if f & 0x04:  # Y_SHORT_VECTOR
                dy = d[o]
                o += 1
                y += dy if (f & 0x20) else -dy
            elif f & 0x20:  # Y_IS_SAME_OR_POSITIVE_Y_SHORT_VECTOR
                pass
            else:
                y += _i16(d, o)
                o += 2
            ys.append(y)
        pts = [(xs[i], ys[i], bool(flags[i] & 0x01))
               for i in range(npts)]
        contours = []
        start = 0
        for end in end_pts:
            contours.append(pts[start:end + 1])
            start = end + 1
        return contours

    # --------------------------------------------------------- flattening
    def _dev(self, x, y, scale):
        """Font-unit point -> supersampled device coords (y down,
        origin at the cap top). scale = px per font unit."""
        return (x * scale * SS, (self.cap_height - y) * scale * SS)

    @staticmethod
    def _quad(a, c, b, steps=16):
        """Quadratic Bezier a->b via control c, subdivided into fixed
        steps. Returns points excluding a, including b."""
        out = []
        for k in range(1, steps + 1):
            t = k / steps
            u = 1.0 - t
            out.append((u * u * a[0] + 2 * u * t * c[0] + t * t * b[0],
                        u * u * a[1] + 2 * u * t * c[1] + t * t * b[1]))
        return out

    def _flatten(self, contours, scale):
        """Contours -> list of polygons in supersampled device coords
        (y down, cap top at 0)."""
        polys = []
        for contour in contours:
            n = len(contour)
            if n == 0:
                continue
            if contour[0][2]:
                start = (contour[0][0], contour[0][1])
                seq = contour
            elif contour[-1][2]:
                start = (contour[-1][0], contour[-1][1])
                seq = contour[-1:] + contour[:-1]
            else:
                mx = (contour[0][0] + contour[-1][0]) / 2.0
                my = (contour[0][1] + contour[-1][1]) / 2.0
                start = (mx, my)
                seq = [(mx, my, True)] + contour
            walk = list(seq[1:]) + [(start[0], start[1], True)]
            poly = [self._dev(start[0], start[1], scale)]
            cur = start
            pending = []
            for (x, y, on) in walk:
                if on:
                    if not pending:
                        poly.append(self._dev(x, y, scale))
                    elif len(pending) == 1:
                        poly.extend(self._quad(
                            self._dev(cur[0], cur[1], scale),
                            self._dev(pending[0][0], pending[0][1], scale),
                            self._dev(x, y, scale)))
                    else:
                        prev = cur
                        for k in range(len(pending) - 1):
                            mid = ((pending[k][0] + pending[k + 1][0]) / 2.0,
                                   (pending[k][1] + pending[k + 1][1]) / 2.0)
                            poly.extend(self._quad(
                                self._dev(prev[0], prev[1], scale),
                                self._dev(pending[k][0], pending[k][1], scale),
                                self._dev(mid[0], mid[1], scale)))
                            prev = mid
                        poly.extend(self._quad(
                            self._dev(prev[0], prev[1], scale),
                            self._dev(pending[-1][0], pending[-1][1], scale),
                            self._dev(x, y, scale)))
                    cur = (x, y)
                    pending = []
                else:
                    pending.append((x, y))
            if len(poly) >= 3:
                polys.append(poly)
        return polys

    # -------------------------------------------------------- rasterizing
    @staticmethod
    def _fill(polys, w_ss, h_ss):
        """Non-zero winding scanline fill at supersampled resolution.
        Returns a bytearray of 0/255, w_ss * h_ss."""
        buf = bytearray(w_ss * h_ss)
        edges = []
        for poly in polys:
            n = len(poly)
            for i in range(n):
                x0, y0 = poly[i]
                x1, y1 = poly[(i + 1) % n]
                if y0 == y1:
                    continue
                edges.append((y0, y1, x0, x1))
        for yy in range(h_ss):
            yc = yy + 0.5
            crossings = []
            for (y0, y1, x0, x1) in edges:
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    t = (yc - y0) / (y1 - y0)
                    crossings.append((x0 + t * (x1 - x0),
                                      1 if y1 > y0 else -1))
            if not crossings:
                continue
            crossings.sort(key=lambda c: c[0])
            winding = 0
            base = yy * w_ss
            for k in range(len(crossings) - 1):
                winding += crossings[k][1]
                if winding != 0:
                    a = int(math.ceil(crossings[k][0] - 0.5))
                    b = int(math.ceil(crossings[k + 1][0] - 0.5))
                    if a < 0:
                        a = 0
                    if b > w_ss:
                        b = w_ss
                    for xx in range(a, b):
                        buf[base + xx] = 255
        return buf

    def glyph_bitmap(self, gid, px):
        """Supersampled ink for one glyph at em size px.

        Returns (buf, w_ss, h_ss, ox_ss, oy_ss, advance_px):
        buf is w_ss*h_ss bytes of 0/255; its top-left sits at
        (pen_x_ss + ox_ss, cap_top_ss + oy_ss), where pen_x is the
        pen position in final px and cap_top is the cap-top y in
        final px. advance_px is the pen advance in final px."""
        key = (gid, px)
        if key in self._bitmap_cache:
            return self._bitmap_cache[key]
        scale = px / self.units_per_em
        adv = self.advance_units(gid) * scale
        contours = self.outline(gid)
        if not contours:
            res = (bytearray(), 0, 0, 0, 0, adv)
            self._bitmap_cache[key] = res
            return res
        polys = self._flatten(contours, scale)
        xs = [p[0] for poly in polys for p in poly]
        ys = [p[1] for poly in polys for p in poly]
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        ox = int(math.floor(min_x))
        oy = int(math.floor(min_y))
        w_ss = int(math.ceil(max_x)) - ox
        h_ss = int(math.ceil(max_y)) - oy
        if w_ss <= 0 or h_ss <= 0:
            res = (bytearray(), 0, 0, 0, 0, adv)
            self._bitmap_cache[key] = res
            return res
        shifted = [[(x - ox, y - oy) for (x, y) in poly] for poly in polys]
        buf = self._fill(shifted, w_ss, h_ss)
        res = (buf, w_ss, h_ss, ox, oy, adv)
        self._bitmap_cache[key] = res
        return res

    # ---------------------------------------------------------- measuring
    def measure_units(self, text):
        """Advance width of text in font units (advances + kerning)."""
        total = 0
        prev = None
        for ch in text:
            gid = self.gid(ch)
            if gid == 0:
                gid = self.gid(" ")
            total += self.advance_units(gid)
            if prev is not None:
                total += self.kern_units(prev, gid)
            prev = gid
        return total

    def measure_px(self, text, px):
        return self.measure_units(text) * px / self.units_per_em

    def wrap(self, text, px, max_w):
        """Greedy word wrap by measured width; list of lines."""
        words = text.split(" ")
        lines = []
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if self.measure_px(trial, px) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines
