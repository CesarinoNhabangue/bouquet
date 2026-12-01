#!/usr/bin/env python3
"""
VOXEL BOUQUET  -  a 3D brick-built flower bouquet
=================================================

A real-time 3D LEGO-style flower bouquet built entirely from square blocks,
rendered with glossy plastic, studs, brick seams and soft shadows, rotating
a full 360 degrees. Add a tiny gift tag and write your own message on it.

Install (once)
--------------
    pip install --prefer-binary pygame-ce moderngl numpy

Run
---
    python voxel_bouquet.py

    Options:  --text "HAPPY BIRTHDAY"   --no-tag   --speed 30
              --size 1600x1000   --maximized   --fullscreen

Design your bouquet (click "Design" or press D)
-------------------
    Flowers     roses, blossoms, tulips, daisies, lavender (mix any of them),
                each in its own colour, plus baby's breath on / off
    Intensity   from soft pastel to vivid
    Size        small, medium, large or huge - the arrangement is automatic
    Wrapping    none, paper, cone or ruffle; plain, two-tone, stripes, dots
                or speckle; ten colours
    Bow         none, band, bow or grand bow; nine colours
    Presets     eight ready-made bouquets (Classic Romance, Red Passion, ...)
    Buttons     "Surprise me" for a random design, "Reset" for the original

Controls (also shown in the app: click  ?  or press H)
--------
    Mouse     drag = turn the bouquet, scroll = zoom, double-click = reset
    D         open / close the Design panel
    Tab       show / hide the tag (animated)
    Enter     write your message on the tag (Enter = apply, Esc = cancel)
    C         close-up of the tag
    Space     pause / play          Left / Right   slower / faster
    R         reverse direction     S              shadows on / off
    F         fullscreen            M              maximise
    [ / ]     smaller / bigger      0              reset view
    Q         quit

The control bar at the bottom is clickable and fades away when you are not
using the mouse. Everything you may want to change is in PARAMETERS below.
"""

import argparse
import math
import sys
import time

import numpy as np

# =============================================================================
#  PARAMETERS
# =============================================================================
WINDOW_SIZE = (1280, 860)
TARGET_FPS = 60
MSAA_SAMPLES = 4
ROTATION_SPEED_DEG = 22.0       # degrees per second (adjust live with LEFT / RIGHT)
START_WITH_TAG = True           # TAB adds / removes the tag at any time
START_YAW_DEG = 35.0            # elegant three-quarter view at start
CAMERA_ELEVATION_DEG = 14.0
CAMERA_FOV_DEG = 30.0
FILL_FRACTION = 0.70            # bouquet height as a fraction of the window
FILL_FRACTION_W = 0.82          # max bouquet width as a fraction (narrow windows)
MIN_WINDOW = (480, 360)
SHADOW_MAP_SIZE = 2048
STUD_SIDES = 8                  # octagonal "pixel" studs (keep low for voxel look)

# The tag starts with this text; press ENTER in the window to write your own.
TAG_DEFAULT_TEXT = "ENTER A SENTENCE"
TAG_PIXEL = 0.30                # size of one tag pixel (bouquet voxel = 1.0)
TAG_MAX_WIDTH = 15.0            # long lines shrink their pixels to keep the tag tiny
TAG_MAX_CHARS = 40              # longest message
TAG_LINE_CHARS = 16             # longer messages wrap onto up to 3 lines
TAG_MAX_LINES = 3

UI_HIDE_AFTER = 3.0             # control bar fades out after this many idle seconds

RANDOM_SEED = 7

# -----------------------------------------------------------------------------
#  palette  (name: (sRGB colour, studs on exposed tops?))
# -----------------------------------------------------------------------------
STATIC_PALETTE = {          # shared colours with fixed indices (dynamic ones follow)
    "white": ((250, 248, 240), True),
    "leaf": ((96, 140, 88), True), "leaf_d": ((70, 114, 74), True),
    "leaf_l": ((138, 170, 110), True), "stem": ((84, 126, 76), True),
    "foliage": ((70, 112, 72), True), "foliage2": ((88, 132, 84), True),
    "sepal": ((88, 132, 80), True),
    "cr_ctr": ((212, 196, 120), True), "cr_stam": ((168, 150, 80), True),
    "daisy_ctr": ((246, 190, 40), True), "daisy_ring": ((206, 138, 28), True),
    "tag_plate": ((248, 242, 230), False), "tag_border": ((226, 176, 180), False),
    "tag_text": ((150, 40, 76), False), "tag_gold": ((212, 172, 96), False),
    "tag_string": ((236, 226, 204), False),
}


class Palette:
    """Palette indices for one build: static colours first, design colours after."""

    def __init__(self):
        self.entries, self.index = [], {}
        for n, (c, st) in STATIC_PALETTE.items():
            self.add(n, c, st)

    def add(self, name, rgb, studs=True):
        if name not in self.index:
            if len(self.entries) >= 255:
                raise ValueError("too many colours")
            self.entries.append((tuple(int(v) for v in rgb), studs))
            self.index[name] = len(self.entries)
        return self.index[name]

    def arrays(self):
        lin = np.zeros((len(self.entries) + 1, 3), np.float32)
        stud = np.zeros(len(self.entries) + 1, bool)
        for i, (c, st) in enumerate(self.entries, 1):
            lin[i] = (np.array(c, np.float32) / 255.0) ** 2.2
            stud[i] = st
        return lin, stud


STATIC = Palette()
PAL_INDEX = STATIC.index                   # replaced during each bouquet build

# 5-row pixel font ('#' = raised pixel)
PIXEL_FONT = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"], "J": ["..#", "..#", "..#", "#.#", ".#."],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."], "P": ["##.", "#.#", "##.", "#..", "#.."],
    "Q": [".#.", "#.#", "#.#", "##.", ".##"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "V": ["#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#.#", "#.#", ".#.", "#.#", "#.#"], "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
    "Z": ["###", "..#", ".#.", "#..", "###"], " ": ["..", "..", "..", "..", ".."],
    "0": ["###", "#.#", "#.#", "#.#", "###"], "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["##.", "..#", ".#.", "#..", "###"], "3": ["##.", "..#", ".#.", "..#", "##."],
    "4": ["#.#", "#.#", "###", "..#", "..#"], "5": ["###", "#..", "##.", "..#", "##."],
    "6": [".##", "#..", "###", "#.#", "###"], "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"], "9": ["###", "#.#", "###", "..#", "##."],
    "-": ["...", "...", "###", "...", "..."], ".": [".", ".", ".", ".", "#"],
    "!": ["#", "#", "#", ".", "#"], "'": ["#", "#", ".", ".", "."],
    ",": ["..", "..", "..", ".#", "#."], "&": [".#.", "#.#", ".#.", "#.#", ".##"],
    "+": ["...", ".#.", "###", ".#.", "..."], "?": ["##.", "..#", ".#.", "...", ".#."],
    "*": [".#.#.", "#####", "#####", ".###.", "..#.."],         # heart
}


def clean_name(text):
    """Upper-case, keep only characters the pixel font can draw."""
    out = "".join(ch for ch in str(text).upper() if ch in PIXEL_FONT)
    out = " ".join(out.split())                     # collapse spaces
    return out[:TAG_MAX_CHARS]


def wrap_text(text):
    """Split a message into at most TAG_MAX_LINES lines of TAG_LINE_CHARS."""
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        while len(w) > TAG_LINE_CHARS:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(w[:TAG_LINE_CHARS])
            w = w[TAG_LINE_CHARS:]
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= TAG_LINE_CHARS:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur or not lines:
        lines.append(cur)
    return lines[:TAG_MAX_LINES]


# =============================================================================
#  small math helpers
# =============================================================================
def unit(v):
    v = np.asarray(v, np.float64)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float64)


def frame_from_up(up, hint=(0.0, 0.0, 1.0)):
    """Orthonormal frame (columns = local u, v, w) with local v = `up`."""
    v = unit(up)
    h = np.asarray(hint, np.float64)
    if abs(np.dot(h, v)) > 0.95:
        h = np.array([1.0, 0, 0])
    u = unit(np.cross(v, h))
    w = np.cross(u, v)
    return np.column_stack([u, v, w])


def dir_from_angles(polar_deg, az_deg):
    p, a = math.radians(polar_deg), math.radians(az_deg)
    return np.array([math.sin(p) * math.cos(a), math.cos(p), math.sin(p) * math.sin(a)])


def perspective(fovy, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy) / 2)
    m = np.zeros((4, 4), np.float64)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l)
    m[1, 1] = 2 / (t - b)
    m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l)
    m[1, 3] = -(t + b) / (t - b)
    m[2, 3] = -(f + n) / (f - n)
    return m


def look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, np.float64)
    f = unit(np.asarray(target) - eye)
    s = unit(np.cross(f, up))
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m


def mat_bytes(m):
    return np.ascontiguousarray(m.T, dtype="f4").tobytes()


# =============================================================================
#  VOXEL GRID
# =============================================================================
class VoxelGrid:
    """Dense grid of palette indices (0 = empty). Components are 'painted' by
    evaluating an implicit shape in their own (rotated) local frame at every
    voxel centre - so everything lands on one global block grid with crisp,
    stepped edges."""

    def __init__(self, lo, hi, scale=1.0, origin=(0.0, 0.0, 0.0)):
        self.lo = np.array(lo, np.int64)
        self.hi = np.array(hi, np.int64)
        self.scale = scale
        self.origin = np.array(origin, np.float64)
        self.data = np.zeros(tuple(self.hi - self.lo), np.uint8)

    def paint_world(self, lo, hi, fn, only_empty=False):
        """Paint with fn(x, y, z) evaluated in absolute coordinates over a box."""
        lo = np.asarray(lo, np.float64)
        hi = np.asarray(hi, np.float64)
        c = (lo + hi) / 2
        r = float(np.max(hi - lo) / 2)
        self.paint(c, np.eye(3), r,
                   lambda u, v, w: fn(u + c[0], v + c[1], w + c[2]), only_empty)

    def paint(self, center, R, radius, fn, only_empty=False):
        """fn(u, v, w) -> palette index array (0 = keep). R columns = local axes."""
        c = np.asarray(center, np.float64)
        lo = np.maximum(np.floor(c - radius).astype(np.int64), self.lo)
        hi = np.minimum(np.ceil(c + radius).astype(np.int64) + 1, self.hi)
        if np.any(hi <= lo):
            return
        ax = [np.arange(lo[i], hi[i]) + 0.5 for i in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        P = np.stack([X - c[0], Y - c[1], Z - c[2]], -1)
        L = P @ np.asarray(R, np.float64)
        col = fn(L[..., 0], L[..., 1], L[..., 2])
        sl = tuple(slice(lo[i] - self.lo[i], hi[i] - self.lo[i]) for i in range(3))
        dst = self.data[sl]
        m = col > 0
        if only_empty:
            m &= dst == 0
        dst[m] = col[m]

    def set_points(self, pts, color):
        pts = np.floor(np.asarray(pts)).astype(np.int64) - self.lo
        ok = np.all((pts >= 0) & (pts < self.data.shape), axis=1)
        pts = pts[ok]
        self.data[pts[:, 0], pts[:, 1], pts[:, 2]] = PAL_INDEX[color]


def pick(cond_list, default=0):
    """np.select helper returning uint8 palette indices."""
    conds = [c for c, _ in cond_list]
    vals = [PAL_INDEX[n] if isinstance(n, str) else n for _, n in cond_list]
    return np.select(conds, vals, default).astype(np.uint8)


# =============================================================================
#  DESIGN OPTIONS  (what the Design panel lets you choose)
# =============================================================================
FLOWER_COLORS = {                      # base sRGB colour of each flower colour
    "Pink": (236, 128, 166), "Blush": (244, 186, 186), "Dusty pink": (212, 128, 140),
    "Red": (200, 28, 48), "Deep rose": (160, 36, 76), "Peach": (250, 166, 124),
    "Yellow": (250, 204, 70), "Ivory": (246, 236, 212), "White": (250, 250, 246),
    "Lilac": (190, 154, 226), "Purple": (124, 70, 178),
}
MIXED = "Mixed pinks"
MIXED_SET = ["Dusty pink", "Blush", "Deep rose"]
FLOWER_SWATCHES = [MIXED] + list(FLOWER_COLORS)

FLOWER_KINDS = {                       # kind: default colour, relative size
    "Roses": ("Mixed pinks", 1.00), "Blossoms": ("Ivory", 0.95),
    "Tulips": ("Pink", 0.92), "Daisies": ("White", 0.92), "Lavender": ("Lilac", 0.9),
}
SIZES = {"Small": 13.0, "Medium": 18.0, "Large": 24.0, "Huge": 30.0}
WRAP_STYLES = ["None", "Paper", "Cone", "Ruffle"]
WRAP_TEXTURES = ["Plain", "Two-tone", "Stripes", "Dots", "Speckle"]
WRAP_COLORS = {
    "Cream": (238, 226, 206), "Blush": (232, 190, 190), "Dusty pink": (206, 150, 160),
    "Kraft": (190, 148, 106), "White": (246, 245, 241), "Black": (44, 40, 46),
    "Sage": (150, 176, 148), "Lilac": (192, 172, 216), "Navy": (42, 56, 98),
    "Burgundy": (122, 30, 52),
}
BOW_STYLES = ["None", "Band", "Bow", "Grand"]
BOW_COLORS = {
    "Rose": (174, 62, 92), "Red": (198, 30, 50), "Pink": (236, 140, 172),
    "Ivory": (246, 238, 222), "Gold": (212, 172, 96), "Black": (38, 34, 40),
    "Sage": (128, 160, 124), "Lilac": (170, 140, 212), "Navy": (40, 56, 102),
}

DEFAULT_DESIGN = {
    "kinds": ["Roses", "Blossoms"],
    "colors": {k: v[0] for k, v in FLOWER_KINDS.items()},
    "babys_breath": True,
    "intensity": 0.5,
    "size": "Large",
    "wrap_style": "Paper", "wrap_texture": "Two-tone", "wrap_color": "Blush",
    "bow_style": "Bow", "bow_color": "Rose",
}


def _preset(**kw):
    d = {**DEFAULT_DESIGN, "colors": {k: v[0] for k, v in FLOWER_KINDS.items()}}
    cols = kw.pop("colors", {})
    d.update(kw)
    d["colors"].update(cols)
    return d


PRESETS = {
    "Classic Romance": _preset(),
    "Red Passion": _preset(kinds=["Roses"], colors={"Roses": "Red"}, intensity=0.6,
                           wrap_style="Paper", wrap_texture="Plain", wrap_color="Black",
                           bow_style="Grand", bow_color="Red"),
    "Sunshine": _preset(kinds=["Daisies", "Tulips"], colors={"Tulips": "Yellow"},
                        babys_breath=False, intensity=0.55, size="Medium", wrap_style="Cone",
                        wrap_texture="Speckle", wrap_color="Kraft", bow_color="Gold"),
    "Lavender Dream": _preset(kinds=["Roses", "Lavender", "Blossoms"],
                              colors={"Roses": "Lilac", "Lavender": "Purple",
                                      "Blossoms": "White"},
                              wrap_style="Ruffle", wrap_texture="Plain", wrap_color="Lilac",
                              bow_color="Ivory"),
    "Spring Garden": _preset(kinds=["Tulips", "Daisies", "Blossoms"],
                             colors={"Tulips": "Pink", "Blossoms": "Yellow"},
                             babys_breath=False, intensity=0.6, size="Medium",
                             wrap_style="None", bow_style="Band", bow_color="Pink"),
    "Peach Blush": _preset(kinds=["Roses", "Blossoms"],
                           colors={"Roses": "Peach", "Blossoms": "Blush"}, intensity=0.45,
                           wrap_texture="Stripes", wrap_color="Cream", bow_color="Gold"),
    "Midnight": _preset(kinds=["Roses", "Lavender"],
                        colors={"Roses": "Deep rose", "Lavender": "Purple"}, intensity=0.7,
                        wrap_style="Cone", wrap_texture="Plain", wrap_color="Navy",
                        bow_style="Grand", bow_color="Ivory"),
    "Bridal White": _preset(kinds=["Roses", "Blossoms"],
                            colors={"Roses": "White", "Blossoms": "Ivory"}, intensity=0.4,
                            size="Huge", wrap_style="Ruffle", wrap_texture="Plain",
                            wrap_color="White", bow_color="Ivory"),
}


def preset_icon(D):
    """A little pixel-art bouquet drawn from a design's own flowers and colours.
    Returns (rows, colour map) for UI.pix()."""
    Wd, Ht = 16, 19
    grid = [[None] * Wd for _ in range(Ht)]
    inten = D["intensity"]
    green, green2 = (78, 134, 74), (122, 168, 98)

    def put(x, y, c):
        if 0 <= x < Wd and 0 <= y < Ht and c is not None:
            grid[y][x] = c
    # greenery dome
    for y in range(0, 10):
        for x in range(Wd):
            if (x - 7.5) ** 2 / 7.6 ** 2 + (y - 5.2) ** 2 / 5.2 ** 2 < 1:
                put(x, y, green if (x + y) % 3 else green2)
    # flower blobs
    blobs = [(7, 1), (3, 3), (11, 3), (7, 4), (1, 6), (5, 6), (10, 6), (14, 6), (3, 8),
             (8, 8), (12, 8)]
    kinds = D["kinds"] or ["Roses"]
    for i, (bx, by) in enumerate(blobs):
        kind = kinds[i % len(kinds)]
        cname = D["colors"].get(kind, FLOWER_KINDS[kind][0])
        if cname == MIXED:
            cname = MIXED_SET[i % 3]
        core, c_in, mid, out, tip = color_ramp(FLOWER_COLORS[cname], inten)
        if kind == "Lavender":
            for dy in (-1, 0, 1):
                put(bx, by + dy, mid if dy else c_in)
            put(bx, by - 2, tip)
            continue
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
            corner = dx != 0 and dy != 0
            if corner and kind in ("Daisies", "Tulips"):
                if kind == "Tulips" and dy < 0:
                    put(bx + dx, by + dy, out)
                continue
            put(bx + dx, by + dy, tip if (dx, dy) == (-1, -1) else (out if corner else mid))
        centre = {"Daisies": (246, 196, 48), "Blossoms": (212, 196, 120)}.get(kind, core)
        put(bx, by, centre)
    # wrapping or bare stems
    style = D["wrap_style"]
    wc = WRAP_COLORS.get(D["wrap_color"], WRAP_COLORS["Cream"])
    alt = _mix(wc, (255, 255, 255), 0.55) if sum(wc) < 400 else _mix(wc, (70, 40, 50), 0.35)
    if style == "None":
        for y in range(9, 18):
            hw = max(1, int(round(5.5 - (y - 9) * 0.55)))
            for x in range(8 - hw, 8 + hw):
                put(x, y, green if (x + y) % 2 else green2)
    else:
        for y in range(8, 17):
            hw = 7.6 - (y - 8) * 0.72
            for x in range(Wd):
                if abs(x - 7.5) <= hw:
                    tx = D["wrap_texture"]
                    pat = (tx == "Stripes" and x % 2 == 0) or \
                          (tx == "Dots" and (x + 2 * y) % 4 == 0) or \
                          (tx == "Speckle" and (x * 7 + y * 13) % 9 == 0) or \
                          (tx == "Two-tone" and y < 10)
                    put(x, y, alt if pat else wc)
        if style == "Paper":
            for x in (1, 5, 10, 14):
                put(x, 7, wc)
                put(x, 6, wc)
        elif style == "Ruffle":
            for x in range(0, Wd, 2):
                put(x, 7, wc)
        elif style == "Cone":
            for x in range(11, Wd):
                put(x, 6, wc)
                put(x, 7, wc)
        put(7, 17, green)
        put(8, 17, green)
    put(7, 18, green)
    put(8, 18, green2)
    # ribbon and bow
    bs = D["bow_style"]
    if bs != "None":
        bc = BOW_COLORS.get(D["bow_color"], BOW_COLORS["Rose"])
        dk = tuple(int(v * 0.75) for v in bc)
        ry = 13
        for x in range(Wd):
            if grid[ry][x] is not None:
                put(x, ry, bc)
        if bs in ("Bow", "Grand"):
            loop = 3 if bs == "Bow" else 4
            for dx in range(1, loop + 1):
                put(7 - dx, ry - 1, bc)
                put(8 + dx, ry - 1, bc)
                put(7 - dx, ry + 1, dk)
                put(8 + dx, ry + 1, dk)
            put(7 - loop - 1, ry, bc)
            put(8 + loop + 1, ry, bc)
        put(6, ry + 2, bc)
        put(9, ry + 2, bc)
        put(5, ry + 3, bc)
        put(10, ry + 3, bc)
    # convert to rows + colour map
    cmap, rows, keys = {}, [], "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    for row in grid:
        line = ""
        for c in row:
            if c is None:
                line += "."
                continue
            c = tuple(int(v) for v in c)
            if c not in cmap:
                cmap[c] = keys[len(cmap) % len(keys)]
            line += cmap[c]
        rows.append(line)
    return rows, {v: k for k, v in cmap.items()}


def copy_design(d):
    return {**d, "kinds": list(d["kinds"]), "colors": dict(d["colors"])}


def random_design(rng=None):
    import random as _r
    r = rng or _r.Random()
    kinds = r.sample(list(FLOWER_KINDS), r.choice([1, 2, 2, 3, 3]))
    if r.random() < 0.6 and "Roses" not in kinds:
        kinds[0] = "Roses"
    colors = {k: r.choice(FLOWER_SWATCHES) for k in FLOWER_KINDS}
    return {"kinds": kinds, "colors": colors, "babys_breath": r.random() < 0.7,
            "intensity": round(r.uniform(0.3, 0.8), 2), "size": r.choice(list(SIZES)),
            "wrap_style": r.choice(WRAP_STYLES[1:] + ["Paper"]),
            "wrap_texture": r.choice(WRAP_TEXTURES), "wrap_color": r.choice(list(WRAP_COLORS)),
            "bow_style": r.choice(BOW_STYLES[1:]), "bow_color": r.choice(list(BOW_COLORS))}


# -----------------------------------------------------------------------------
#  colour ramps
# -----------------------------------------------------------------------------
def _mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def color_ramp(base, intensity):
    """5 tones (core, inner, mid, outer, tip) from one base colour.
    intensity 0 = soft pastel, 0.5 = natural, 1 = vivid."""
    import colorsys
    r, g, b = (c / 255.0 for c in base)
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = min(1.0, s * (0.35 + 1.3 * intensity))
    pale = s < 0.15 and v > 0.85
    v_mid = min(1.0, v * (1.06 - 0.12 * intensity) if not pale else v)
    mid = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, s, v_mid))
    depth = 0.86 if pale else 0.60 - 0.12 * (intensity - 0.5)
    core = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, min(1, s * 1.15), v_mid * depth))
    inner = _mix(core, mid, 0.55)
    outer = _mix(mid, (255, 255, 255), 0.13)
    tip = _mix(mid, (255, 255, 255), 0.30 if not pale else 0.5)
    if pale:
        core = _mix(mid, (214, 198, 150), 0.45)
        inner = _mix(mid, (226, 214, 178), 0.35)
    return [core, inner, mid, outer, tip]


