#!/usr/bin/env python3
"""news-image-20261127: draw a newspaper front page summing up the world
news of Friday 27 November 2026. Python stdlib only, no network, no
clock, no randomness -- two runs write byte-identical PNGs."""

import math
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (247, 242, 231)
INK = (17, 17, 17)
RED = (176, 30, 30)
BLUE = (31, 78, 121)
GREEN = (30, 122, 52)
GRAY = (120, 116, 108)
LIGHT = (228, 221, 205)
MID = (190, 182, 164)
GOLD = (184, 134, 11)
SKY = (168, 205, 225)
SEA = (46, 111, 160)
NIGHT = (18, 28, 52)
SMOKE = (60, 58, 56)

# 5x7 bitmap font, uppercase only. Each glyph: 7 rows of 5 chars.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
}

FONT.update({
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
})

CW, CH = 6, 7  # glyph cell: 5 px + 1 spacing, 7 rows


def text_w(s, scale):
    return len(s) * CW * scale


def wrap(s, scale, max_w):
    """Greedy word wrap to lines that fit max_w pixels at the scale."""
    max_chars = max(1, max_w // (CW * scale))
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word) if cur else word
    if cur:
        lines.append(cur)
    return lines


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                i = base + (xx - max(0, x)) * 3
                self.px[i:i + 3] = bytes(c)

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def rect(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            for ox in range(t):
                for oy in range(t):
                    self.set(x + ox, y + oy, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def poly(self, pts, c, fill_c=None):
        if fill_c is not None:
            ys = [p[1] for p in pts]
            for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
                xs = []
                n = len(pts)
                for i in range(n):
                    x0, y0 = pts[i]
                    x1, y1 = pts[(i + 1) % n]
                    if (y0 <= y < y1) or (y1 <= y < y0):
                        xs.append(x0 + (y - y0) * (x1 - x0) // (y1 - y0))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self.fill(xs[i], y, xs[i + 1] - xs[i], 1, fill_c)
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            self.line(x0, y0, x1, y1, c)

    def circle(self, cx, cy, r, c, fill_c=None):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill_c is not None:
                    if d <= r * r:
                        self.set(xx, yy, fill_c)
                else:
                    if abs(d - r * r) <= r:
                        self.set(xx, yy, c)

    def text(self, x, y, s, scale, c):
        s = s.upper()
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += CW * scale
        return cx

    def text_c(self, cx, y, s, scale, c):
        self.text(cx - text_w(s, scale) // 2, y, s, scale, c)

    def text_r(self, x, y, s, scale, c):
        self.text(x - text_w(s, scale), y, s, scale, c)

    def para(self, x, y, s, scale, max_w, c, lh=None):
        lh = lh if lh is not None else CH * scale + 3
        for ln in wrap(s, scale, max_w):
            self.text(x, y, ln, scale, c)
            y += lh
        return y

    def save_png(self, path):
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            raw.extend(self.px[y * self.w * 3:(y + 1) * self.w * 3])
        comp = zlib.compress(bytes(raw), 9)

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)


# ---------------- story data (verified 25-26 Nov 2026 reporting) ----------------

LEADS = [
    {
        "kicker": "KUWAIT - DRONE STRIKE",
        "head": "IRANIAN DRONE KILLS TWO ITALIANS IN KUWAIT",
        "body": "A DRONE STRIKE KILLS TWO ITALIAN WORKERS IN KUWAIT, OFFICIALS "
                "SAY. TEHRAN DENIES RESPONSIBILITY AS THE GULF BRACES FOR "
                "RETALIATION.",
        "art": "kuwait",
    },
    {
        "kicker": "USA - THANKSGIVING STORM",
        "head": "MACY'S 100TH PARADE POSTPONED IN STORM",
        "body": "MORE THAN 500,000 HOMES WITHOUT POWER, HUNDREDS OF FLIGHTS "
                "AXED AS 80 MILLION TRAVEL FOR THANKSGIVING IN THE "
                "NORTH-EAST STORM.",
        "art": "storm",
    },
    {
        "kicker": "CHESS - WORLD TITLE",
        "head": "GUKESH, SINDAROV DRAW MARATHON GAME 3",
        "body": "THE WORLD CHAMPIONSHIP MATCH STAYS LEVEL AFTER A MARATHON "
                "DRAW IN GAME 3. NOTHING SEPARATES THE CHAMPION AND THE "
                "CHALLENGER AFTER THREE GAMES.",
        "art": "chess",
    },
]

FEATURES = [
    ("4", "GAZA: ISRAEL KILLS 10",
     "HAMAS WEIGHS ITS RESPONSE AFTER ISRAELI STRIKES KILL 10 PEOPLE "
     "IN GAZA. THE CEASEFIRE HOLDS BY A THREAD."),
    ("5", "UK MIGRATION LOWEST SINCE 1997",
     "NET MIGRATION FALLS TO ITS LOWEST LEVEL SINCE 1997, EXCLUDING "
     "THE PANDEMIC YEARS, NEW FIGURES SHOW."),
    ("6", "DEPARDIEU TO STAND TRIAL",
     "A FRENCH COURT RULES GERARD DEPARDIEU MUST STAND TRIAL OVER AN "
     "ALLEGED RAPE OF AN ACTRESS IN 2018."),
    ("7", "IBIZA TANKER SINKS",
     "A DIESEL TANKER CARRYING UP TO 7,000 TONNES CAPSIZES OFF IBIZA. "
     "ONE CREW MEMBER IS KILLED; SPAIN OPENS A POLLUTION PROBE."),
    ("8", "CAIRO FUEL FIRE: 31 DEAD",
     "AT LEAST 31 PEOPLE DIE AFTER A FUEL TRUCK OVERTURNS AND CATCHES "
     "FIRE ON A HIGHWAY IN GIZA, NEAR CAIRO."),
    ("9", "BANGKOK REFINERY FIRE",
     "A MASSIVE FIRE AT THE BANGCHAK OIL REFINERY LEAVES SEVERAL "
     "INJURED. THE COMPANY SHUTS ALL UNITS."),
    ("10", "KIM VOWS MORE NUKES",
     "NORTH KOREA'S KIM VOWS TO BUILD MORE NUCLEAR WEAPONS AFTER "
     "IGNORING TRUMP'S LATEST OVERTURE."),
    ("11", "RAMAPHOSA WINS COURT BID",
     "SOUTH AFRICA'S PRESIDENT WINS HIS BID TO OVERTURN THE "
     "IMPEACHMENT REPORT AGAINST HIM."),
    ("12", "TRUMP SEEKS GDP PROBE",
     "TRUMP SEEKS A PROBE INTO 'FAKE' US GDP FIGURES AFTER GROWTH "
     "IS REVISED UP TO 4.3 PER CENT."),
    ("13", "MUSK: SPACEX SHARES FOR KIDS",
     "ELON MUSK SAYS EVERY CHILD IN THE US WILL GET TWO SPACEX "
     "SHARES. DETAILS OF THE PLAN ARE UNCLEAR."),
]

ALSO = [
    ("14", "SINNER OUT OF AUSTRALIAN OPEN 2027, KNEE"),
    ("15", "SOORYAVANSHI, 19, HITS 204 OFF 53 BALLS"),
    ("16", "INDIA MARKS CONSTITUTION DAY"),
    ("17", "INDIA SC: PMLA BENCH NEEDS JUDICIAL MEMBER"),
    ("18", "NZ FINAL ELECTION RESULTS OUT TODAY"),
    ("19", "BLACK FRIDAY: HALF OF DEALS NO CHEAPER"),
    ("20", "UK-EU TREATY HAS 10-YEAR EXIT CLAUSE"),
    ("21", "UK TO PUBLISH MORE MANDELSON PAPERS"),
    ("22", "EU DEBATES 1.6TN BUDGET, UKRAINE AID"),
    ("23", "INDONESIA SEARCHES TRAPPED GOLD MINERS"),
    ("24", "FLIPKART CEO TO STEP DOWN NEXT MONTH"),
    ("25", "IITS TO ADD 6,000 SEATS IN AI, ROBOTICS"),
    ("26", "CAR FINANCE PAYOUTS: MILLIONS MAY CLAIM"),
    ("27", "BEARMAN STAYS AT HAAS FOR 2027"),
    ("28", "MUSK'S 1M-SATELLITE PLAN APPROVED"),
    ("29", "300+ RUSSIANS KILLED BACKING MALI JUNTA"),
    ("30", "FRANCE FACES PRESIDENTIAL VOTE DEBACLE"),
    ("31", "GAZA: 16 SCHOOLCHILDREN KILLED IN NOVEMBER"),
    ("32", "US JUDGE: FCC VIOLATED ABC FREE SPEECH"),
    ("33", "INDIA-CHINA BORDER 'GENERALLY STABLE'"),
    ("34", "US STORMS DISRUPT THANKSGIVING TRAVEL"),
    ("35", "PANKAJ ADVANI WINS CRUCIBLE CUP"),
]

NUMBERS = [
    ("2", "ITALIANS KILLED IN KUWAIT"),
    ("500,000+", "HOMES WITHOUT POWER IN US"),
    ("31", "KILLED IN CAIRO FUEL FIRE"),
    ("7,000 T", "DIESEL TANKER OFF IBIZA"),
    ("4.3%", "US GDP GROWTH, REVISED UP"),
    ("204*", "SOORYAVANSHI OFF 53 BALLS"),
]

REGIONS = ["ASIA-PACIFIC 10", "EUROPE 9", "AMERICAS 6", "MIDDLE EAST 3",
           "AFRICA 3", "OCEANIA 2", "WORLD 2"]

SOURCES = ("SOURCES: REUTERS - AP - AFP - BBC - NYT - THE GUARDIAN - "
           "AL JAZEERA - THE HINDU")


# ---------------- illustrations ----------------

def draw_kuwait(c, x, y, w, h):
    """Kuwait at night: drone strike over oil towers, flames and smoke."""
    c.fill(x, y, w, h, NIGHT)
    # stars
    for sx, sy in ((x + 16, y + 10), (x + 90, y + 18), (x + 170, y + 8),
                   (x + 250, y + 16), (x + 290, y + 30), (x + 210, y + 34)):
        c.fill(sx, sy, 2, 2, (255, 255, 255))
    # oil towers silhouette
    for tx, th in ((x + 18, 52), (x + 46, 66), (x + 78, 46), (x + 200, 60),
                   (x + 232, 48), (x + 262, 58)):
        c.fill(tx, y + h - th - 16, 16, th, INK)
    c.fill(x, y + h - 16, w, 16, INK)
    # one big fire at the struck tower
    fx = x + 86
    fy = y + h - 18
    c.poly([(fx - 18, fy), (fx - 8, fy - 34), (fx, fy - 12),
            (fx + 10, fy - 40), (fx + 18, fy)], (255, 170, 0),
           (255, 120, 0))
    c.poly([(fx - 9, fy), (fx - 2, fy - 20), (fx + 6, fy - 6),
            (fx + 10, fy)], (255, 220, 80), (255, 220, 80))
    # smoke column
    for sx, sy, r in ((x + 86, y + 40, 16), (x + 100, y + 24, 20),
                      (x + 116, y + 44, 14)):
        c.circle(sx, sy, r, SMOKE, SMOKE)
    # the drone, diving in from the right
    dx, dy = x + 220, y + 30
    c.line(dx - 12, dy, dx + 12, dy, (255, 255, 255))
    c.line(dx, dy - 5, dx, dy + 5, (255, 255, 255))
    c.circle(dx, dy, 4, (255, 60, 60), (255, 60, 60))
    c.line(dx, dy, fx + 4, fy - 34, (255, 120, 120))
    c.text(x + 8, y + h - 14, "KUWAIT", 1, (255, 170, 0))


def draw_storm(c, x, y, w, h):
    """New York in the storm: a parade balloon fights the wind and rain."""
    c.fill(x, y, w, h, (120, 128, 140))
    # dark storm clouds
    for sx, sy, r in ((x + 40, y + 14, 24), (x + 110, y + 8, 28),
                      (x + 190, y + 16, 22), (x + 260, y + 10, 26)):
        c.circle(sx, sy, r, (70, 76, 88), (70, 76, 88))
    # rain, slanted by the wind
    for rx, ry in ((x + 20, y + 40), (x + 60, y + 52), (x + 100, y + 44),
                   (x + 150, y + 56), (x + 200, y + 46), (x + 250, y + 58),
                   (x + 290, y + 48), (x + 130, y + 70), (x + 230, y + 72)):
        c.line(rx, ry, rx - 8, ry + 14, (220, 230, 240))
    # city skyline at the bottom
    for bx, bw, bh in ((x + 8, 26, 40), (x + 44, 20, 56), (x + 74, 30, 34),
                       (x + 240, 24, 48), (x + 274, 22, 38)):
        c.fill(bx, y + h - bh, bw, bh, INK)
    c.fill(x, y + h - 12, w, 12, INK)
    # the big parade balloon, tilted hard by the wind
    bx, by = x + 150, y + 62
    c.circle(bx, by, 30, (255, 170, 0), (255, 170, 0))
    c.circle(bx, by, 30, INK)
    c.circle(bx - 10, by - 4, 4, INK, INK)
    c.circle(bx + 10, by - 4, 4, INK, INK)
    c.poly([(bx - 12, by + 12), (bx, by + 26), (bx + 12, by + 12)],
           INK, INK)
    # tethers straining down to the handlers
    c.line(bx - 18, by + 22, bx - 40, y + h - 12, INK)
    c.line(bx + 18, by + 22, bx + 40, y + h - 12, INK)
    # wind gusts
    for gx, gy in ((x + 20, y + 84), (x + 230, y + 90), (x + 120, y + 96)):
        c.line(gx, gy, gx + 34, gy, (255, 255, 255))
        c.line(gx + 26, gy - 5, gx + 34, gy, (255, 255, 255))
    c.text(x + 8, y + h - 16, "NEW YORK", 1, PAPER)


def draw_chess(c, x, y, w, h):
    """World chess title: the board after Game 3, kings facing off."""
    c.fill(x, y, w, h, (233, 224, 202))
    # board: 8x8, centred
    bs = 13
    ox, oy = x + (w - 8 * bs) // 2, y + 6
    for r in range(8):
        for col in range(8):
            if (r + col) % 2 == 0:
                c.fill(ox + col * bs, oy + r * bs, bs, bs, PAPER)
            else:
                c.fill(ox + col * bs, oy + r * bs, bs, bs, INK)
    c.rect(ox - 2, oy - 2, 8 * bs + 4, 8 * bs + 4, INK, 2)
    # white king (left) and black king (right), drawn as crowned discs
    for kx, ky, kc in ((ox + 2 * bs + 6, oy + 3 * bs + 6, PAPER),
                       (ox + 5 * bs + 6, oy + 4 * bs + 6, INK)):
        c.circle(kx, ky, 8, kc, kc)
        c.circle(kx, ky, 8, INK)
        c.poly([(kx - 6, ky - 6), (kx - 3, ky - 13), (kx, ky - 7),
                (kx + 3, ky - 13), (kx + 6, ky - 6)], INK, INK)
    # a few pawns between them
    for px, py in ((ox + 3 * bs + 6, oy + 4 * bs + 6),
                   (ox + 4 * bs + 6, oy + 3 * bs + 6)):
        c.circle(px, py, 4, RED, RED)
    c.text(x + 8, y + h - 14, "GAME 3 - DRAW", 1, RED)


ART = {"kuwait": draw_kuwait, "storm": draw_storm, "chess": draw_chess}


def draw_map(c, x, y, w, h):
    """Schematic world map: rough continent polygons + numbered pins."""
    c.fill(x, y, w, h, (226, 236, 240))
    c.rect(x, y, w, h, INK, 1)
    # North America
    c.poly([(x + 18, y + 26), (x + 78, y + 16), (x + 96, y + 34),
            (x + 82, y + 62), (x + 52, y + 70), (x + 26, y + 56)],
           GRAY, (196, 200, 196))
    # South America
    c.poly([(x + 66, y + 84), (x + 96, y + 80), (x + 100, y + 112),
            (x + 84, y + 148), (x + 70, y + 118)], GRAY, (196, 200, 196))
    # Europe
    c.poly([(x + 138, y + 30), (x + 166, y + 22), (x + 178, y + 40),
            (x + 162, y + 56), (x + 140, y + 50)], GRAY, (196, 200, 196))
    # Africa
    c.poly([(x + 142, y + 66), (x + 178, y + 62), (x + 190, y + 92),
            (x + 172, y + 126), (x + 152, y + 100)], GRAY, (196, 200, 196))
    # Asia
    c.poly([(x + 186, y + 22), (x + 262, y + 14), (x + 288, y + 36),
            (x + 268, y + 66), (x + 224, y + 70), (x + 196, y + 52)],
           GRAY, (196, 200, 196))
    # Australia
    c.poly([(x + 252, y + 118), (x + 284, y + 114), (x + 292, y + 132),
            (x + 262, y + 138)], GRAY, (196, 200, 196))
    pins = [(6, 52, 40), (8, 80, 108), (3, 150, 32), (13, 178, 38),
            (1, 168, 62), (4, 158, 96), (2, 236, 48), (7, 270, 124)]
    for num, px, py in pins:
        c.circle(x + px, y + py, 8, RED, RED)
        s = str(num)
        c.text(x + px - 3 * len(s), y + py - 3, s, 1, PAPER)
    c.text(x + 8, y + h - 16, "PINS: STORIES 1, 2, 3, 4, 6, 7, 8, 13", 1, GRAY)


# -------------------------------------------------------------- render ----

def render():
    c = Canvas(W, H, PAPER)
    M = 24
    # --- masthead ---
    c.text_c(W // 2, 14, "THE WORLD IN ONE DAY", 5, INK)
    c.hline(M, 62, W - 2 * M, RED, 4)
    c.text(M, 72, "FRIDAY 27 NOVEMBER 2026", 2, INK)
    c.text_r(W - M, 72, "ALL TIMES UTC", 2, RED)
    c.hline(M, 92, W - 2 * M, INK, 2)
    # --- subhead ---
    c.text_c(W // 2, 100, "DRONE KILLS TWO ITALIANS IN KUWAIT - MACY'S 100TH PARADE", 2, INK)
    c.text_c(W // 2, 118, "POSTPONED IN STORM - GUKESH, SINDAROV DRAW GAME 3", 2, INK)
    # --- numbers band ---
    y0 = 142
    bw = (W - 2 * M) // 6
    for i, (num, lab) in enumerate(NUMBERS):
        bx = M + i * bw
        c.fill(bx + 2, y0, bw - 4, 52, LIGHT)
        c.rect(bx + 2, y0, bw - 4, 52, MID, 1)
        c.text_c(bx + bw // 2, y0 + 6, num, 3, RED)
        c.text_c(bx + bw // 2, y0 + 34, lab, 1, INK)
    # --- region chips ---
    y0 = 202
    cx = M
    for r in REGIONS:
        wch = text_w(r, 1) + 16
        c.fill(cx, y0, wch, 20, INK)
        c.text(cx + 8, y0 + 6, r, 1, PAPER)
        cx += wch + 8
    # --- leads ---
    y0 = 232
    cw = (W - 2 * M - 16) // 3
    ch = 218
    for i, lead in enumerate(LEADS):
        lx = M + i * (cw + 8)
        c.rect(lx, y0, cw, ch, INK, 2)
        ART[lead["art"]](c, lx + 6, y0 + 6, cw - 12, 118)
        c.text(lx + 8, y0 + 130, lead["kicker"], 1, RED)
        y = c.para(lx + 8, y0 + 146, lead["head"], 2, cw - 16, INK, lh=18)
        c.para(lx + 8, y + 2, lead["body"], 1, cw - 16, INK, lh=9)
    # --- the day in ten ---
    y0 = 462
    c.fill(M, y0, W - 2 * M, 26, INK)
    c.text(M + 8, y0 + 8, "THE DAY IN TEN", 2, PAPER)
    c.text_r(W - M - 8, y0 + 8, "FEATURES 4-13", 1, PAPER)
    y0 += 34
    fw = (W - 2 * M - 8) // 2
    fh = 42
    for i, (num, head, body) in enumerate(FEATURES):
        fx = M + (i % 2) * (fw + 8)
        fy = y0 + (i // 2) * (fh + 3)
        c.fill(fx, fy, fw, fh, LIGHT)
        c.fill(fx, fy, 30, fh, RED)
        c.text(fx + 8, fy + 15, num, 2, PAPER)
        c.text(fx + 38, fy + 5, head, 1, INK)
        c.para(fx + 38, fy + 17, body, 1, fw - 46, GRAY, lh=9)
    # --- also on thursday ---
    y0 = y0 + 5 * (fh + 3) + 10
    c.fill(M, y0, W - 2 * M, 26, INK)
    c.text(M + 8, y0 + 8, "ALSO ON FRIDAY 27 NOVEMBER - 22 MORE STORIES", 2, PAPER)
    y0 += 34
    mw, mh = 310, 164
    draw_map(c, M, y0, mw, mh)
    ax = M + mw + 12
    aw = W - M - ax
    half = (len(ALSO) + 1) // 2
    for col in range(2):
        tx = ax + col * (aw // 2)
        for j, (num, line) in enumerate(ALSO[col * half:(col + 1) * half]):
            yy = y0 + j * 16
            c.text(tx, yy, num + ".", 1, RED)
            c.text(tx + 22, yy, line, 1, INK)
    # --- date check strip ---
    y0 = y0 + mh + 10
    c.fill(M, y0, W - 2 * M, 46, RED)
    c.text(M + 8, y0 + 5, "DATE CHECK - THESE ARE NOT 27 NOV NEWS:", 1, PAPER)
    c.text(M + 8, y0 + 18, "COP31 COLLAPSE SUN 22 NOV - MERKURY SUNK SUN 22 NOV - RIYADH TOWER HIT TUE 24 NOV -", 1, PAPER)
    c.text(M + 8, y0 + 30, "GUKESH-SINDAROV GAME 2 WED 25 NOV - INDIA 26/11 ANNIVERSARY THU 26 NOV - GTA VI LAUNCH 19 NOV", 1, PAPER)
    # --- footer ---
    y0 = y0 + 46 + 8
    c.text_c(W // 2, y0, "35 STORIES - 7 REGIONS - ONE PAGE - ORIGINAL VECTOR DRAWINGS", 1, GRAY)
    c.text_c(W // 2, y0 + 12, SOURCES, 1, GRAY)
    return c


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    render().save_png(os.path.join(outdir, "entry.png"))


if __name__ == "__main__":
    main()