# =============================================================================
#  BOUQUET COMPONENTS  (each is a shape rule: "is this cell inside me?")
# =============================================================================
def rose_fn(s, colors, twist):
    """LEGO rose: a centre bud + four rings of stepped, flaring petals with a
    voxel gap between neighbouring petals, a scalloped (stepped) rim and a
    five-pointed green sepal star underneath."""
    core, c_in, c_mid, c_out, c_tip = colors
    #          a     b     curl  v0    top   n  colour  tip-colour
    layers = [(2.1, 0.18, 0.00, 0.0, 4.6, 3, c_in, c_mid),
              (3.1, 0.30, 0.02, -0.4, 4.1, 4, c_mid, c_out),
              (4.1, 0.44, 0.05, -1.0, 3.3, 5, c_out, c_tip),
              (5.1, 0.62, 0.09, -1.8, 2.1, 5, c_out, c_tip)]

    def fn(u, v, w):
        r = np.sqrt(u * u + w * w)
        th = np.arctan2(w, u)
        out = np.zeros(u.shape, np.uint8)
        vs = v / s
        star = 2.0 + 4.6 * np.clip(np.cos(5 * (th + twist)), 0, 1) ** 3
        sep = (vs > -2.7) & (vs < -1.7) & (r < star * s)
        rec = (vs > -3.6) & (vs <= -1.7) & (r < 2.2 * s)
        out[sep | rec] = PAL_INDEX["sepal"]
        spiral_r = (1.0 + 0.55 * ((th + twist) % (2 * np.pi)) / (2 * np.pi)) * s
        cen = ((r < 1.0 * s) & (vs > -1.7) & (vs < 4.4)) | \
              ((np.abs(r - spiral_r) < 0.6) & (vs > -1.7) & (vs < 5.0))
        out[cen] = PAL_INDEX[core]
        for li, (a, b, curl, v0, top, n, col, tipc) in enumerate(layers):
            h = np.clip(vs - v0, 0, None)
            R = (a + b * h + curl * h * h) * s
            shell = np.abs(r - R) < 0.62
            seg = 2 * np.pi / n
            ph = ((th + twist * (li + 1) * 1.7) % seg) / seg
            ptop = top - 1.6 * (2 * ph - 1) ** 2
            gapw = 0.55 / np.maximum(R, 0.5) / seg
            in_gap = (np.minimum(ph, 1 - ph) < gapw) & (vs > v0 + 1.2)
            m = shell & (vs >= v0 - 0.2) & (vs <= ptop) & ~in_gap
            tip = m & (vs > ptop - 0.9)
            out[m & (out == 0)] = PAL_INDEX[col]
            out[tip & (out == PAL_INDEX[col])] = PAL_INDEX[tipc]
        return out
    return fn, 9.0 * s


def blossom_fn(s, colors, twist):
    """Blossom: two rings of broad cupped petals around a studded centre."""
    petal, petal2 = colors[2], colors[4]

    def fn(u, v, w):
        r = np.sqrt(u * u + w * w)
        th = np.arctan2(w, u)
        out = np.zeros(u.shape, np.uint8)
        for (n, rmax, rmid, half, cup, lift, col, off) in (
                (6, 6.4, 3.5, 2.5, 0.075, 0.0, petal, 0.0),
                (5, 4.2, 2.4, 1.8, 0.16, 0.8, petal2, 0.6)):
            seg = 2 * np.pi / n
            d = ((th + twist + off) % seg) - seg / 2
            perp = r * np.abs(np.sin(d))
            along = r * np.cos(d)
            ell = 1 - ((along - rmid * s) / ((rmax - 0.5) * s / 2 + 0.6)) ** 2
            hw = half * s * np.sqrt(np.clip(ell, 0, 1))
            surf = lift * s + cup * r * r / s
            m = (perp < hw) & (np.abs(v - surf) < 0.62) & (along > 0)
            out[m] = PAL_INDEX[col]
        ctr = (r < 1.7 * s) & (v > -0.3) & (v < 1.9 * s)
        stam = (r >= 1.7 * s) & (r < 2.4 * s) & (v > 0.4) & (v < 1.6 * s)
        out[stam] = PAL_INDEX["cr_stam"]
        out[ctr] = PAL_INDEX["cr_ctr"]
        rec = (v < 0) & (v > -1.8) & (r < 1.7 * s)
        out[rec & (out == 0)] = PAL_INDEX["sepal"]
        return out
    return fn, 8.0 * s


def tulip_fn(s, colors, twist):
    """Tulip: a deep cup of 3 outer + 3 inner pointed petals."""
    core, c_in, c_mid, c_out, c_tip = colors
    H = 7.6 * s

    def fn(u, v, w):
        r = np.sqrt(u * u + w * w)
        th = np.arctan2(w, u)
        out = np.zeros(u.shape, np.uint8)
        t = np.clip(v / H, 0, 1)
        prof = (1.5 + 2.3 * np.sin(np.minimum(t * 1.25, 1.0) * np.pi * 0.62)) * s
        for li, (rad_off, top_off, ang, col) in enumerate(((0.0, 0.0, 0.0, c_mid),
                                                           (-1.0, -0.9, np.pi / 3, c_in))):
            R = prof + rad_off
            seg = 2 * np.pi / 3
            ph = ((th + twist + ang) % seg) / seg
            top = H + top_off * s - 2.6 * s * (2 * ph - 1) ** 2
            m = (np.abs(r - R) < 0.62) & (v >= 0) & (v <= top)
            out[m & (out == 0)] = PAL_INDEX[col]
            tip = m & (v > top - 1.1)
            out[tip & (out == PAL_INDEX[col])] = PAL_INDEX[c_out if li == 0 else c_mid]
        base = (v >= -0.6) & (v < 1.0) & (r < prof)
        out[base & (out == 0)] = PAL_INDEX[core]
        out[(v > 0.3) & (v < 2.4 * s) & (r < 0.9 * s)] = PAL_INDEX["cr_stam"]
        out[(v < -0.4) & (v > -2.6) & (r < 1.1)] = PAL_INDEX["stem"]
        return out
    return fn, 8.5 * s


def daisy_fn(s, colors, twist):
    """Daisy: many slim flat petals around a raised golden centre."""
    petal, tip = colors[3], colors[4]

    def fn(u, v, w):
        r = np.sqrt(u * u + w * w)
        th = np.arctan2(w, u)
        out = np.zeros(u.shape, np.uint8)
        n = 14
        seg = 2 * np.pi / n
        d = ((th + twist) % seg) - seg / 2
        perp = r * np.abs(np.sin(d))
        surf = 0.035 * r * r / s
        m = (perp < 0.85 * s) & (r > 1.6 * s) & (r < 6.3 * s) & (np.abs(v - surf) < 0.6)
        out[m] = PAL_INDEX[petal]
        out[m & (r > 5.0 * s)] = PAL_INDEX[tip]
        ctr = (r < 1.9 * s) & (v > -0.3) & (v < (1.5 - 0.25 * (r / s) ** 2 / 3.6) * s + 0.4)
        out[ctr] = PAL_INDEX["daisy_ctr"]
        out[ctr & (r > 1.2 * s)] = PAL_INDEX["daisy_ring"]
        out[(v < -0.3) & (v > -1.6) & (r < 1.5 * s) & (out == 0)] = PAL_INDEX["sepal"]
        return out
    return fn, 7.5 * s


def lavender_fn(s, colors, twist):
    """Lavender: a little cluster of three tall spikes of stacked bud rings."""
    c_in, c_mid, c_tip = colors[1], colors[2], colors[4]
    spikes = [(0.0, 0.0, 11.0), (2.3, 0.0, 9.0), (-1.2, 2.0, 9.8)]
    ca, sa = math.cos(twist), math.sin(twist)

    def fn(u, v, w):
        out = np.zeros(u.shape, np.uint8)
        for (ox, oz, hgt) in spikes:
            px, pz = (ox * ca - oz * sa) * s, (ox * sa + oz * ca) * s
            lean = np.clip(v, 0, None) / (hgt * s) * 0.9
            du = u - px * (1 + lean)
            dw = w - pz * (1 + lean)
            r = np.sqrt(du * du + dw * dw)
            th = np.arctan2(dw, du)
            H = hgt * s
            t = np.clip(v / H, 0, 1)
            rad = (1.35 - 0.7 * t) * s
            whorl = (np.floor(v / 1.0) % 2 == 0)
            bump = 0.4 * np.clip(np.cos(4 * th + v * 1.3), 0, 1)
            m = (v >= 2.0) & (v <= H) & (r < rad + bump * whorl)
            out[m] = np.where(whorl[m], PAL_INDEX[c_mid], PAL_INDEX[c_in])
            out[m & (v > H - 1.6)] = PAL_INDEX[c_tip]
            out[(v < 2.0) & (v > -3.0) & (r < 0.75) & (out == 0)] = PAL_INDEX["stem"]
        return out
    return fn, 13.0 * s


FLOWER_FNS = {"Roses": rose_fn, "Blossoms": blossom_fn, "Tulips": tulip_fn,
              "Daisies": daisy_fn, "Lavender": lavender_fn}


def bud_fn(s, colors):
    def fn(u, v, w):
        r = np.sqrt(u * u + w * w)
        th = np.arctan2(w, u)
        out = np.zeros(u.shape, np.uint8)
        body = (r / (2.3 * s)) ** 2 + ((v - 2.8 * s) / (3.6 * s)) ** 2 < 1
        out[body] = PAL_INDEX[colors[2]]
        out[body & (v > 4.6 * s)] = PAL_INDEX[colors[3]]
        spiral = body & (np.abs(((th * 2 + v * 0.7) % 3.0) - 1.5) < 0.25)
        out[spiral] = PAL_INDEX[colors[1]]
        sep = (v > -0.6) & (v < 1.6 * s) & \
              (r < (1.6 + 1.6 * np.clip(np.cos(3 * th), 0, 1) ** 2) * s) & \
              (r > (1.6 + 1.6 * np.clip(np.cos(3 * th), 0, 1) ** 2) * s - 1.25)
        out[sep] = PAL_INDEX["sepal"]
        out[(v > -2.5) & (v <= 0) & (r < 1.1)] = PAL_INDEX["stem"]
        return out
    return fn, 7.0 * s


def leaf_fn(length, width, curl):
    """Stepped LEGO leaf (u = length, v = normal, w = side) with a midrib."""
    def fn(u, v, w):
        out = np.zeros(u.shape, np.uint8)
        t = np.clip(u / length, 0, 1)
        hw = width * np.sin(np.pi * t) ** 0.75
        vc = curl * t * t * length
        m = (u > 0) & (u < length) & (np.abs(w) < hw) & (np.abs(v - vc) < 0.62)
        out[m] = PAL_INDEX["leaf"]
        out[m & (np.abs(w) > hw - 1.0) & (np.abs(w) > 1.0)] = PAL_INDEX["leaf_l"]
        out[m & (np.abs(w) < 0.65)] = PAL_INDEX["leaf_d"]
        return out
    return fn, length + 2


def capsule_fn(a, b, radius, color):
    a = np.asarray(a, np.float64)
    b = np.asarray(b, np.float64)
    d = b - a
    L2 = max(float(d @ d), 1e-9)

    def fn(x, y, z):          # identity frame centred at a
        t = np.clip((x * d[0] + y * d[1] + z * d[2]) / L2, 0, 1)
        px, py, pz = x - t * d[0], y - t * d[1], z - t * d[2]
        m = px * px + py * py + pz * pz < radius * radius
        return np.where(m, PAL_INDEX[color], 0).astype(np.uint8)
    return fn, math.sqrt(L2) + radius + 1


# -----------------------------------------------------------------------------
#  layout of one bouquet size  (all dimensions scale with the dome radius R)
# -----------------------------------------------------------------------------
class Layout:
    def __init__(self, R, wrap_style):
        self.R = R
        self.y0 = 6.0
        self.y1 = self.y0 + 13.0 + 0.75 * R          # top of the wrapping
        H = self.y1 - self.y0
        self.a = 0.34 * min(1.0, 31.0 / H) * (H / 31.0) ** 0.5
        self.b = max(0.0, (0.83 * R - 3.0 - self.a * H) / (H * H))
        self.C = np.array([0.0, self.y1 + 0.5 * R, 0.0])   # dome centre
        self.gather = np.array([0.0, self.y0 + 0.45 * H, 0.0])
        self.rib_y = self.y0 + 0.23 * H
        self.wrap_style = wrap_style
        self.band_extra = {"None": None, "Paper": 3.1, "Cone": 1.7, "Ruffle": 2.2}[wrap_style]

    def wrap_r(self, y):
        t = np.clip(np.asarray(y, np.float64) - self.y0, 0, None)
        return 3.0 + t * self.a + self.b * t * t

    def band_r(self, y):
        if self.band_extra is None:                        # tied around bare stems
            return 2.6 + 0.0 * np.asarray(y, np.float64)
        return self.wrap_r(y) + self.band_extra

    def knot(self):
        ky = self.rib_y + 1.5
        return np.array([0.0, ky, float(self.band_r(ky)) + 1.0])


def wrap_pattern(texture, th, y, rho, layer, x, z):
    """True where the secondary (pattern) colour is used."""
    if texture == "Stripes":
        return (np.floor((th + np.pi) / (2 * np.pi) * 26) % 2) == 0
    if texture == "Dots":
        uu = (th * rho) % 4.0 - 2.0
        vv = y % 4.0 - 2.0
        uu2 = ((th * rho + 2.0) % 4.0) - 2.0
        row = (np.floor(y / 4.0) % 2) == 0
        return np.where(row, uu * uu + vv * vv < 1.6, uu2 * uu2 + vv * vv < 1.6)
    if texture == "Speckle":
        hsh = (np.floor(x) * 73856093 + np.floor(y) * 19349663 + np.floor(z) * 83492791)
        return (np.abs(hsh) % 100) < 13
    if texture == "Two-tone":
        return np.full(np.shape(th), layer % 2 == 1)
    return np.zeros(np.shape(th), bool)


def wrapper_fn(L, texture):
    """Paper: six overlapping pleated sheets with pointed tips (layered).
    Cone: one smooth sheet with a slanted rim and a folded cuff.
    Ruffle: two ruffled, flaring layers with wavy edges."""
    style = L.wrap_style
    main, alt, lining = PAL_INDEX["wr_main"], PAL_INDEX["wr_alt"], PAL_INDEX["wr_lining"]

    def colour(m, th, y, rho, layer, x, z, out):
        pat = wrap_pattern(texture, th, y, rho, layer, x, z)
        out[m] = np.where(pat[m], alt, main)

    def fn(x, y, z):
        out = np.zeros(x.shape, np.uint8)
        if style == "None":
            return out
        rho = np.sqrt(x * x + z * z)
        th = np.arctan2(z, x)
        rb = L.wrap_r(y)
        if style == "Paper":
            lin = (np.abs(rho - rb) < 0.7) & (y > L.y0) & (y < L.y1 + 2)
            out[lin] = lining
            n = 6 if L.R < 27 else 7
            hw = math.radians(54 * 6 / n)
            for i in range(n):
                c = math.radians(15 + i * 360 / n)
                d = np.angle(np.exp(1j * (th - c)))
                k = np.clip(1 - np.abs(d) / hw, 0, 1)
                layer = 0.9 if i % 2 else 1.7
                fold = 0.45 * k + 0.25 * np.abs(np.sin(d * 3.0))
                R = rb + layer + fold
                top = L.y1 - 1 + (5 + 0.13 * L.R) * k ** 1.3 + (1.5 if i % 2 else 0)
                m = (k > 0) & (np.abs(rho - R) < 0.72) & (y > L.y0) & (y < top)
                colour(m, th, y, rho, i, x, z, out)
        elif style == "Cone":
            front = np.sin(th)                       # +1 at the front (+z)
            top = L.y1 + 2.5 - 5.0 * front
            lin = (np.abs(rho - rb) < 0.7) & (y > L.y0) & (y < top)
            out[lin] = lining
            shell = (np.abs(rho - (rb + 1.1)) < 0.72) & (y > L.y0) & (y < top)
            colour(shell, th, y, rho, 0, x, z, out)
            cuff = shell & (y > top - 3.2)          # folded-over cuff in the 2nd colour
            out[cuff] = alt if texture != "Two-tone" else main
            if texture == "Two-tone":
                out[shell & ~cuff] = alt
            seam = shell & (np.abs(np.angle(np.exp(1j * (th + np.pi / 2)))) < 0.06)
            out[seam] = lining
        elif style == "Ruffle":
            lin = (np.abs(rho - rb) < 0.7) & (y > L.y0) & (y < L.y1)
            out[lin] = lining
            for li, (off, ph, top_add) in enumerate(((2.0, 0.0, 3.0), (0.9, 1.6, 6.0))):
                flare = np.clip(y - (L.y1 - 6), 0, None) * 0.55
                R = rb + off + 0.8 * np.sin(12 * th + ph) + flare
                top = L.y1 + top_add + 1.3 * np.sin(12 * th + ph + 0.7)
                m = (np.abs(rho - R) < 0.75) & (y > L.y0) & (y < top)
                colour(m, th, y, rho, li, x, z, out)
        return out
    return fn


def ribbon_fn(L, style):
    """None, Band (band + knot + short tails), Bow (classic), Grand (big bow)."""
    knot = L.knot()

    def fn(x, y, z):
        out = np.zeros(x.shape, np.uint8)
        if style == "None":
            return out
        main, dark = PAL_INDEX["ribbon"], PAL_INDEX["ribbon_d"]
        rho = np.sqrt(x * x + z * z)
        bh = 4.0 if style != "Grand" else 5.0
        rr = L.band_r(y)
        band = (np.abs(rho - rr) < 0.75) & (y > L.rib_y) & (y < L.rib_y + bh)
        out[band] = main
        kx, ky, kz = knot
        ks = 2.2 if style != "Grand" else 2.8
        kn = (np.abs(x) < ks) & (np.abs(y - ky) < ks) & (np.abs(z - kz) < 1.3)
        out[kn] = dark
        big = {"Band": 0.0, "Bow": 1.0, "Grand": 1.45}[style]
        if big > 0:
            for sd in (-1, 1):
                cx, cy = kx + sd * 6.4 * big, ky + 2.0 * big
                e = ((x - cx) / (6.0 * big)) ** 2 + ((y - cy) / (3.8 * big)) ** 2
                zc = kz - 0.3 - 0.28 * np.abs(x - kx)
                loop = (e > 0.42 if big < 1.2 else e > 0.55) & (e < 1.0) & \
                    (np.abs(z - zc) < 1.4) & (sd * (x - kx) > 1.2)
                out[loop] = main
        tail_len = {"Band": 0.45, "Bow": 1.0, "Grand": 1.25}[style]
        for sd in (-1, 1):
            a = np.array([kx + sd * 1.2, ky - 1.5, kz])
            end_y = ky - 1.5 - (ky - 1.5 - (L.y0 - 1.5)) * tail_len
            b = np.array([kx + sd * (1.2 + 3.8 * tail_len), end_y,
                          float(L.band_r(max(end_y, L.y0))) + 1.4])
            d = b - a
            Ln = np.linalg.norm(d)
            dn = d / Ln
            px, py, pz = x - a[0], y - a[1], z - a[2]
            t = (px * dn[0] + py * dn[1] + pz * dn[2]) / Ln
            perp_xy = np.abs(px * dn[1] - py * dn[0])
            qz = pz - t * Ln * dn[2]
            notch = (t > 0.86) & (perp_xy < (t - 0.86) / 0.14 * 1.6)
            tail = (t > 0) & (t < 1) & (perp_xy < 1.6) & (np.abs(qz) < 0.7) & ~notch
            out[tail] = main
        return out
    return fn, knot


# -----------------------------------------------------------------------------
def dome_slots(R, spacing=12.5):
    """Evenly spaced flower positions on the dome: (polar deg, azimuth deg, ring)."""
    slots = [(0.0, 0.0, 0)]
    step = math.degrees(spacing / R)
    n_rings = max(2, int(math.ceil(96.0 / step - 0.3)))
    for ri in range(1, n_rings + 1):
        p = 96.0 * ri / n_rings
        cnt = max(3, int(round(2 * math.pi * R * math.sin(math.radians(p)) / spacing)))
        off = 0.5 * (ri % 2)
        for j in range(cnt):
            slots.append((p, (j + off) * 360.0 / cnt + ri * 17.0, ri))
    return slots, n_rings


def build_bouquet(design=None):
    """Build the voxel bouquet for a design. Returns (grid, knot, palette)."""
    global PAL_INDEX
    D = copy_design(design or DEFAULT_DESIGN)
    pal = Palette()
    PAL_INDEX = pal.index
    R = SIZES.get(D["size"], 24.0)
    L = Layout(R, D["wrap_style"])
    inten = float(D["intensity"])

    # dynamic colours: flowers, wrapping, ribbon
    def ramp_names(kind, cname):
        names = []
        for t, rgb in zip(("core", "in", "mid", "out", "tip"),
                          color_ramp(FLOWER_COLORS[cname], inten)):
            names.append(f"{kind}:{cname}:{t}")
            pal.add(names[-1], rgb, studs=(t != "tip") and kind in ("Roses", "Tulips"))
        return names
    ramps = {}
    for kind in D["kinds"]:
        cname = D["colors"].get(kind, FLOWER_KINDS[kind][0])
        options = MIXED_SET if cname == MIXED else [cname]
        ramps[kind] = [ramp_names(kind, c) for c in options]
    wc = WRAP_COLORS.get(D["wrap_color"], WRAP_COLORS["Cream"])
    lum = (0.3 * wc[0] + 0.59 * wc[1] + 0.11 * wc[2]) / 255
    if D["wrap_texture"] == "Two-tone":
        alt = _mix(wc, (255, 255, 255), 0.45) if lum < 0.8 else _mix(wc, (120, 80, 90), 0.18)
    else:
        alt = _mix(wc, (255, 255, 255), 0.66) if lum < 0.55 else _mix(wc, (70, 40, 50), 0.42)
    pal.add("wr_main", wc)
    pal.add("wr_alt", alt)
    pal.add("wr_lining", _mix(wc, (60, 40, 50), 0.22))
    bc = BOW_COLORS.get(D["bow_color"], BOW_COLORS["Rose"])
    pal.add("ribbon", bc, studs=False)
    pal.add("ribbon_d", _mix(bc, (20, 10, 15), 0.22), studs=False)

    ext = int(R + 20)
    g = VoxelGrid((-ext, -4, -ext), (ext, int(L.C[1] + R + 16), ext))
    I = np.eye(3)
    rng = np.random.default_rng(RANDOM_SEED)
    C = L.C

    # wrapping
    g.paint_world((-ext, -4, -ext), (ext, L.y1 + 16, ext), wrapper_fn(L, D["wrap_texture"]))

    heads = []
    kinds = D["kinds"] or ["Roses"]
    slots, n_rings = dome_slots(R)
    base_scale = {13.0: 0.86, 18.0: 0.95}.get(R, 1.0)
    for si, (polar, az, ring) in enumerate(slots):
        kind = kinds[0] if si == 0 else kinds[(si + ring) % len(kinds)]
        variants = ramps[kind]
        colors = variants[(si + 2 * ring) % len(variants)]
        size = FLOWER_KINDS[kind][1] * base_scale
        if si == 0:
            size *= 1.15 if kind == "Roses" else 1.05
        elif ring == n_rings:
            size *= 0.84
        axis = dir_from_angles(polar, az)
        depth = {"Roses": 0.0, "Blossoms": 0.5, "Tulips": -1.5, "Daisies": 0.8,
                 "Lavender": -1.0}[kind]
        pos = C + axis * (R + depth - (1.5 if ring == n_rings else 0.0))
        Rm = frame_from_up(axis) @ rot_y(si * 1.3)
        fn, rad = FLOWER_FNS[kind](size, colors, twist=si * 0.9)
        g.paint(pos, Rm, rad, fn)
        heads.append((pos - axis * 3.0 * size, axis))

    # rose buds above the top
    if "Roses" in kinds:
        for i in range(4):
            axis = dir_from_angles(18 + 0.2 * R, 36 + i * 90)
            pos = C + axis * (R + 5.5)
            fn, rad = bud_fn(0.85, ramps["Roses"][i % len(ramps["Roses"])])
            g.paint(pos, frame_from_up(axis), rad, fn)
            heads.append((pos, axis))

    # baby's breath between the rings
    if D["babys_breath"]:
        for ri in range(1, n_rings + 1):
            p = 96.0 * (ri - 0.5) / n_rings
            cnt = max(3, int(round(2 * math.pi * R * math.sin(math.radians(p)) / 16)))
            for j in range(cnt):
                axis = dir_from_angles(p, (j + 0.25) * 360 / cnt + ri * 31)
                base = C + axis * (R + 1.2)
                pts = [base + unit(rng.normal(size=3) + axis * 1.6) * rng.uniform(0.5, 3.0)
                       for _ in range(12)]
                g.set_points(np.array(pts), "white")

    # stems: every flower has its own stem; they gather at the ribbon tie and
    # run down together as a hand-tied bundle (no hidden foam ball any more)
    tie_y = L.rib_y + 2.0
    bottom_y = L.y0 - 5.0
    for i, (pos, axis) in enumerate(heads):
        ang = math.atan2(pos[2], pos[0]) + 0.13 * (i % 3)
        ring = 0.7 + 1.5 * ((i * 0.618) % 1.0)          # spread inside the bundle
        tie = np.array([ring * math.cos(ang), tie_y, ring * math.sin(ang)])
        mid = tie + np.array([0, (pos[1] - tie_y) * 0.35, 0]) + \
            np.array([pos[0], 0, pos[2]]) * 0.18          # gentle curve, not a straight cone
        foot = np.array([tie[0] * 1.35, bottom_y, tie[2] * 1.35])
        for a_, b_ in ((pos, mid), (mid, tie), (tie, foot)):
            fn, rad = capsule_fn((0, 0, 0), b_ - a_, 0.62, "stem")
            g.paint(a_, I, rad, fn, only_empty=True)
    # leaves tucked between the flowers (fill the gaps with greenery)
    for ri in range(1, n_rings + 1):
        p = 96.0 * (ri - 0.5) / n_rings
        cnt = max(3, int(round(2 * math.pi * R * math.sin(math.radians(p)) / 13)))
        for j in range(cnt):
            az_d = (j + 0.5) * 360 / cnt + ri * 23
            axis = dir_from_angles(p, az_d)
            az = math.radians(az_d)
            side = np.array([-math.sin(az), 0, math.cos(az)])
            u = unit(axis * 0.8 + np.array([0, 0.45, 0]))
            nrm = unit(np.cross(side, u))
            if nrm[1] < 0:
                nrm = -nrm
            fn, rad = leaf_fn(8.5, 2.6, -0.2)
            g.paint(C + axis * (R - 4.5), np.column_stack([u, nrm, side]), rad, fn,
                    only_empty=True)

    # leaves: a collar under the flowers + a few between them
    n_collar = max(8, int(round(12 * R / 24)))
    for k in range(n_collar):
        az = math.radians(k * 360 / n_collar + 8)
        out = np.array([math.cos(az), 0, math.sin(az)])
        side = np.array([-math.sin(az), 0, math.cos(az)])
        u = unit(out * 0.92 + np.array([0, 0.30, 0]))
        nrm = unit(np.cross(side, u))
        if nrm[1] < 0:
            nrm = -nrm
        Rm = np.column_stack([u, nrm, side])
        base = np.array([0, L.y1 + 5, 0]) + out * (0.62 * R)
        fn, rad = leaf_fn((13 if k % 2 else 11) * min(1.0, R / 20), 3.7, -0.22)
        g.paint(base, Rm, rad, fn, only_empty=True)
    for k in range(max(4, int(R / 3))):
        az_d = k * 360 / max(4, int(R / 3)) + 23
        axis = dir_from_angles(40 + (k % 2) * 25, az_d)
        az = math.radians(az_d)
        side = np.array([-math.sin(az), 0, math.cos(az)])
        u = unit(axis + np.array([0, 0.3, 0]))
        nrm = unit(np.cross(side, u))
        if nrm[1] < 0:
            nrm = -nrm
        fn, rad = leaf_fn(9, 2.8, -0.18)
        g.paint(C + axis * (R - 3), np.column_stack([u, nrm, side]), rad, fn,
                only_empty=True)

    # ribbon + bow
    fn, knot = ribbon_fn(L, D["bow_style"])
    g.paint_world((-ext, -4, -ext), (ext, L.y1 + 10, ext), fn)
    return g, knot, pal


# -----------------------------------------------------------------------------
def build_tag(knot, text):
    """Tiny micro-block gift tag: cream plate with a blush frame, raised
    pixel-font lettering, a gold eyelet and a thin string tied to the knot.
    The plate is sized to the name; long names use smaller pixels."""
    text = clean_name(text) or " "
    lines = wrap_text(text)
    line_glyphs = [[PIXEL_FONT[ch] for ch in ln] or [PIXEL_FONT[" "]] for ln in lines]
    line_w = [sum(len(g[0]) for g in gl) + len(gl) - 1 for gl in line_glyphs]
    text_w = max(line_w)
    n_lines = len(lines)
    text_h = 5 * n_lines + 2 * (n_lines - 1)
    pad = 2
    W = max(text_w + 2 * pad + 2, 11)
    H = text_h + 2 * pad + 2
    px = min(TAG_PIXEL, TAG_MAX_WIDTH / W)
    # tag placement in bouquet space (front = +z): hangs below the bow knot
    top_y = knot[1] - 6.8
    zc = knot[2] + 1.6
    ox = -W * px / 2
    oy = top_y - H * px
    oz = zc
    lo_y = int(math.floor((oy - 0.5) / px))
    # grid in tag-pixel units, origin chosen so index * px = world position
    gx0 = int(math.floor(ox / px)) - 2
    gy0 = lo_y - 2
    gz0 = int(math.floor(oz / px)) - 3
    span_y = int(math.ceil((knot[1] - oy) / px)) + 8
    t = VoxelGrid((gx0, gy0, gz0), (gx0 + W + 6, gy0 + span_y, gz0 + 10), scale=px)

    def put(ix, iy, iz, color):
        a = np.array([[ix, iy, iz]], np.float64) + 0.5
        t.set_points(a, color)

    bx = int(math.floor(ox / px))
    by = int(math.floor(oy / px))
    bz = int(math.floor(oz / px))
    # plate (2 pixels thick) with stepped corners
    for i in range(W):
        for j in range(H):
            corner = (i in (0, W - 1)) and (j in (0, H - 1))
            if corner:
                continue
            frame = i in (0, 1, W - 2, W - 1) or j in (0, 1, H - 2, H - 1)
            frame = frame and not ((i in (1, W - 2)) and (j in (1, H - 2)))
            for k in (0, 1):
                put(bx + i, by + j, bz + k, "tag_border" if frame else "tag_plate")
            if frame:                                  # raised frame
                put(bx + i, by + j, bz + 2, "tag_border")
    # raised lettering (front = +z), every line centred on the plate
    for li, (gl_line, lw) in enumerate(zip(line_glyphs, line_w)):
        cx = bx + (W - lw) // 2
        base_y = by + pad + 1 + (n_lines - 1 - li) * 7
        for gl in gl_line:
            for r, row in enumerate(gl):
                for c, ch in enumerate(row):
                    if ch == "#":
                        put(cx + c, base_y + (4 - r), bz + 2, "tag_text")
            cx += len(gl[0]) + 1
    # gold eyelet above the top edge
    ex = bx + W // 2
    for (dx, dy) in ((-1, 0), (1, 0), (-1, 1), (1, 1), (0, 2), (-1, 2), (1, 2), (0, -0)):
        if (dx, dy) != (0, 0):
            put(ex + dx, by + H + dy, bz + 1, "tag_gold")
    put(ex, by + H, bz + 1, "tag_gold")
    # thin string from the eyelet up to the knot (1-pixel line)
    a = np.array([ex + 0.5, by + H + 2.5, bz + 1.5])
    b = np.array([knot[0] / px, (knot[1] - 1.6) / px, (knot[2] + 1.0) / px])
    n = int(np.linalg.norm(b - a) * 2) + 2
    pts = a + (b - a) * np.linspace(0, 1, n)[:, None]
    t.set_points(pts, "tag_string")
    center = np.array([0.0, oy + H * px / 2, zc + px])
    pivot = b * px                                   # where the string meets the knot
    return t, center, px, text, pivot, (W * px, H * px)


# =============================================================================
#  MESHING: exposed faces + vertex ambient occlusion + brick seams + studs
# =============================================================================
def mesh_grid(grid, allow_studs=True, seed=1, palette=None):
    """Returns (vertices[N,16] float32, indices uint32, stud instances[M,6])."""
    lin, stud_ok = (palette or STATIC).arrays()
    D = np.pad(grid.data, 2)
    O = D > 0
    rng = np.random.default_rng(seed)
    # brick ids: pair neighbouring same-colour voxels into 1x2 bricks,
    # alternating direction per layer (running-bond look)
    nx, ny, nz = D.shape
    ids = np.arange(D.size, dtype=np.int64).reshape(D.shape)
    yy = np.arange(ny)[None, :, None]
    xx = np.arange(nx)[:, None, None]
    zz = np.arange(nz)[None, None, :]
    same_x = np.zeros_like(O)
    same_x[:-1] = O[:-1] & (D[:-1] == D[1:])
    pair_x = same_x & (xx % 2 == 0) & (yy % 2 == 0)
    ids[1:][pair_x[:-1]] = ids[:-1][pair_x[:-1]]
    same_z = np.zeros_like(O)
    same_z[:, :, :-1] = O[:, :, :-1] & (D[:, :, :-1] == D[:, :, 1:])
    pair_z = same_z & (zz % 2 == 0) & (yy % 2 == 1)
    ids[:, :, 1:][pair_z[:, :, :-1]] = ids[:, :, :-1][pair_z[:, :, :-1]]
    ids[~O] = -1
    jitter = rng.uniform(0.93, 1.05, D.size).astype(np.float32)

    verts, inds, base = [], [], 0
    studs = []
    s = grid.scale
    off = grid.lo.astype(np.float64) - 2
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for sg in (-1, 1):
            e = np.zeros(3, int)
            e[a] = sg
            nb = np.roll(O, -sg, axis=a)
            face = O & ~nb
            I = np.array(np.nonzero(face)).T            # padded cell coords
            if len(I) == 0:
                continue
            L = I + e                                    # empty neighbour layer
            eb = np.zeros(3, int); eb[b] = 1
            ec = np.zeros(3, int); ec[c] = 1

            def occ(P):
                return O[P[:, 0], P[:, 1], P[:, 2]].astype(np.int32)

            corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
            pos, ao = [], []
            for cb, cc in corners:
                ob, oc = 2 * cb - 1, 2 * cc - 1
                s1 = occ(L + ob * eb)
                s2 = occ(L + oc * ec)
                cr = occ(L + ob * eb + oc * ec)
                aov = np.where((s1 + s2) == 2, 0, 3 - (s1 + s2 + cr))
                ao.append(aov / 3.0)
                p = I.astype(np.float64) + (1 if sg > 0 else 0) * np.eye(3)[a] \
                    + cb * np.eye(3)[b] + cc * np.eye(3)[c]
                pos.append((p + off) * s + grid.origin)
            cid = ids[I[:, 0], I[:, 1], I[:, 2]]
            seams = []
            for dd in (-eb, eb, -ec, ec):
                P = I + dd
                seams.append((ids[P[:, 0], P[:, 1], P[:, 2]] != cid).astype(np.float32))
            col = lin[D[I[:, 0], I[:, 1], I[:, 2]]] * \
                jitter[np.clip(cid, 0, None)][:, None]
            nrm = np.zeros((len(I), 3), np.float32)
            nrm[:, a] = sg
            n = len(I)
            V = np.zeros((n, 4, 16), np.float32)
            uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
            for k in range(4):
                V[:, k, 0:3] = pos[k]
                V[:, k, 3:6] = nrm
                V[:, k, 6:9] = col
                V[:, k, 9] = ao[k]
                V[:, k, 10:12] = uvs[k]
                V[:, k, 12] = seams[0]
                V[:, k, 13] = seams[1]
                V[:, k, 14] = seams[2]
                V[:, k, 15] = seams[3]
            q = base + np.arange(n)[:, None] * 4
            flip = (ao[0] + ao[2]) < (ao[1] + ao[3])
            t1 = np.where(flip[:, None], np.array([1, 2, 3]), np.array([0, 1, 2]))
            t2 = np.where(flip[:, None], np.array([1, 3, 0]), np.array([0, 2, 3]))
            inds.append(np.concatenate([q + t1, q + t2], 1).reshape(-1))
            verts.append(V.reshape(-1, 16))
            base += n * 4
            if allow_studs and a == 1 and sg == 1:
                ok = stud_ok[D[I[:, 0], I[:, 1], I[:, 2]]]
                if ok.any():
                    J = I[ok]
                    sp = ((J + np.array([0.5, 1.0, 0.5]) + off) * s) + grid.origin
                    studs.append(np.concatenate([sp, col[ok]], 1))
    V = np.concatenate(verts).astype(np.float32)
    Idx = np.concatenate(inds).astype(np.uint32)
    St = np.concatenate(studs).astype(np.float32) if studs else np.zeros((0, 6), np.float32)
    return V, Idx, St


def stud_mesh(radius=0.30, height=0.20, sides=STUD_SIDES):
    """Low-poly (octagonal) LEGO stud: side quads + flat top. pos(3) nrm(3)"""
    v = []
    for i in range(sides):
        a0 = 2 * math.pi * (i + 0.5) / sides
        a1 = 2 * math.pi * (i + 1.5) / sides
        am = (a0 + a1) / 2
        n = (math.cos(am), 0.0, math.sin(am))
        p00 = (radius * math.cos(a0), 0.0, radius * math.sin(a0))
        p01 = (radius * math.cos(a1), 0.0, radius * math.sin(a1))
        p10 = (p00[0], height, p00[2])
        p11 = (p01[0], height, p01[2])
        for p in (p00, p01, p11, p00, p11, p10):
            v.append(p + n)
        v.append((0.0, height, 0.0, 0, 1, 0))
        v.append(p10 + (0, 1, 0))
        v.append(p11 + (0, 1, 0))
    return np.array(v, np.float32)


# =============================================================================
#  SHADERS
# =============================================================================
COMMON_FS = """
uniform vec3 u_cam;
uniform vec3 u_key_dir;
uniform vec3 u_fill_dir;
uniform vec3 u_rim_dir;
uniform sampler2DShadow u_shadow;
uniform int u_use_shadow;
uniform float u_shadow_texel;

float shadow_at(vec4 lp) {
    if (u_use_shadow == 0) return 1.0;
    vec3 p = lp.xyz / lp.w * 0.5 + 0.5;
    if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
    float s = 0.0;
    for (int x = -2; x <= 2; x++)
        for (int y = -2; y <= 2; y++)
            s += texture(u_shadow, vec3(p.xy + vec2(x, y) * u_shadow_texel, p.z - 0.0015));
    return s / 25.0;
}

vec3 aces(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

vec3 plastic(vec3 albedo, vec3 N, vec3 P, float ao, float sh) {
    vec3 V = normalize(u_cam - P);
    vec3 L = normalize(u_key_dir);
    vec3 H = normalize(L + V);
    float nl = max(dot(N, L), 0.0);
    float ndv = max(dot(N, V), 0.0);
    // soft studio lighting
    vec3 key = vec3(1.00, 0.96, 0.92) * 2.3 * nl * sh;
    vec3 fill = vec3(0.86, 0.88, 1.0) * 0.55 * max(dot(N, normalize(u_fill_dir)), 0.0);
    vec3 rimc = vec3(1.0, 0.72, 0.80) * 0.9 * max(dot(N, normalize(u_rim_dir)), 0.0)
                * pow(1.0 - ndv, 1.6);
    float hemi = N.y * 0.5 + 0.5;
    vec3 amb = mix(vec3(0.07, 0.05, 0.06), vec3(0.30, 0.28, 0.30), hemi);
    float aoT = mix(0.28, 1.0, ao);
    vec3 col = albedo * ((key + fill) * mix(0.55, 1.0, aoT) + amb * aoT) + albedo * rimc;
    // glossy plastic: sharp highlight + broad sheen + studio softbox reflection
    float fres = 0.04 + 0.96 * pow(1.0 - ndv, 5.0);
    float spec = pow(max(dot(N, H), 0.0), 90.0) * 1.6 + pow(max(dot(N, H), 0.0), 18.0) * 0.12;
    col += vec3(1.0, 0.97, 0.94) * spec * sh * mix(0.6, 1.0, aoT);
    vec3 R = reflect(-V, N);
    float box = smoothstep(0.35, 0.75, R.y) * smoothstep(1.0, 0.2, abs(R.x + 0.3));
    col += vec3(0.9, 0.86, 0.88) * box * fres * 0.9 * aoT;
    return col;
}
"""

MESH_VS = """
#version 330
in vec3 in_pos; in vec3 in_nrm; in vec3 in_col; in float in_ao; in vec2 in_uv; in vec4 in_seam;
uniform mat4 u_model; uniform mat4 u_vp; uniform mat4 u_light;
out vec3 v_pos; out vec3 v_nrm; out vec3 v_col; out float v_ao; out vec2 v_uv;
out vec4 v_seam; out vec4 v_lp;
void main() {
    vec4 wp = u_model * vec4(in_pos, 1.0);
    vec3 n = mat3(u_model) * in_nrm;
    v_pos = wp.xyz; v_nrm = n; v_col = in_col; v_ao = in_ao; v_uv = in_uv; v_seam = in_seam;
    v_lp = u_light * vec4(wp.xyz + n * 0.12, 1.0);
    gl_Position = u_vp * wp;
}
"""

MESH_FS = """
#version 330
in vec3 v_pos; in vec3 v_nrm; in vec3 v_col; in float v_ao; in vec2 v_uv;
in vec4 v_seam; in vec4 v_lp;
out vec4 f_color;
""" + COMMON_FS + """
void main() {
    vec3 N = normalize(v_nrm);
    // brick seams + bevel (only on edges that separate different bricks)
    float d = 1.0;
    if (v_seam.x > 0.5) d = min(d, v_uv.x);
    if (v_seam.y > 0.5) d = min(d, 1.0 - v_uv.x);
    if (v_seam.z > 0.5) d = min(d, v_uv.y);
    if (v_seam.w > 0.5) d = min(d, 1.0 - v_uv.y);
    float seam = 1.0 - smoothstep(0.018, 0.05, d);
    float bevel = smoothstep(0.05, 0.075, d) * (1.0 - smoothstep(0.075, 0.13, d));
    float sh = shadow_at(v_lp);
    vec3 c = plastic(v_col, N, v_pos, v_ao, sh);
    c *= 1.0 - 0.62 * seam;
    c += v_col * bevel * 0.10;
    c = aces(c * 0.95);
    f_color = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}
"""

STUD_VS = """
#version 330
in vec3 in_pos; in vec3 in_nrm; in vec3 in_ipos; in vec3 in_icol;
uniform mat4 u_model; uniform mat4 u_vp; uniform mat4 u_light; uniform float u_scale;
out vec3 v_pos; out vec3 v_nrm; out vec3 v_col; out float v_h; out vec4 v_lp;
void main() {
    vec4 wp = u_model * vec4(in_ipos + in_pos * u_scale, 1.0);
    vec3 n = mat3(u_model) * in_nrm;
    v_pos = wp.xyz; v_nrm = n; v_col = in_icol; v_h = in_pos.y / 0.2;
    v_lp = u_light * vec4(wp.xyz + n * 0.06, 1.0);
    gl_Position = u_vp * wp;
}
"""

STUD_FS = """
#version 330
in vec3 v_pos; in vec3 v_nrm; in vec3 v_col; in float v_h; in vec4 v_lp;
out vec4 f_color;
""" + COMMON_FS + """
void main() {
    vec3 N = normalize(v_nrm);
    float sh = shadow_at(v_lp);
    float ao = mix(0.55, 1.0, clamp(v_h * 1.4, 0.0, 1.0));
    vec3 c = plastic(v_col, N, v_pos, ao, sh);
    c = aces(c * 0.95);
    f_color = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
}
"""

DEPTH_VS = """
#version 330
in vec3 in_pos;
uniform mat4 u_model; uniform mat4 u_light;
void main() { gl_Position = u_light * u_model * vec4(in_pos, 1.0); }
"""
DEPTH_STUD_VS = """
#version 330
in vec3 in_pos; in vec3 in_ipos;
uniform mat4 u_model; uniform mat4 u_light; uniform float u_scale;
void main() { gl_Position = u_light * u_model * vec4(in_ipos + in_pos * u_scale, 1.0); }
"""
DEPTH_FS = """
#version 330
void main() {}
"""

HUD_VS = """
#version 330
in vec2 in_pos; uniform vec4 u_rect; out vec2 v_uv;
void main() { v_uv = in_pos; gl_Position = vec4(mix(u_rect.xy, u_rect.zw, in_pos), 0.0, 1.0); }
"""
HUD_FS = """
#version 330
in vec2 v_uv; uniform sampler2D u_tex; uniform float u_alpha; out vec4 f_color;
void main() { vec4 c = texture(u_tex, v_uv); f_color = vec4(c.rgb, c.a * u_alpha); }
"""


# =============================================================================
#  RENDERER
# =============================================================================
class Renderer:
    def __init__(self, ctx, scene):
        import moderngl
        self.mgl = moderngl
        self.ctx = ctx
        self.scene = scene
        self.prog_mesh = ctx.program(vertex_shader=MESH_VS, fragment_shader=MESH_FS)
        self.prog_stud = ctx.program(vertex_shader=STUD_VS, fragment_shader=STUD_FS)
        self.prog_depth = ctx.program(vertex_shader=DEPTH_VS, fragment_shader=DEPTH_FS)
        self.prog_dstud = ctx.program(vertex_shader=DEPTH_STUD_VS, fragment_shader=DEPTH_FS)
        self.stud_vbo = ctx.buffer(stud_mesh().tobytes())
        self.parts = {}
        for name, data in scene["parts"].items():
            self.set_part(name, data)
        self.n_stud_verts = len(stud_mesh())
        self.shadow_tex = ctx.depth_texture((SHADOW_MAP_SIZE, SHADOW_MAP_SIZE))
        self.shadow_tex.compare_func = "<="
        self.shadow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)

    def set_part(self, name, data):
        """Upload (or replace) a mesh part on the GPU."""
        ctx = self.ctx
        old = self.parts.pop(name, None)
        if old:
            for obj in old["_res"]:
                obj.release()
        V, I, S, sscale = data
        vbo = ctx.buffer(V.tobytes())
        ibo = ctx.buffer(I.tobytes())
        fmt = "3f 3f 3f 1f 2f 4f"
        attrs = ["in_pos", "in_nrm", "in_col", "in_ao", "in_uv", "in_seam"]
        vao = ctx.vertex_array(self.prog_mesh, [(vbo, fmt, *attrs)], ibo)
        dvao = ctx.vertex_array(self.prog_depth, [(vbo, "3f 52x", "in_pos")], ibo)
        p = {"vao": vao, "dvao": dvao, "n_studs": len(S), "scale": sscale,
             "_res": [vao, dvao, vbo, ibo]}
        if len(S):
            ib = ctx.buffer(S.tobytes())
            p["svao"] = ctx.vertex_array(self.prog_stud, [
                (self.stud_vbo, "3f 3f", "in_pos", "in_nrm"),
                (ib, "3f 3f/i", "in_ipos", "in_icol")])
            p["sdvao"] = ctx.vertex_array(self.prog_dstud, [
                (self.stud_vbo, "3f 12x", "in_pos"),
                (ib, "3f 12x/i", "in_ipos")])
            p["_res"] += [p["svao"], p["sdvao"], ib]
        self.parts[name] = p

    def set_uniforms(self, prog, vals):
        for k, v in vals.items():
            if k in prog:
                if isinstance(v, np.ndarray) and v.shape == (4, 4):
                    prog[k].write(mat_bytes(v))
                else:
                    prog[k].value = v

    def render(self, target, size, yaw, pitch_deg, zoom, focus, dist_mul, part_models,
               shadows=True, view=None, shift_x=0.0):
        """part_models: {part name: extra 4x4 matrix (model space) or None = hidden}
        view: centre / cam_dist / width / height / radius (smoothed by the app)
        shift_x: horizontal screen offset in NDC (to make room for a side panel)"""
        ctx = self.ctx
        mgl = self.mgl
        sc = view or self.scene
        c = sc["center"]
        model = np.eye(4)
        model[:3, :3] = rot_y(yaw)
        model[:3, 3] = -(model[:3, :3] @ c)          # rotate around bouquet centre
        model[1, 3] += 0.0
        # camera
        el = math.radians(CAMERA_ELEVATION_DEG + pitch_deg)
        # keep the whole bouquet in view whatever the window shape:
        # tall/narrow windows move the camera back so the width still fits
        w_, h_ = size
        aspect = w_ / max(h_, 1)
        fit = max(1.0, (sc["width"] / FILL_FRACTION_W) / aspect /
                  (sc["height"] / FILL_FRACTION))
        dist = sc["cam_dist"] * fit * dist_mul / zoom
        tgt = np.asarray(focus, np.float64)
        eye = tgt + dist * np.array([0.0, math.sin(el), math.cos(el)])
        w, h = size
        shift = np.eye(4)
        shift[0, 3] = shift_x
        vp = shift @ perspective(CAMERA_FOV_DEG, w / h, max(1.0, dist - 140), dist + 180) @ \
            look_at(eye, tgt)
        # light (fixed in the studio, object rotates under it)
        key_dir = unit([-0.55, 0.80, 0.62])
        lr = sc["radius"] * 1.08
        light = ortho(-lr, lr, -lr, lr, 1.0, 4 * lr) @ look_at(key_dir * 2 * lr, (0, 0, 0))
        names = [n for n, m in part_models.items() if m is not None and n in self.parts]
        u = {"u_vp": vp, "u_light": light, "u_scale": 1.0}

        if shadows:
            self.shadow_fbo.use()
            self.shadow_fbo.clear(depth=1.0)
            ctx.enable(mgl.DEPTH_TEST)
            ctx.disable(mgl.CULL_FACE)
            for nme in names:
                p = self.parts[nme]
                u["u_model"] = model @ part_models[nme]
                self.set_uniforms(self.prog_depth, u)
                p["dvao"].render()
                if p["n_studs"]:
                    self.set_uniforms(self.prog_dstud, dict(u, u_scale=p["scale"]))
                    p["sdvao"].render(vertices=self.n_stud_verts, instances=p["n_studs"])

        target.use()
        ctx.viewport = (0, 0, w, h)
        target.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)
        ctx.enable(mgl.DEPTH_TEST)
        ctx.disable(mgl.CULL_FACE)
        self.shadow_tex.use(location=0)
        common = {"u_cam": tuple(eye.astype(float)), "u_key_dir": tuple(key_dir),
                  "u_fill_dir": tuple(unit([0.9, 0.25, 0.45])),
                  "u_rim_dir": tuple(unit([0.2, 0.45, -1.0])),
                  "u_shadow": 0, "u_use_shadow": int(shadows),
                  "u_shadow_texel": 1.0 / SHADOW_MAP_SIZE}
        for nme in names:
            p = self.parts[nme]
            u["u_model"] = model @ part_models[nme]
            self.set_uniforms(self.prog_mesh, dict(u, **common))
            p["vao"].render()
            if p["n_studs"]:
                self.set_uniforms(self.prog_stud, dict(u, **common, u_scale=p["scale"]))
                p["svao"].render(vertices=self.n_stud_verts, instances=p["n_studs"])


# =============================================================================
#  SCENE ASSEMBLY
# =============================================================================
FRAME_MIN_HEIGHT = 80.0     # small bouquets look small instead of being zoomed up


def build_scene(design=None, log=print):
    t0 = time.perf_counter()
    log("building voxel bouquet ...")
    g, knot, pal = build_bouquet(design)
    log("meshing ...")
    V, I, S = mesh_grid(g, seed=RANDOM_SEED, palette=pal)
    occ = np.array(np.nonzero(g.data)).T + g.lo
    lo, hi = occ.min(0), occ.max(0) + 1
    center = (lo + hi) / 2.0
    height = float(hi[1] - lo[1])
    radius = float(np.linalg.norm(hi - lo) / 2)
    width = float(2 * np.sqrt((occ[:, 0] + 0.5 - center[0]) ** 2 +
                              (occ[:, 2] + 0.5 - center[2]) ** 2).max())
    frame_h = max(height, FRAME_MIN_HEIGHT)
    cam_dist = (frame_h / FILL_FRACTION) / 2 / math.tan(math.radians(CAMERA_FOV_DEG) / 2)
    log(f"  {len(V)//4} bouquet faces, {len(S)} studs "
        f"({time.perf_counter() - t0:.1f}s)")
    return {"parts": {"bouquet": (V, I, S, 1.0)}, "knot": knot,
            "center": center, "radius": radius, "cam_dist": cam_dist,
            "height": frame_h, "width": width}


def _build_job(design):
    """Runs in a helper process so the window stays smooth while building."""
    return build_scene(design, log=lambda m: None)


def make_tag(scene, text):
    """Build + mesh the tag for `text`."""
    tg, tag_center, px, clean, pivot, size = build_tag(scene["knot"], text)
    TV, TI, TS = mesh_grid(tg, allow_studs=False, seed=RANDOM_SEED + 1)
    return {"data": (TV, TI, TS, px), "center": tag_center - scene["center"],
            "text": clean, "pivot": pivot, "size": size}


# =============================================================================
#  OVERLAY (2D interface drawn on top of the 3D scene)
# =============================================================================
class Overlay:
    """Draws pygame-made interface layers as textured quads with fade alpha."""

    def __init__(self, ctx):
        import moderngl
        self.mgl = moderngl
        self.ctx = ctx
        self.prog = ctx.program(vertex_shader=HUD_VS, fragment_shader=HUD_FS)
        quad = np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], np.float32)
        self.vao = ctx.vertex_array(self.prog, [(ctx.buffer(quad.tobytes()), "2f", "in_pos")])
        self.layers = {}

    def upload(self, key, surf, to_bytes):
        w, h = surf.get_size()
        tex = self.layers.get(key)
        if tex is None or tex.size != (w, h):
            if tex is not None:
                tex.release()
            tex = self.ctx.texture((w, h), 4)
            tex.filter = (self.mgl.LINEAR, self.mgl.LINEAR)
            self.layers[key] = tex
        tex.write(to_bytes(surf, "RGBA", True))

    def draw(self, key, pos, screen, alpha=1.0):
        tex = self.layers.get(key)
        if tex is None or alpha <= 0.003:
            return
        (x, y), (W, H), (w, h) = pos, screen, tex.size
        self.prog["u_rect"].value = (-1 + 2 * x / W, 1 - 2 * (y + h) / H,
                                     -1 + 2 * (x + w) / W, 1 - 2 * y / H)
        self.prog["u_alpha"].value = float(min(1.0, alpha))
        self.prog["u_tex"].value = 3
        tex.use(location=3)
        self.ctx.disable(self.mgl.DEPTH_TEST)
        self.ctx.enable(self.mgl.BLEND)
        self.ctx.blend_func = self.mgl.SRC_ALPHA, self.mgl.ONE_MINUS_SRC_ALPHA
        self.vao.render()
        self.ctx.disable(self.mgl.BLEND)


# =============================================================================
#  PIXEL ART for the interface (same block language as the bouquet)
# =============================================================================
#  letters: a-e = flower colour ramp (core, inner, mid, outer, tip)
#           G/g = greens, Y/y = golden centre, W = white, F = flower pink,
#           P/p = wrapping colour (light / dark), R/r = ribbon, k = knot
PIX_ICONS = {
    "Roses": ["...cddddc...", "..cdccccdc..", ".cdcbbbbcdc.", ".dcbaaaabcd.",
              ".dcbabbabcd.", ".dcbaaaabcd.", ".cdcbbbbcdc.", "..cdccccdc..",
              "...cddddc...", ".gg..GG..gg.", "..gggGGggg..", ".....GG....."],
    "Blossoms": ["....cddc....", "...cddddc...", ".cdc.dd.cdc.", "cdddcYYcdddc",
                 "cddcYyyYcddc", ".ccdcYYcdcc.", "..cddccddc..", ".cddc..cddc.",
                 ".cdc....cdc.", "..c..GG..c..", ".....GG.....", ".....GG....."],
    "Tulips": ["...d.dd.d...", "..dcdccdcd..", "..dccbbccd..", "..dcbbbbcd..",
               "..dcbbbbcd..", "...dccccd...", "....dddd....", ".....GG.....",
               "..gg.GG.....", "...ggGG.gg..", ".....GGgg...", ".....GG....."],
    "Daisies": [".....ee.....", "..ee.ee.ee..", "..eee..eee..", "...e.YY.e...",
                "eee.YyyY.eee", "eee.YyyY.eee", "...e.YY.e...", "..eee..eee..",
                "..ee.ee.ee..", ".....ee.....", ".....GG.....", ".....GG....."],
    "Lavender": ["....e...e...", "...dd..dd...", "....c...c...", "...dd..dd.e.",
                 "....c...c.dd", "...dd..dd..c", "....c...c.dd", "...dd..dd..c",
                 "....G...G..G", "....G..G..G.", ".....G.G.G..", "......GGG..."],
    "Baby's breath": ["..W..W...W..", ".WWW.W..WWW.", "..W.WWW..W..", "....GW.W....",
                      "..W..G.WWW..", ".WWW.G..G...", "..W..G.G....", "...G.GG.....",
                      "....GG......", ".....G......", ".....G......", ".....G......"],
    # wrapping styles (P = wrap colour)
    "None": ["..FFFFFFFF..", ".FFFFFFFFFF.", ".FFFFFFFFFF.", "..FFFFFFFF..",
             "...GGGGGG...", "....GGGG....", "....GGGG....", "....RRRR....",
             "....GGGG....", "....GGGG....", "....GGGG....", "............"],
    "Paper": ["..FFFFFFFF..", ".PFFFFFFFFP.", ".PPFFFFFFPP.", ".PPPpPPpPPP.",
              "..PPpPPpPP..", "..PPPpPPPP..", "...PPpPPP...", "...RRRRRR...",
              "....PPpP....", ".....PP.....", ".....GG.....", "............"],
    "Cone": ["..FFFFFFFPP.", ".FFFFFFFPPP.", "PPFFFFFFPPP.", ".PPPPPPPPPP.",
             ".PPPPPPPPP..", "..PPPPPPPP..", "..PPPPPPP...", "...RRRRRR...",
             "...PPPPPP...", "....PPPP....", ".....GG.....", "............"],
    "Ruffle": ["..FFFFFFFF..", "PpFFFFFFFFpP", "pPPFFFFFFPPp", "PpPpPpPpPpPp",
               ".PPPPPPPPPP.", "..PPPPPPPP..", "...PPPPPP...", "...RRRRRR...",
               "....PPPP....", ".....PP.....", ".....GG.....", "............"],
    # bows (R = ribbon colour)
    "bow:None": ["............", "....ssss....", "..ss....ss..", ".s......s.s.",
                 ".s.....s..s.", "s.....s....s", "s....s.....s", ".s..s.....s.",
                 ".s.s......s.", "..ss....ss..", "....ssss....", "............"],
    "bow:Band": ["............", "............", "............", "............",
                 "RRRRRkkRRRRR", "rrrrrkkrrrrr", "RRRRRkkRRRRR", ".....RR.....",
                 "....R..R....", "...R....R...", "............", "............"],
    "bow:Bow": ["............", "............", ".RRR....RRR.", "RrrrR..RrrrR",
                "Rr..RkkR..rR", "Rr..RkkR..rR", "RrrrR..RrrrR", ".RRRR..RRRR.",
                "....R..R....", "...R....R...", "..R......R..", "............"],
    "bow:Grand": ["RRRR....RRRR", "RrrrR..RrrrR", "Rr..RRRR..rR", "Rr...kk...rR",
                  "Rr...kk...rR", "Rr..RRRR..rR", "RrrrR..RrrrR", "RRRR.RR.RRRR",
                  "....R..R....", "...R....R...", "..R......R..", ".R........R."],
    # tabs
    "tab:Flowers": ["...cddddc...", "..cdbbbbdc..", ".cdbaaaabdc.", ".dbaabbaabd.",
                    ".dbaaaaaabd.", ".cdbbaabbdc.", "..cdbbbbdc..", "...cddddc...",
                    ".....GG.....", "..ggGGG.....", "....GGGgg...", ".....GG....."],
    "tab:Wrapping": "Paper", "tab:Bow": "bow:Bow",
    "tab:Presets": ["..cc....dd..", ".cddc..dccd.", ".cddc..dccd.", "..cc.ee.dd..",
                    "....eYYe....", "....eYYe....", ".....ee.....", "...g.GG.g...",
                    "....gGGg....", ".....GG.....", "....RRRR....", ".....GG....."],
    "close": ["#.....#", ".#...#.", "..#.#..", "...#...", "..#.#..", ".#...#.", "#.....#"],
}

BAR_ICONS = {
    "pause": [".........", ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".##...##.",
              ".##...##.", ".##...##.", "........."],
    "play": ["..#......", "..##.....", "..###....", "..####...", "..#####..", "..####...",
             "..###....", "..##.....", "..#......"],
    "minus": [".........", ".........", ".........", ".........", ".#######.", ".........",
              ".........", ".........", "........."],
    "plus": [".........", "....#....", "....#....", "....#....", ".#######.", "....#....",
             "....#....", "....#....", "........."],
    "reverse": ["..####.#.", ".#....##.", "#....###.", "#........", "#........", "#........",
                ".#....#..", "..####...", "........."],
    "palette": ["...###...", "..#####..", ".##.#.##.", ".#######.", "..#####..", "...###...",
                "....#....", "..#.#.#..", "...###..."],
    "pencil": ["......##.", ".....###.", "....###..", "...###...", "..###....", ".###.....",
               ".##......", "#........", "........."],
    "zoom": [".####....", "#....#...", "#....#...", "#....#...", "#....#...", ".####....",
             ".....##..", "......##.", ".......##"],
    "full": ["###...###", "#.......#", "#.......#", ".........", ".........", ".........",
             "#.......#", "#.......#", "###...###"],
}

# =============================================================================
#  INTERFACE DESIGN (control bar, help card, message dialog, toasts)
# =============================================================================
UI_TEXT = (246, 234, 238)
UI_DIM = (176, 152, 162)
UI_ACCENT = (240, 150, 176)
UI_PANEL = (22, 14, 19, 236)
UI_BTN = (255, 255, 255, 16)
UI_BTN_HOVER = (255, 255, 255, 38)
UI_LINE = (255, 255, 255, 30)


class UI:
    def __init__(self, pygame):
        self.pg = pygame
        self._fonts = {}
        self.scale = 1.0

    def font(self, size, bold=False):
        size = max(9, int(round(size * self.scale)))
        key = (size, bold)
        if key not in self._fonts:
            self._fonts[key] = self.pg.font.SysFont(
                "segoeui,helveticaneue,helvetica,arial,dejavusans", size, bold=bold)
        return self._fonts[key]

    def S(self, v):
        return int(round(v * self.scale))

    # ------------------------------------------------------------- pixel drawing
    def _stepped(self, rect, st):
        """Outline points of a rectangle with stepped (pixel) corners."""
        x, y, w, h = rect
        st = max(1, min(st, w // 5, h // 5))
        a, b = st, 2 * st
        return [(x + b, y), (x + w - b, y), (x + w - b, y + a), (x + w - a, y + a),
                (x + w - a, y + b), (x + w, y + b), (x + w, y + h - b), (x + w - a, y + h - b),
                (x + w - a, y + h - a), (x + w - b, y + h - a), (x + w - b, y + h),
                (x + b, y + h), (x + b, y + h - a), (x + a, y + h - a), (x + a, y + h - b),
                (x, y + h - b), (x, y + b), (x + a, y + b), (x + a, y + a), (x + b, y + a)]

    def pill(self, surf, rect, fill, radius=None, width=0):
        """Panel / button shape with stepped pixel corners, alpha-blended."""
        pg = self.pg
        r = pg.Rect(rect)
        if r.w <= 0 or r.h <= 0:
            return
        rad = radius if radius is not None else r.h // 2
        st = max(0, int(round(rad / 3)))
        tmp = pg.Surface((r.w + 1, r.h + 1), pg.SRCALPHA)
        if st == 0:
            pg.draw.rect(tmp, fill, (0, 0, r.w, r.h), width)
        else:
            pts = self._stepped((0, 0, r.w, r.h), st)
            if width:
                pts = self._stepped((0, 0, r.w - 1, r.h - 1), st)
            pg.draw.polygon(tmp, fill, pts, width)
        surf.blit(tmp, r.topleft)

    def outline(self, surf, rect, col, radius, width=1):
        self.pill(surf, rect, col, radius, width)

    def pix(self, rows, colors, cell, alpha=255):
        """Render a pixel-art bitmap as little bevelled bricks."""
        key = (tuple(rows), tuple(sorted((k, tuple(v)) for k, v in colors.items())), cell,
               alpha)
        cache = self.__dict__.setdefault("_pix_cache", {})
        if key in cache:
            return cache[key]
        pg = self.pg
        h, w = len(rows), max(len(r) for r in rows)
        surf = pg.Surface((w * cell, h * cell), pg.SRCALPHA)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                c = colors.get(ch)
                if c is None:
                    continue
                c = tuple(int(v) for v in c[:3])
                X, Y = x * cell, y * cell
                pg.draw.rect(surf, c + (alpha,), (X, Y, cell, cell))
                if cell >= 3:
                    hi = tuple(min(255, int(v + (255 - v) * 0.35)) for v in c) + (alpha,)
                    lo = tuple(int(v * 0.68) for v in c) + (alpha,)
                    pg.draw.rect(surf, hi, (X, Y, cell, 1))
                    pg.draw.rect(surf, hi, (X, Y, 1, cell))
                    pg.draw.rect(surf, lo, (X, Y + cell - 1, cell, 1))
                    pg.draw.rect(surf, lo, (X + cell - 1, Y, 1, cell))
        cache[key] = surf
        return surf

    def pixel_text(self, text, cell, color, shadow=True):
        """Blocky text in the same 5-row pixel font as the tag."""
        glyphs = [PIXEL_FONT.get(ch, PIXEL_FONT[" "]) for ch in text.upper()]
        rows = ["" for _ in range(5)]
        for i, g in enumerate(glyphs):
            for r in range(5):
                rows[r] += g[r] + ("." if i < len(glyphs) - 1 else "")
        surf = self.pix(rows, {"#": color}, cell)
        if not shadow:
            return surf
        pg = self.pg
        out = pg.Surface((surf.get_width() + cell // 2 + 1, surf.get_height() + cell // 2 + 1),
                         pg.SRCALPHA)
        sh = self.pix(rows, {"#": tuple(int(v * 0.35) for v in color)}, cell)
        out.blit(sh, (cell // 2 + 1, cell // 2 + 1))
        out.blit(surf, (0, 0))
        return out

    # ------------------------------------------------------------- icons
    def icon(self, surf, kind, c, r, col):
        rows = BAR_ICONS.get(kind)
        if rows is None:
            return
        cell = max(2, int(round(r / 6)))
        im = self.pix(rows, {"#": col}, cell)
        surf.blit(im, im.get_rect(center=c))

    def toggle(self, surf, rect, on, t):
        x, y, w, h = rect
        bg = tuple(int(a + (b - a) * t) for a, b in zip((90, 80, 86), UI_ACCENT))
        self.pill(surf, rect, bg + (255,), self.S(6))
        knob = h - self.S(6)
        kx = x + self.S(3) + int((w - knob - self.S(6)) * t)
        self.pill(surf, (kx, y + self.S(3), knob, knob), (255, 255, 255, 255), self.S(3))

    # ------------------------------------------------------------- control bar
    def build_bar(self, st, hover):
        """Returns (surface, list of (id, rect, tooltip))."""
        pg = self.pg
        S = self.S
        H = S(44)
        f = self.font(15)
        items = [
            ("pause", "play" if st["paused"] else "pause",
             "Play" if st["paused"] else "Pause", "Pause / play rotation   ·   Space"),
            ("slower", "minus", None, "Slower   ·   Left arrow"),
            ("speed", None, f"{st['speed']:.0f}°/s", None),
            ("faster", "plus", None, "Faster   ·   Right arrow"),
            ("reverse", "reverse", None, "Reverse direction   ·   R"),
            ("sep", None, None, None),
            ("design", "palette", "Design", "Choose flowers, colours, wrapping   ·   D"),
            ("tag", "toggle", "Tag", "Show / hide the tag   ·   Tab"),
            ("write", "pencil", "Write", "Write your message   ·   Enter"),
            ("closeup", "zoom", "Close-up", "Look at the tag   ·   C"),
            ("sep", None, None, None),
            ("full", "full", None, "Fullscreen   ·   F"),
            ("help", "?", None, "All controls   ·   H"),
        ]
        layout, x = [], S(8)
        for ident, ic, label, tip in items:
            if ident == "sep":
                layout.append((ident, pg.Rect(x + S(4), S(10), 1, H - S(20)), None, None, None))
                x += S(9)
                continue
            w = S(12)
            if ic == "toggle":
                w += S(34) + S(8)
            elif ic == "?":
                w += S(18)
            elif ic:
                w += S(18)
            if label:
                w += f.size(label)[0] + (S(8) if ic else 0)
            w += S(12)
            if ident in ("slower", "faster", "reverse", "full", "help"):
                w = H - S(8)
            layout.append((ident, pg.Rect(x, S(4), w, H - S(8)), ic, label, tip))
            x += w + S(4)
        width = x + S(4)
        surf = pg.Surface((width, H), pg.SRCALPHA)
        self.pill(surf, (0, 0, width, H), UI_PANEL, S(14))
        self.outline(surf, (0, 0, width, H), UI_LINE, S(14))
        hits = []
        for ident, r, ic, label, tip in layout:
            if ident == "sep":
                self.pill(surf, r, UI_LINE, 0)
                continue
            clickable = ident != "speed"
            if clickable:
                self.pill(surf, r, UI_BTN_HOVER if hover == ident else UI_BTN, S(10))
                hits.append((ident, r, tip))
            cx = r.x + S(12)
            cy = r.centery
            if ic == "toggle":
                self.toggle(surf, (cx, cy - S(10), S(34), S(20)), st["tag_on"], st["tag_t"])
                cx += S(34) + S(8)
            elif ic == "?":
                t = self.pixel_text("?", max(2, S(3)), UI_TEXT, shadow=False)
                surf.blit(t, t.get_rect(center=r.center))
                continue
            elif ic:
                if label is None:
                    self.icon(surf, ic, r.center, S(12), UI_TEXT)
                    continue
                self.icon(surf, ic, (cx + S(7), cy), S(12), UI_TEXT)
                cx += S(18) + S(8)
            if label:
                col = UI_ACCENT if ident == "speed" else UI_TEXT
                t = f.render(label, True, col)
                if ident == "speed":
                    surf.blit(t, t.get_rect(center=r.center))
                else:
                    surf.blit(t, (cx, cy - t.get_height() // 2))
        return surf, hits

    def build_tooltip(self, text):
        pg = self.pg
        f = self.font(13)
        t = f.render(text, True, UI_TEXT)
        w, h = t.get_width() + self.S(20), t.get_height() + self.S(10)
        surf = pg.Surface((w, h), pg.SRCALPHA)
        self.pill(surf, (0, 0, w, h), (40, 26, 34, 235), self.S(8))
        surf.blit(t, (self.S(10), self.S(5)))
        return surf

    def build_toast(self, text):
        pg = self.pg
        f = self.font(17, True)
        t = f.render(text, True, UI_TEXT)
        w, h = t.get_width() + self.S(40), t.get_height() + self.S(18)
        surf = pg.Surface((w, h), pg.SRCALPHA)
        self.pill(surf, (0, 0, w, h), UI_PANEL)
        self.outline(surf, (0, 0, w, h), (240, 150, 176, 90), h // 2)
        surf.blit(t, (self.S(20), self.S(9)))
        return surf

    def keycap(self, surf, text, x, y):
        f = self.font(13, True)
        t = f.render(text, True, UI_TEXT)
        w = max(t.get_width() + self.S(14), self.S(30))
        h = self.S(24)
        self.pill(surf, (x, y, w, h), (255, 255, 255, 30), self.S(6))
        self.outline(surf, (x, y, w, h), (255, 255, 255, 50), self.S(6))
        surf.blit(t, (x + (w - t.get_width()) // 2, y + (h - t.get_height()) // 2))
        return w

    def build_help(self):
        pg = self.pg
        S = self.S
        left = [("Mouse", None), ("Drag", "Turn the bouquet"), ("Scroll", "Zoom in / out"),
                ("Double-click", "Reset the view"), ("", None), ("Bouquet", None),
                ("D", "Design: flowers, wrapping"),
                ("Tab", "Show / hide the tag"), ("Enter", "Write your message"),
                ("C", "Close-up of the tag")]
        right = [("Rotation", None), ("Space", "Pause / play"), ("← →", "Slower / faster"),
                 ("R", "Reverse direction"), ("", None), ("Window", None),
                 ("F", "Fullscreen"), ("M", "Maximise"), ("[  ]", "Smaller / bigger"),
                 ("S", "Shadows on / off"), ("0", "Reset view"), ("Q", "Quit")]
        W, rowh = S(720), S(32)
        rows = max(len(left), len(right))
        H = S(96) + rows * rowh + S(40)
        surf = pg.Surface((W, H), pg.SRCALPHA)
        self.pill(surf, (0, 0, W, H), UI_PANEL, S(18))
        self.outline(surf, (0, 0, W, H), UI_LINE, S(18))
        t = self.pixel_text("CONTROLS", max(2, S(4)), UI_TEXT)
        surf.blit(t, (S(32), S(26)))
        t = self.font(14).render("Press H or Esc to close", True, UI_DIM)
        surf.blit(t, (W - S(32) - t.get_width(), S(34)))
        for col, entries in enumerate((left, right)):
            x0 = S(32) + col * S(350)
            y = S(84)
            for key, desc in entries:
                if desc is None and key:
                    surf.blit(self.pixel_text(key, max(2, S(2)), UI_ACCENT, False),
                              (x0, y + S(8)))
                elif key:
                    self.keycap(surf, key, x0, y)
                    surf.blit(self.font(15).render(desc, True, UI_TEXT), (x0 + S(118), y + S(2)))
                y += rowh
        return surf

    def build_dialog(self, buf, caret, hover):
        pg = self.pg
        S = self.S
        W, H = S(600), S(206)
        surf = pg.Surface((W, H), pg.SRCALPHA)
        self.pill(surf, (0, 0, W, H), UI_PANEL, S(18))
        self.outline(surf, (0, 0, W, H), (240, 150, 176, 110), S(18))
        surf.blit(self.pixel_text("WRITE YOUR MESSAGE", max(2, S(3)), UI_TEXT), (S(28), S(24)))
        cnt = self.font(13).render(f"{len(buf)} / {TAG_MAX_CHARS}", True, UI_DIM)
        surf.blit(cnt, (W - S(28) - cnt.get_width(), S(28)))
        box = pg.Rect(S(28), S(62), W - S(56), S(52))
        self.pill(surf, box, (255, 255, 255, 22), S(10))
        self.outline(surf, box, (240, 150, 176, 160), S(10), 2)
        f = self.font(24, True)
        shown = buf
        while f.size(shown + "|")[0] > box.w - S(28) and shown:
            shown = shown[1:]
        t = f.render(shown, True, UI_TEXT) if shown else \
            self.font(20).render("Type here…", True, (150, 128, 138))
        surf.blit(t, (box.x + S(14), box.centery - t.get_height() // 2))
        if caret:
            cx = box.x + S(14) + (f.size(shown)[0] if shown else 0) + S(2)
            pg.draw.rect(surf, UI_ACCENT, (cx, box.centery - S(13), S(2), S(26)))
        hint = self.font(13).render("Letters, numbers, spaces and  - . , ! ? ' & +      * makes a heart",
                                    True, UI_DIM)
        surf.blit(hint, (S(30), S(124)))
        hits = []
        bx = W - S(28)
        for ident, label, primary in (("apply", "Apply  (Enter)", True), ("cancel", "Cancel  (Esc)", False)):
            tw = self.font(15, True).size(label)[0]
            r = pg.Rect(bx - tw - S(36), H - S(54), tw + S(36), S(36))
            fill = (UI_ACCENT + (255,)) if primary else (UI_BTN_HOVER if hover == ident else UI_BTN)
            if primary and hover == ident:
                fill = (250, 172, 194, 255)
            self.pill(surf, r, fill, S(10))
            t = self.font(15, True).render(label, True, (40, 16, 26) if primary else UI_TEXT)
            surf.blit(t, t.get_rect(center=r.center))
            hits.append((ident, r))
            bx = r.x - S(10)
        return surf, hits

    # ------------------------------------------------------------- design panel
    PANEL_W = 364
    TABS = ["Presets", "Flowers", "Wrapping", "Bow"]

    def panel_width(self):
        return self.S(self.PANEL_W)

    def icon_colors(self, kind, cname, inten, wrap=None, bow=None, flower=None):
        """Colour map for a pixel icon, using the user's current choices."""
        base = FLOWER_COLORS.get(cname if cname != MIXED else "Dusty pink", (220, 130, 150))
        core, c_in, mid, out, tip = color_ramp(base, inten)
        if cname == MIXED:
            out = color_ramp(FLOWER_COLORS["Blush"], inten)[2]
            core = color_ramp(FLOWER_COLORS["Deep rose"], inten)[1]
        wc = wrap or WRAP_COLORS["Blush"]
        bc = bow or BOW_COLORS["Rose"]
        fc = flower or (232, 120, 150)
        return {"a": core, "b": c_in, "c": mid, "d": out, "e": tip,
                "G": (84, 138, 78), "g": (128, 172, 104), "Y": (246, 196, 48),
                "y": (204, 140, 30), "W": (250, 248, 240), "F": fc,
                "P": wc, "p": tuple(int(v * 0.78) for v in wc),
                "R": bc, "r": tuple(int(v * 0.8) for v in bc),
                "k": tuple(int(v * 0.6) for v in bc), "s": (130, 112, 120), "#": UI_TEXT}

    def _tile(self, surf, rect, icon_rows, colors, label, selected, hovered, enabled=True,
              cell=None, bright=False):
        pg = self.pg
        S = self.S
        r = pg.Rect(rect)
        if selected:
            self.pill(surf, r, (255, 255, 255, 30), S(9))
            self.outline(surf, r, UI_ACCENT + (255,), S(9), 2)
        else:
            self.pill(surf, r, UI_BTN_HOVER if (hovered and enabled) else UI_BTN, S(9))
        lab_h = S(18) if label else 0
        if cell is None:
            cell = max(2, min((r.w - S(14)) // len(icon_rows[0]),
                              (r.h - lab_h - S(14)) // len(icon_rows)))
        alpha = 255 if (selected or bright or (enabled and hovered)) else \
            (150 if enabled else 70)
        im = self.pix(icon_rows, colors, cell, alpha)
        surf.blit(im, im.get_rect(center=(r.centerx, r.y + (r.h - lab_h) // 2 + S(2))))
        if label:
            f = self.font(12, True)
            col = UI_TEXT if selected else (UI_DIM if enabled else (110, 96, 102))
            t = f.render(label, True, col)
            if t.get_width() > r.w - 6:
                t = self.font(10, True).render(label, True, col)
            surf.blit(t, t.get_rect(midbottom=(r.centerx, r.bottom - S(6))))

    def _brick_swatch(self, surf, rect, col, selected, hovered, enabled=True, mixed=None):
        pg = self.pg
        S = self.S
        r = pg.Rect(rect)
        c = col if enabled else tuple(int(v * 0.35) for v in col)
        if mixed:
            n = len(mixed)
            for i, mc in enumerate(mixed):
                pg.draw.rect(surf, mc, (r.x + i * r.w // n, r.y, r.w // n + 1, r.h))
        else:
            pg.draw.rect(surf, c, r)
        hi = tuple(min(255, int(v + (255 - v) * 0.4)) for v in (mixed[0] if mixed else c))
        lo = tuple(int(v * 0.62) for v in (mixed[-1] if mixed else c))
        pg.draw.rect(surf, hi, (r.x, r.y, r.w, 2))
        pg.draw.rect(surf, hi, (r.x, r.y, 2, r.h))
        pg.draw.rect(surf, lo, (r.x, r.bottom - 2, r.w, 2))
        pg.draw.rect(surf, lo, (r.right - 2, r.y, 2, r.h))
        st = max(3, r.w // 3)                    # the stud on top of the brick
        sr = pg.Rect(0, 0, st, st)
        sr.center = r.center
        pg.draw.rect(surf, hi, sr)
        pg.draw.rect(surf, lo, (sr.x + 1, sr.bottom - 1, sr.w - 1, 1))
        if selected:
            self.outline(surf, r.inflate(S(8), S(8)), UI_ACCENT + (255,), S(4), 2)
        elif hovered and enabled:
            self.outline(surf, r.inflate(S(6), S(6)), (255, 255, 255, 140), S(3), 1)

    def _swatches(self, surf, x, y, w, names, colors_of, current, prefix, hover, hits,
                  enabled=True, caption="Colour", mixed_of=None):
        S = self.S
        shown = current
        for n in names:
            if hover == (prefix, n):
                shown = n
        surf.blit(self.font(13).render(caption, True, UI_DIM), (x, y))
        t = self.font(13, True).render(shown if enabled else "—", True,
                                       UI_TEXT if enabled else UI_DIM)
        surf.blit(t, (x + w - t.get_width(), y))
        y += S(24)
        size = S(20)
        gap = (w - size) / max(1, len(names) - 1)
        for i, n in enumerate(names):
            r = self.pg.Rect(int(x + i * gap), y, size, size)
            mixed = mixed_of(n) if mixed_of else None
            self._brick_swatch(surf, r, colors_of(n), n == current and enabled,
                               hover == (prefix, n), enabled, mixed)
            if enabled:
                hits.append(((prefix, n), r.inflate(S(6), S(6))))
        return y + size

    def _tile_row(self, surf, x, y, w, items, h, hover, hits, gap=None):
        """items: (action, icon rows, colours, label, selected, enabled, cell)"""
        S = self.S
        gap = S(8) if gap is None else gap
        n = len(items)
        tw = (w - gap * (n - 1)) / n
        for i, item in enumerate(items):
            act, rows, cols, label, sel, en, cell = item[:7]
            r = self.pg.Rect(int(x + i * (tw + gap)), y, int(tw), h)
            self._tile(surf, r, rows, cols, label, sel, hover == act, en, cell,
                       bright=len(item) > 7 and item[7])
            if en:
                hits.append((act, r))
        return y + h

    def build_panel(self, D, building, hover, scroll, view_h, tab="Flowers"):
        """Design panel. Returns (surface, hits [(action, rect)], content height, scroll)."""
        pg = self.pg
        S = self.S
        W = self.panel_width()
        pad = S(20)
        cw = W - 2 * pad
        content = pg.Surface((W, S(1300)), pg.SRCALPHA)
        hits = []
        inten = D["intensity"]
        wc = WRAP_COLORS.get(D["wrap_color"], WRAP_COLORS["Cream"])
        bc = BOW_COLORS.get(D["bow_color"], BOW_COLORS["Rose"])
        first = D["kinds"][0] if D["kinds"] else "Roses"
        fcol = color_ramp(FLOWER_COLORS.get(D["colors"].get(first, "Pink"), (232, 120, 150))
                          if D["colors"].get(first) != MIXED else FLOWER_COLORS["Dusty pink"],
                          inten)[2]
        y = pad

        def heading(text, right=None):
            nonlocal y
            content.blit(self.pixel_text(text, max(2, S(2)), UI_ACCENT, False), (pad, y + S(2)))
            if right:
                t = self.font(13, True).render(right, True, UI_TEXT)
                content.blit(t, (W - pad - t.get_width(), y))
            y += S(22)

        # header
        content.blit(self.pixel_text("DESIGN", max(3, S(4)), UI_TEXT), (pad, y))
        close = pg.Rect(W - pad - S(30), y - S(4), S(30), S(30))
        self.pill(content, close, UI_BTN_HOVER if hover == ("close",) else UI_BTN, S(8))
        im = self.pix(PIX_ICONS["close"], {"#": UI_TEXT}, max(2, S(2)))
        content.blit(im, im.get_rect(center=close.center))
        hits.append((("close",), close))
        y += S(32)
        status = "Building your bouquet…" if building else "Pick your flowers, wrapping and bow"
        content.blit(self.font(13).render(status, True, UI_ACCENT if building else UI_DIM),
                     (pad, y))
        y += S(26)

        # tabs
        tab_cols = self.icon_colors(first, D["colors"].get(first, "Pink"), inten, wc, bc,
                                    fcol)
        n_tabs = len(self.TABS)
        tw = (cw - S(6) * (n_tabs - 1)) // n_tabs
        for i, name in enumerate(self.TABS):
            r = pg.Rect(pad + i * (tw + S(6)), y, tw, S(58))
            sel = name == tab
            if sel:
                self.pill(content, r, UI_ACCENT + (255,), S(9))
            else:
                self.pill(content, r, UI_BTN_HOVER if hover == ("tab", name) else UI_BTN, S(9))
            rows = PIX_ICONS["tab:" + name]
            rows = PIX_ICONS[rows] if isinstance(rows, str) else rows
            im = self.pix(rows, tab_cols, max(2, S(2)))
            content.blit(im, im.get_rect(midtop=(r.centerx, r.y + S(7))))
            t = self.font(12, True).render(name, True, (40, 16, 26) if sel else UI_TEXT)
            content.blit(t, t.get_rect(midbottom=(r.centerx, r.bottom - S(5))))
            hits.append((("tab", name), r))
        y += S(58) + S(18)

        if tab == "Presets":
            heading("PRESETS", "Tap one to start")
            names = list(PRESETS)
            for row in range(0, len(names), 2):
                items = []
                for name in names[row:row + 2]:
                    rows, cols = preset_icon(PRESETS[name])
                    items.append((("preset", name), rows, cols, name,
                                  D == PRESETS[name], True, None, True))
                y = self._tile_row(content, pad, y, cw, items, S(126), hover, hits) + S(8)
            y += S(12)

        elif tab == "Flowers":
            heading("FLOWERS", f"{len(D['kinds'])} chosen")
            names = list(FLOWER_KINDS) + ["Baby's breath"]
            items = []
            for name in names:
                if name == "Baby's breath":
                    sel = D["babys_breath"]
                    cols = self.icon_colors("Roses", "White", inten)
                    act = ("babys",)
                    label = "Baby's breath"
                else:
                    sel = name in D["kinds"]
                    cols = self.icon_colors(name, D["colors"].get(name, FLOWER_KINDS[name][0]),
                                            inten)
                    act = ("kind", name)
                    label = name
                items.append((act, PIX_ICONS[name], cols, label, sel, True, None))
            y = self._tile_row(content, pad, y, cw, items[:3], S(92), hover, hits) + S(8)
            y = self._tile_row(content, pad, y, cw, items[3:], S(92), hover, hits) + S(20)

            for kind in D["kinds"]:
                cur = D["colors"].get(kind, FLOWER_KINDS[kind][0])
                y = self._swatches(
                    content, pad, y, cw, FLOWER_SWATCHES,
                    lambda n: color_ramp(FLOWER_COLORS.get(n, (200, 120, 140)), inten)[2],
                    cur, "color:" + kind, hover, hits, True, kind,
                    lambda n: ([color_ramp(FLOWER_COLORS[c], inten)[2] for c in MIXED_SET]
                               if n == MIXED else None)) + S(16)

            heading("COLOUR INTENSITY", f"{int(round(inten * 100))}%")
            n_blocks = 20
            bw_ = (cw - S(4) * (n_blocks - 1)) / n_blocks
            lit = int(round(inten * n_blocks))
            for i in range(n_blocks):
                r = pg.Rect(int(pad + i * (bw_ + S(4))), y + S(4), int(bw_), S(14))
                c = UI_ACCENT if i < lit else (70, 56, 64)
                pg.draw.rect(content, c, r)
                pg.draw.rect(content, tuple(min(255, v + 40) for v in c), (r.x, r.y, r.w, 2))
            kx = int(pad + inten * cw)
            knob = pg.Rect(0, 0, S(12), S(24))
            knob.center = (min(max(kx, pad + S(6)), W - pad - S(6)), y + S(11))
            pg.draw.rect(content, (255, 255, 255), knob)
            pg.draw.rect(content, UI_ACCENT, knob, 2)
            hits.append((("intensity",), pg.Rect(pad - S(10), y - S(4), cw + S(20), S(30))))
            y += S(28)
            t1 = self.font(12).render("Soft", True, UI_DIM)
            t2 = self.font(12).render("Vivid", True, UI_DIM)
            content.blit(t1, (pad, y))
            content.blit(t2, (W - pad - t2.get_width(), y))
            y += S(26)

            heading("BOUQUET SIZE")
            items = []
            for i, name in enumerate(SIZES):
                cell = max(2, S(2 + i * 0.75))
                cols = self.icon_colors(first, "Pink", inten, wc, bc, fcol)
                items.append((("size", name), PIX_ICONS["Paper"], cols, name, D["size"] == name,
                              True, cell))
            y = self._tile_row(content, pad, y, cw, items, S(90), hover, hits) + S(22)

        elif tab == "Wrapping":
            heading("WRAPPING STYLE")
            cols = self.icon_colors(first, "Pink", inten, wc, bc, fcol)
            items = [(("wrap_style", n), PIX_ICONS[n], cols, n, D["wrap_style"] == n, True, None)
                     for n in WRAP_STYLES]
            y = self._tile_row(content, pad, y, cw, items, S(92), hover, hits) + S(20)
            wrap_on = D["wrap_style"] != "None"
            heading("TEXTURE")
            items = []
            for n in WRAP_TEXTURES:
                rows = []
                for yy in range(8):
                    row = ""
                    for xx in range(8):
                        if n == "Two-tone":
                            on = yy < 4
                        elif n == "Stripes":
                            on = xx % 2 == 0
                        elif n == "Dots":
                            on = (xx % 4 == 1 and yy % 4 == 1) or (xx % 4 == 3 and yy % 4 == 3)
                        elif n == "Speckle":
                            on = (xx * 7 + yy * 13) % 9 == 0
                        else:
                            on = False
                        row += "p" if on else "P"
                    rows.append(row)
                c2 = {"P": wc, "p": _mix(wc, (255, 255, 255), 0.55) if sum(wc) < 400
                      else _mix(wc, (70, 40, 50), 0.4)}
                items.append((("wrap_tex", n), rows, c2, n, D["wrap_texture"] == n and wrap_on,
                              wrap_on, None))
            y = self._tile_row(content, pad, y, cw, items, S(78), hover, hits, S(6)) + S(20)
            heading("COLOUR")
            y -= S(22)
            y = self._swatches(content, pad, y, cw, list(WRAP_COLORS), lambda n: WRAP_COLORS[n],
                               D["wrap_color"], "wrap_color", hover, hits, wrap_on,
                               caption="") + S(24)

        else:   # Bow
            heading("RIBBON & BOW")
            cols = self.icon_colors(first, "Pink", inten, wc, bc, fcol)
            items = [(("bow_style", n), PIX_ICONS["bow:" + n], cols, n, D["bow_style"] == n,
                      True, None) for n in BOW_STYLES]
            y = self._tile_row(content, pad, y, cw, items, S(92), hover, hits) + S(20)
            heading("COLOUR")
            y -= S(22)
            y = self._swatches(content, pad, y, cw, list(BOW_COLORS), lambda n: BOW_COLORS[n],
                               D["bow_color"], "bow_color", hover, hits,
                               D["bow_style"] != "None", caption="") + S(24)

        # footer buttons
        bw = (cw - S(10)) // 2
        for i, (act, text, primary) in enumerate(((("surprise",), "Surprise me", True),
                                                  (("reset",), "Reset", False))):
            r = pg.Rect(pad + i * (bw + S(10)), y, bw, S(40))
            if primary:
                self.pill(content, r, (250, 172, 194, 255) if hover == act else UI_ACCENT + (255,),
                          S(9))
            else:
                self.pill(content, r, UI_BTN_HOVER if hover == act else UI_BTN, S(9))
                self.outline(content, r, (255, 255, 255, 40), S(9))
            t = self.font(14, True).render(text, True, (40, 16, 26) if primary else UI_TEXT)
            content.blit(t, t.get_rect(center=r.center))
            hits.append((act, r))
        y += S(40) + pad
        content_h = y

        vh = min(view_h, content_h)
        scroll = max(0, min(scroll, content_h - vh))
        surf = pg.Surface((W, vh), pg.SRCALPHA)
        self.pill(surf, (0, 0, W, vh), UI_PANEL, S(18))
        surf.blit(content, (0, -scroll))
        self.outline(surf, (0, 0, W, vh), UI_LINE, S(18))
        if content_h > vh:
            bar_h = max(S(30), int(vh * vh / content_h))
            by = int((vh - bar_h) * scroll / (content_h - vh))
            pg.draw.rect(surf, (255, 255, 255, 70), (W - S(7), by + S(6), S(3), bar_h - S(12)))
        hits = [(a, r.move(0, -scroll)) for a, r in hits
                if r.bottom - scroll > 0 and r.top - scroll < vh]
        return surf, hits, content_h, scroll

    def build_loading(self, msg, frac):
        pg = self.pg
        S = self.S
        W, H = S(420), S(120)
        surf = pg.Surface((W, H), pg.SRCALPHA)
        t = self.pixel_text("VOXEL BOUQUET", max(2, S(4)), UI_TEXT)
        surf.blit(t, t.get_rect(center=(W // 2, S(24))))
        rose = self.pix(PIX_ICONS["Roses"], self.icon_colors("Roses", "Mixed pinks", 0.5),
                        max(2, S(2)))
        surf.blit(rose, rose.get_rect(midright=(W // 2 - t.get_width() // 2 - S(10), S(24))))
        t = self.font(14).render(msg, True, UI_DIM)
        surf.blit(t, t.get_rect(center=(W // 2, S(62))))
        self.pill(surf, (S(60), S(88), W - S(120), S(6)), (255, 255, 255, 30))
        self.pill(surf, (S(60), S(88), max(S(6), int((W - S(120)) * frac)), S(6)), UI_ACCENT)
        return surf


def window_icon(pygame):
    """A tiny pixel rose for the title bar."""
    art = ["....GG....", "..PPPPPP..", ".PPRRRRPP.", ".PRRPPRRP.", ".PRPRRPRP.",
           ".PRRPPRRP.", "..PRRRRP..", "...PPPP...", "..L.GG.L..", "...LGGL...",
           "....GG....", "....GG...."]
    cols = {"P": (240, 150, 170), "R": (190, 50, 85), "G": (80, 140, 80), "L": (120, 170, 100)}
    s = pygame.Surface((10, 12), pygame.SRCALPHA)
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch in cols:
                s.set_at((x, y), cols[ch] + (255,))
    return pygame.transform.scale(s, (40, 48))


# =============================================================================
#  APPLICATION
# =============================================================================
def parse_args():
    ap = argparse.ArgumentParser(description="Voxel Bouquet - a 3D brick-built flower bouquet")
    ap.add_argument("--text", default=TAG_DEFAULT_TEXT, help="message on the tag")
    ap.add_argument("--no-tag", action="store_true", help="start without the tag")
    ap.add_argument("--speed", type=float, default=ROTATION_SPEED_DEG,
                    help="rotation speed in degrees per second")
    ap.add_argument("--size", default=f"{WINDOW_SIZE[0]}x{WINDOW_SIZE[1]}")
    ap.add_argument("--fullscreen", action="store_true", help="start in fullscreen")
    ap.add_argument("--maximized", action="store_true", help="start maximised")
    return ap.parse_args()


def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def translate(p):
    m = np.eye(4)
    m[:3, 3] = p
    return m


def rot4(axis, a):
    c, s_ = math.cos(a), math.sin(a)
    m = np.eye(4)
    if axis == "z":
        m[:2, :2] = [[c, -s_], [s_, c]]
    else:
        m[1:3, 1:3] = [[c, -s_], [s_, c]]
    return m


def main():
    import warnings
    import pygame
    import moderngl

    args = parse_args()
    W, H = (int(v) for v in args.size.lower().split("x"))
    pygame.init()
    pygame.display.set_caption("Voxel Bouquet")
    try:
        pygame.display.set_icon(window_icon(pygame))
    except Exception:
        pass
    gl = pygame.display.gl_set_attribute
    gl(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    gl(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    gl(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    if sys.platform == "darwin":
        gl(pygame.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG, True)
    gl(pygame.GL_DEPTH_SIZE, 24)
    flags = pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE
    try:
        gl(pygame.GL_MULTISAMPLEBUFFERS, 1)
        gl(pygame.GL_MULTISAMPLESAMPLES, MSAA_SAMPLES)
        pygame.display.set_mode((W, H), flags, vsync=1)
    except Exception:
        gl(pygame.GL_MULTISAMPLEBUFFERS, 0)
        gl(pygame.GL_MULTISAMPLESAMPLES, 0)
        pygame.display.set_mode((W, H), flags)
    ctx = moderngl.create_context()
    to_bytes = getattr(pygame.image, "tobytes", None) or pygame.image.tostring

    # ---------------------------------------------------------- window helpers
    win = None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            win = pygame.Window.from_display_module()
            win.resizable = True
            win.minimum_size = MIN_WINDOW
    except Exception:
        win = None
    try:
        desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
    except Exception:
        desk_w, desk_h = 1920, 1080
    full = {"on": False}

    def resize_window(factor):
        if win is None or full["on"]:
            return
        cw, ch = pygame.display.get_window_size()
        try:
            win.size = (int(min(max(cw * factor, MIN_WINDOW[0]), desk_w * 0.98)),
                        int(min(max(ch * factor, MIN_WINDOW[1]), desk_h * 0.92)))
            win.position = pygame.WINDOWPOS_CENTERED
        except Exception:
            pass

    def toggle_fullscreen():
        try:
            if win is not None:
                win.set_windowed() if full["on"] else win.set_fullscreen(desktop=True)
            else:
                pygame.display.toggle_fullscreen()
            full["on"] = not full["on"]
        except Exception:
            pass

    def toggle_maximize():
        if win is None or full["on"]:
            return
        try:
            cw, ch = pygame.display.get_window_size()
            win.restore() if (cw >= desk_w * 0.9 and ch >= desk_h * 0.8) else win.maximize()
        except Exception:
            pass

    # ---------------------------------------------------------- loading screen
    ui = UI(pygame)
    ov = Overlay(ctx)

    def loading(msg, frac):
        ui.scale = max(0.8, min(1.5, min(W / 1280, H / 820)))
        surf = ui.build_loading(msg, frac)
        ov.upload("loading", surf, to_bytes)
        ctx.screen.use()
        ctx.viewport = (0, 0, W, H)
        ctx.clear(0, 0, 0, 1)
        ov.draw("loading", ((W - surf.get_width()) // 2, (H - surf.get_height()) // 2), (W, H))
        pygame.display.flip()
        pygame.event.pump()

    steps = iter([("Arranging the flowers…", 0.15), ("Assembling the bricks…", 0.6)])

    def log(m):
        try:
            msg, fr = next(steps)
            loading(msg, fr)
        except StopIteration:
            pass
    import threading
    design = copy_design(DEFAULT_DESIGN)
    loading("Opening the box…", 0.05)
    scene = build_scene(design, log=log)
    loading("Wrapping it up…", 0.9)
    rend = Renderer(ctx, scene)

    # ---------------------------------------------------------- tag state
    tag = {}

    def set_text(text):
        info = make_tag(scene, text)
        rend.set_part("tag", info["data"])
        tag.update(info)
    set_text(args.text)
    committed_text = tag["text"]

    # ---------------------------------------------------------- design + rebuilds
    view = {k: (np.array(scene[k], float) if k == "center" else float(scene[k]))
            for k in ("center", "cam_dist", "width", "height", "radius")}
    built_design = copy_design(design)
    builder = {"job": None, "design": None, "pool": None}
    design_changed_t = None
    try:                                     # separate process: no stutter while building
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor
        builder["pool"] = ProcessPoolExecutor(max_workers=1,
                                              mp_context=mp.get_context("spawn"))
        builder["pool"].submit(int, 0)       # warm the helper up in the background
    except Exception:
        builder["pool"] = None

    class _ThreadJob:                        # fallback when processes are unavailable
        def __init__(self, d):
            self._r, self._e = None, None
            self._t = threading.Thread(target=self._run, args=(d,), daemon=True)
            self._t.start()

        def _run(self, d):
            try:
                self._r = _build_job(d)
            except Exception as ex:
                self._e = ex

        def done(self):
            return not self._t.is_alive()

        def result(self):
            if self._e:
                raise self._e
            return self._r

    def start_build(d):
        builder["design"] = d
        job = None
        if builder["pool"] is not None:
            try:
                job = builder["pool"].submit(_build_job, d)
            except Exception:
                builder["pool"] = None
        builder["job"] = job or _ThreadJob(d)

    panel_open = False
    panel_t = 0.0
    panel_tab = "Presets"
    panel_scroll = 0
    panel_hits, panel_pos, panel_h = [], (0, 0), 0
    panel_key = None
    slider_drag = False

    # ---------------------------------------------------------- app state
    st = {"paused": False, "speed": args.speed, "tag_on": not args.no_tag,
          "tag_t": 0.0 if args.no_tag else 1.0}
    direction = 1.0
    shadows = True
    yaw = math.radians(START_YAW_DEG)
    pitch = 0.0
    zoom = 1.0
    dragging = False
    drag_moved = False
    last = (0, 0)
    last_click = 0.0
    closeup = False
    focus = np.zeros(3)
    dist_mul = 1.0
    now0 = time.perf_counter()
    tag_anim = {"mode": "idle" if not args.no_tag else "hidden", "t0": now0}
    swing = {"t0": now0, "amp": 0.0}
    help_open = False
    editing = False
    edit_buf = ""
    edit_dirty_t = None
    restore_closeup = False
    swallow = ""
    last_input = now0
    bar_alpha = 1.0
    toast = {"text": "Press Enter to write your own message", "t0": now0, "dur": 5.0}
    toast_built = None
    bar_key = None
    bar_hits, bar_pos = [], (0, 0)
    dlg_hits, dlg_pos = [], (0, 0)
    tip_key = None
    help_key = None
    hover = None
    cursor_visible = True

    if args.fullscreen:
        toggle_fullscreen()
    elif args.maximized:
        toggle_maximize()

    def show_toast(text, dur=1.6):
        toast.update(text=text, t0=time.perf_counter(), dur=dur)

    def set_tag(on):
        nonlocal closeup
        if on == st["tag_on"]:
            return
        st["tag_on"] = on
        tag_anim.update(mode="in" if on else "out", t0=time.perf_counter())
        if on:
            swing.update(t0=time.perf_counter(), amp=math.radians(16))
        else:
            closeup = False
        show_toast("Tag added" if on else "Tag removed")

    def open_editor():
        nonlocal editing, edit_buf, restore_closeup, closeup, panel_open
        panel_open = False
        editing = True
        edit_buf = "" if tag["text"] == clean_name(TAG_DEFAULT_TEXT) else tag["text"]
        restore_closeup = closeup
        closeup = True
        set_tag(True)
        pygame.key.start_text_input()

    def close_editor(apply):
        nonlocal editing, committed_text, closeup, edit_dirty_t
        editing = False
        edit_dirty_t = None
        pygame.key.stop_text_input()
        closeup = restore_closeup
        if apply and clean_name(edit_buf):
            set_text(edit_buf)
            committed_text = tag["text"]
            swing.update(t0=time.perf_counter(), amp=math.radians(9))
            show_toast("Message updated")
        elif tag["text"] != committed_text:
            set_text(committed_text)

    def toggle_panel():
        nonlocal panel_open, closeup
        panel_open = not panel_open
        if panel_open:
            closeup = False

    def panel_action(act, mx=None):
        nonlocal design, design_changed_t, panel_open, slider_drag, panel_tab, panel_scroll
        d = copy_design(design)
        kind = act[0]
        if kind == "close":
            panel_open = False
            return
        if kind == "tab":
            panel_tab, panel_scroll = act[1], 0
            return
        if kind == "preset":
            d = copy_design(PRESETS[act[1]])
            show_toast(act[1])
        if kind.startswith("color:"):
            kind = "color"
            act = ("color", act[0][6:], act[1])
        if kind == "kind":
            if act[1] in d["kinds"]:
                if len(d["kinds"]) == 1:
                    show_toast("Keep at least one kind of flower")
                    return
                d["kinds"].remove(act[1])
            else:
                d["kinds"].append(act[1])
        elif kind == "babys":
            d["babys_breath"] = not d["babys_breath"]
        elif kind == "color":
            d["colors"][act[1]] = act[2]
        elif kind == "intensity":
            slider_drag = True
            return
        elif kind == "size":
            d["size"] = act[1]
        elif kind == "wrap_style":
            d["wrap_style"] = act[1]
        elif kind == "wrap_tex":
            d["wrap_texture"] = act[1]
        elif kind == "wrap_color":
            d["wrap_color"] = act[1]
        elif kind == "bow_style":
            d["bow_style"] = act[1]
        elif kind == "bow_color":
            d["bow_color"] = act[1]
        elif kind == "surprise":
            d = random_design()
            show_toast("Surprise!")
        elif kind == "reset":
            d = copy_design(DEFAULT_DESIGN)
            show_toast("Back to the original bouquet")
        if d != design:
            design = d
            design_changed_t = time.perf_counter()

    def set_intensity_from_mouse(mx):
        nonlocal design, design_changed_t
        for act, r in panel_hits:
            if act == ("intensity",):
                x0 = panel_pos[0] + r.x + ui.S(10)
                w = r.w - ui.S(20)
                v = round(float(np.clip((mx - x0) / max(w, 1), 0, 1)), 2)
                if v != design["intensity"]:
                    design = copy_design(design)
                    design["intensity"] = v
                    design_changed_t = time.perf_counter()

    def action(ident):
        nonlocal direction, closeup, help_open, zoom, pitch, yaw
        if ident == "pause":
            st["paused"] = not st["paused"]
            show_toast("Paused" if st["paused"] else "Playing")
        elif ident == "slower":
            st["speed"] = max(0.0, st["speed"] - 4.0)
        elif ident == "faster":
            st["speed"] = min(180.0, st["speed"] + 4.0)
        elif ident == "reverse":
            direction = -direction
            show_toast("Direction reversed")
        elif ident == "tag":
            set_tag(not st["tag_on"])
        elif ident == "write":
            open_editor()
        elif ident == "closeup":
            if not st["tag_on"]:
                set_tag(True)
            closeup = not closeup
        elif ident == "full":
            toggle_fullscreen()
        elif ident == "help":
            help_open = not help_open
        elif ident == "design":
            toggle_panel()

    clock = pygame.time.Clock()
    t_prev = time.perf_counter()
    running = True
    while running:
        now = time.perf_counter()
        dt = min(now - t_prev, 0.1)
        t_prev = now
        ui.scale = max(0.8, min(1.5, min(W / 1280, H / 820)))

        for e in pygame.event.get():
            if e.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN,
                          pygame.MOUSEWHEEL):
                last_input = now
            if e.type == pygame.QUIT:
                running = False

            # ---------------- message dialog
            elif editing and e.type == pygame.TEXTINPUT:
                txt = e.text
                if swallow and txt.lower() == swallow:
                    txt = ""
                swallow = ""
                for ch in txt.upper():
                    if len(edit_buf) >= TAG_MAX_CHARS:
                        break
                    if ch == " ":
                        if edit_buf and not edit_buf.endswith(" "):
                            edit_buf += " "
                    elif ch in PIXEL_FONT:
                        edit_buf += ch
                edit_dirty_t = now
            elif editing and e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    close_editor(True)
                elif e.key == pygame.K_ESCAPE:
                    close_editor(False)
                elif e.key == pygame.K_BACKSPACE:
                    edit_buf = edit_buf[:-1]
                    edit_dirty_t = now
            elif editing and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mx, my = e.pos[0] - dlg_pos[0], e.pos[1] - dlg_pos[1]
                for ident, r in dlg_hits:
                    if r.collidepoint(mx, my):
                        close_editor(ident == "apply")

            # ---------------- keys
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if help_open and k in (pygame.K_ESCAPE, pygame.K_h, pygame.K_SLASH):
                    help_open = False
                elif panel_open and k == pygame.K_ESCAPE:
                    panel_open = False
                elif k == pygame.K_ESCAPE:
                    if full["on"]:
                        toggle_fullscreen()
                    elif closeup:
                        closeup = False
                elif k == pygame.K_q:
                    running = False
                elif k == pygame.K_TAB:
                    action("tag")
                elif k == pygame.K_d:
                    action("design")
                elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e):
                    swallow = (e.unicode or "").lower() if k == pygame.K_e else ""
                    action("write")
                elif k == pygame.K_SPACE:
                    action("pause")
                elif k in (pygame.K_RIGHT, pygame.K_UP, pygame.K_PLUS, pygame.K_EQUALS,
                           pygame.K_KP_PLUS):
                    action("faster")
                elif k in (pygame.K_LEFT, pygame.K_DOWN, pygame.K_MINUS, pygame.K_KP_MINUS):
                    action("slower")
                elif k == pygame.K_r:
                    action("reverse")
                elif k in (pygame.K_c, pygame.K_t):
                    action("closeup")
                elif k in (pygame.K_f, pygame.K_F11):
                    toggle_fullscreen()
                elif k in (pygame.K_m, pygame.K_F10):
                    toggle_maximize()
                elif k == pygame.K_RIGHTBRACKET:
                    resize_window(1.15)
                elif k == pygame.K_LEFTBRACKET:
                    resize_window(1 / 1.15)
                elif k == pygame.K_s:
                    shadows = not shadows
                    show_toast("Shadows on" if shadows else "Shadows off")
                elif k in (pygame.K_h, pygame.K_SLASH):
                    help_open = not help_open
                elif k in (pygame.K_0, pygame.K_HOME):
                    zoom, pitch, closeup = 1.0, 0.0, False
                    yaw = math.radians(START_YAW_DEG)

            # ---------------- mouse
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and panel_t > 0.5 and \
                    pygame.Rect(panel_pos, (ui.panel_width(), panel_h)).collidepoint(e.pos):
                mx, my = e.pos[0] - panel_pos[0], e.pos[1] - panel_pos[1]
                for act, r in panel_hits:
                    if r.collidepoint(mx, my):
                        panel_action(act)
                        if act == ("intensity",):
                            set_intensity_from_mouse(e.pos[0])
                        break
            elif e.type == pygame.MOUSEWHEEL and panel_t > 0.5 and \
                    pygame.Rect(panel_pos, (ui.panel_width(), panel_h)).collidepoint(
                        pygame.mouse.get_pos()):
                panel_scroll = max(0, panel_scroll - e.y * ui.S(40))
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                hit = None
                if bar_alpha > 0.3 and not help_open:
                    mx, my = e.pos[0] - bar_pos[0], e.pos[1] - bar_pos[1]
                    for ident, r, _ in bar_hits:
                        if r.collidepoint(mx, my):
                            hit = ident
                if hit:
                    action(hit)
                elif help_open:
                    help_open = False
                else:
                    if now - last_click < 0.35:
                        zoom, pitch, closeup = 1.0, 0.0, False
                    last_click = now
                    dragging, drag_moved, last = True, False, e.pos
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                dragging = False
                slider_drag = False
            elif e.type == pygame.MOUSEMOTION:
                if slider_drag:
                    set_intensity_from_mouse(e.pos[0])
                elif dragging:
                    dx, dy = e.pos[0] - last[0], e.pos[1] - last[1]
                    last = e.pos
                    yaw += dx * 0.008
                    pitch = float(np.clip(pitch + dy * 0.25, -30, 60))
                    drag_moved = True
            elif e.type == pygame.MOUSEWHEEL and not editing:
                zoom = float(np.clip(zoom * (1.1 ** e.y), 0.5, 6.0))

        # ---------------- window size (any resize method)
        nw, nh = pygame.display.get_window_size()
        if (nw, nh) != (W, H):
            W, H = nw, nh
            bar_key = None
            help_key = None
        if W < 2 or H < 2:
            clock.tick(15)
            continue

        # ---------------- live tag preview while typing
        if editing and edit_dirty_t is not None and now - edit_dirty_t > 0.08:
            edit_dirty_t = None
            set_text(edit_buf if clean_name(edit_buf) else committed_text)

        # ---------------- background rebuilds of the bouquet design
        job = builder["job"]
        if job is not None and job.done():
            builder["job"] = None
            try:
                new_scene = job.result()
                built_design = builder["design"]
                scene = new_scene
                rend.scene = scene
                rend.set_part("bouquet", scene["parts"]["bouquet"])
                set_text(tag["text"])                  # re-hang the tag on the new bow
            except Exception:
                if builder["pool"] is not None and not isinstance(job, _ThreadJob):
                    builder["pool"] = None                 # helper process unavailable:
                    start_build(builder["design"])         # build in a thread instead
                else:
                    show_toast("Could not build that design")
                    built_design = copy_design(design)
        if builder["job"] is None and design != built_design and \
                (design_changed_t is None or now - design_changed_t > 0.12) and not slider_drag:
            start_build(copy_design(design))
        a_v = min(1.0, dt * 4.0)
        for k_ in ("cam_dist", "width", "height", "radius"):
            view[k_] += (float(scene[k_]) - view[k_]) * a_v
        view["center"] = view["center"] + (np.array(scene["center"]) - view["center"]) * a_v

        # ---------------- tag animation (unfurl / shrink + pendulum swing)
        ta = now - tag_anim["t0"]
        if tag_anim["mode"] == "in":
            u = min(1.0, ta / 0.75)
            tag_scale = max(0.0, ease_out_back(u))
            st["tag_t"] = u
            if u >= 1.0:
                tag_anim["mode"] = "idle"
        elif tag_anim["mode"] == "out":
            u = min(1.0, ta / 0.38)
            tag_scale = (1.0 - u) ** 2
            st["tag_t"] = 1.0 - u
            if u >= 1.0:
                tag_anim["mode"] = "hidden"
        elif tag_anim["mode"] == "hidden":
            tag_scale, st["tag_t"] = 0.0, 0.0
        else:
            tag_scale, st["tag_t"] = 1.0, 1.0
        sw_t = now - swing["t0"]
        ang = swing["amp"] * math.exp(-2.2 * sw_t) * math.sin(7.0 * sw_t)
        ang2 = swing["amp"] * 0.45 * math.exp(-2.0 * sw_t) * math.sin(5.3 * sw_t + 0.8)
        part_models = {"bouquet": np.eye(4), "tag": None}
        if tag_scale > 0.002:
            pv = tag["pivot"]
            sm = np.eye(4)
            sm[:3, :3] *= tag_scale
            part_models["tag"] = translate(pv) @ rot4("z", ang) @ rot4("x", ang2) @ sm @ \
                translate(-pv)

        # ---------------- camera
        if closeup and st["tag_on"]:
            goal_yaw = math.radians(-12.0)
            d = math.atan2(math.sin(goal_yaw - yaw), math.cos(goal_yaw - yaw))
            yaw += d * min(1.0, dt * 3.0)
            tw, th = tag["size"]
            goal_focus = rot_y(yaw) @ tag["center"]
            goal_dist = float(np.clip(0.13 * max(tw / 12.0, th / 4.0), 0.12, 0.42))
            if editing:                       # leave room for the dialog above
                goal_focus = goal_focus + np.array([0, th * 0.9 + 2.2, 0]) * 0.55
        else:
            if not st["paused"] and not dragging:
                yaw += math.radians(st["speed"]) * direction * dt
            goal_focus = np.zeros(3)
            goal_dist = 1.0
        a = min(1.0, dt * 3.5)
        focus = focus + (goal_focus - focus) * a
        dist_mul = dist_mul + (goal_dist - dist_mul) * a

        panel_t += ((1.0 if panel_open else 0.0) - panel_t) * min(1.0, dt * 9.0)
        if abs(panel_t - round(panel_t)) < 0.002:
            panel_t = float(round(panel_t))
        pw_px = (ui.panel_width() + ui.S(24)) * panel_t
        rend.render(ctx.screen, (W, H), yaw, pitch, zoom, focus, dist_mul, part_models,
                    shadows=shadows, view=view, shift_x=-pw_px / W)

        # ---------------- interface
        idle = now - last_input
        want_bar = 1.0 if (idle < UI_HIDE_AFTER or help_open or editing or panel_open) else 0.0
        bar_alpha += (want_bar - bar_alpha) * min(1.0, dt * (6.0 if want_bar else 2.5))
        if editing:
            bar_alpha = min(bar_alpha, 0.0)
        mx, my = pygame.mouse.get_pos()
        hover = None
        if bar_alpha > 0.3 and not help_open and not editing:
            for ident, r, tip in bar_hits:
                if r.collidepoint(mx - bar_pos[0], my - bar_pos[1]):
                    hover = ident
        key = (round(st["speed"]), st["paused"], st["tag_on"], round(st["tag_t"], 2), hover,
               ui.scale)
        if key != bar_key:
            bar_key = key
            surf, bar_hits = ui.build_bar(st, hover)
            ov.upload("bar", surf, to_bytes)
        bw_ = ov.layers["bar"].size
        bar_pos = (max(ui.S(12), int((W - pw_px - bw_[0]) // 2)), H - bw_[1] - ui.S(20))
        ov.draw("bar", bar_pos, (W, H), bar_alpha)
        # tooltip
        tip = next((t for i, r, t in bar_hits if i == hover and t), None)
        if tip:
            if tip != tip_key:
                tip_key = tip
                ov.upload("tip", ui.build_tooltip(tip), to_bytes)
            tw = ov.layers["tip"].size[0]
            ov.draw("tip", (int(np.clip(mx - tw // 2, 8, W - tw - 8)),
                            bar_pos[1] - ui.S(40)), (W, H), bar_alpha)
        # toast
        tt = now - toast["t0"]
        if toast["text"] and tt < toast["dur"] + 0.45:
            if toast_built != (toast["text"], ui.scale):
                toast_built = (toast["text"], ui.scale)
                ov.upload("toast", ui.build_toast(toast["text"]), to_bytes)
            al = min(1.0, tt / 0.2) * (1.0 - max(0.0, tt - toast["dur"]) / 0.45)
            tw = ov.layers["toast"].size[0]
            ov.draw("toast", (int((W - pw_px - tw) // 2), ui.S(26) + int((1 - min(1, tt / 0.2)) * -12)),
                    (W, H), al)
        # design panel
        if panel_t > 0.01:
            mxp, myp = mx - panel_pos[0], my - panel_pos[1]
            phover = None
            for act, r in panel_hits:
                if r.collidepoint(mxp, myp):
                    phover = act
            building = builder["job"] is not None or design != built_design
            view_h = H - 2 * ui.S(16)
            pkey = (repr(design), building, phover, panel_scroll, view_h, ui.scale, panel_tab)
            if pkey != panel_key:
                panel_key = pkey
                surf, panel_hits, content_h, panel_scroll = ui.build_panel(
                    design, building, phover, panel_scroll, view_h, panel_tab)
                panel_h = surf.get_height()
                ov.upload("panel", surf, to_bytes)
            pw = ui.panel_width()
            panel_pos = (int(W - ui.S(16) - pw * panel_t - ui.S(16) * (1 - panel_t)), ui.S(16))
            ov.draw("panel", panel_pos, (W, H), min(1.0, panel_t * 1.4))

        # help
        if help_open:
            if help_key != ui.scale:
                help_key = ui.scale
                ov.upload("help", ui.build_help(), to_bytes)
            hw, hh = ov.layers["help"].size
            ov.draw("help", ((W - hw) // 2, max(10, (H - hh) // 2 - ui.S(30))), (W, H))
        # dialog
        if editing:
            caret = int(now * 2) % 2 == 0
            dh = None
            for ident, r in dlg_hits:
                if r.collidepoint(mx - dlg_pos[0], my - dlg_pos[1]):
                    dh = ident
            surf, dlg_hits = ui.build_dialog(edit_buf, caret, dh)
            ov.upload("dialog", surf, to_bytes)
            dlg_pos = ((W - surf.get_width()) // 2, ui.S(30))
            ov.draw("dialog", dlg_pos, (W, H))

        # hide the mouse pointer when the interface has faded (nice for recording)
        want_cursor = bar_alpha > 0.05 or dragging or help_open or editing or panel_open
        if want_cursor != cursor_visible:
            cursor_visible = want_cursor
            pygame.mouse.set_visible(want_cursor)

        pygame.display.flip()
        clock.tick(TARGET_FPS)

    if builder["pool"] is not None:
        try:
            builder["pool"].shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass
    pygame.quit()


if __name__ == "__main__":
    main()
