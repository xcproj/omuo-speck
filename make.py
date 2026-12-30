"""Turns glyphs.txt into omuo speck. Needs: pip install fonttools brotli

Every character is made of one glyph, the dot, placed again and again on a grid of 100. So the whole weight
axis is one dot that grows, and the file stays tiny.
"""

import base64
import gzip
import io
import json
import math
import multiprocessing
import re
import struct
import unicodedata
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib import instancer
from fontTools.varLib.featureVars import addFeatureVariations

import arabic
import ethiopic
import syllabics

HERE = Path(__file__).parent
CELL, TOP = 100, 6  # one step of the grid, and the row that capitals reach
THIN, REGULAR, BLACK, EXTRA = 28, 46, 56, 71  # how big the dot is at 100, 400, 900 and 1000. The last two are big enough to overlap
WEIGHTS = {"Thin": 100, "Light": 250, "Regular": 400, "Medium": 500, "Bold": 700, "Black": 900, "Extra Black": 1000}
SLANT, ITALIC = math.tan(math.radians(20)), 12  # how far it can lean, sideways for each step up, and how many degrees the italics do
SPECK = 17  # the only smaller dots, for the lines of a staff


def read(text):
    """glyphs.txt -> [(name, code, rows)]"""
    found, names, rows, same, sets, tag = [], None, [], [], {}, None

    def close():
        if not names:
            return
        for i, (name, code) in enumerate(names):
            g = [r[i] for r in rows]
            if len({len(r) for r in g}) != 1 or set("".join(g)) - set("#."):
                raise SystemExit(f"{name}: every row has to be as wide as the others, in # and .  {g}")
            found.append((name, code, g)) if not tag else sets[tag][1].append((code, g))

    for line in text.splitlines():
        if line.startswith("alt:"):  # another way to draw some letters
            _, tag, label = line.split(" ", 2)
            sets[tag] = (label, [])
        elif line.startswith("same:"):  # letters that look exactly like another one
            same += [(ord(t[0]), ord(t[2])) for t in line[5:].split()]
        elif line.startswith("= "):
            close()
            names, rows = [], []
            for t in line[2:].split():
                name, _, code = t.rpartition(":") if len(t) > 1 else (None, None, None)
                names.append((name, int(code, 16)) if name else (None, ord(t)))
        elif names and line.strip() and not set(line) - set("#. "):
            rows.append(line.split())
            if len(rows[-1]) != len(names):
                raise SystemExit(f"{len(names)} characters are named but this row has {len(rows[-1])}: {line}")
        elif names and not line.strip():
            close()
            names, rows = None, []
    close()
    return found, same, sets


glyphs, widths, cmap, made = {}, {}, {}, {}


def disc(radius):
    """A circle in eight curves, always with the same points so one weight can grow into another."""
    k, d = 0.41421356 * radius, 0.70710678 * radius
    on = [(radius, 0), (d, -d), (0, -radius), (-d, -d), (-radius, 0), (-d, d), (0, radius), (d, d)]
    off = [(radius, -k), (k, -radius), (-k, -radius), (-radius, -k), (-radius, k), (-k, radius), (k, radius), (radius, k)]
    pen = TTGlyphPen(None)
    pen.moveTo(tuple(map(round, on[0])))
    for i in range(8):
        pen.qCurveTo(tuple(map(round, off[i])), tuple(map(round, on[(i + 1) % 8])))
    pen.closePath()
    return pen.glyph()


def put(name, dots, width, specks=()):
    """dots and specks are (column, row), and row 0 stands on the baseline"""
    pen = TTGlyphPen(glyphs)
    for kind, spots in (("speck", specks), ("dot", dots)):
        for x, y in sorted(set(spots)):
            pen.addComponent(kind, (1, 0, 0, 1, x * CELL + CELL // 2, y * CELL + CELL // 2))
    glyphs[name] = pen.glyph()
    made[name] = (set(dots), width)
    widths[name] = width * CELL


def spots(rows, dx=0, top=None):
    top = top if top is not None else TOP + 2 if len(rows) == 11 else TOP
    return [(x + dx, top - y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"]


for kind, size in (("dot", REGULAR), ("still", REGULAR), ("speck", SPECK)):
    glyphs[kind], widths[kind] = disc(size), 0

icons = []
shape = {}  # code -> the dots of a letter and how wide it is, for putting accents on
drawn, same, sets = read((HERE / "glyphs.txt").read_text(encoding="utf8"))
for name, code, rows in drawn:
    gid = f"u{code:04X}"
    if code in cmap:
        raise SystemExit(f"{chr(code)} is drawn twice")
    # the gap between characters is one column, after each one
    put(gid, spots(rows), len(rows[0]) + 1)
    cmap[code] = gid
    shape[code] = (spots(rows), len(rows[0]))
    if name and name.isalpha():
        icons.append((name, gid, code))
for code, other in same:
    if code in cmap:
        raise SystemExit(f"{chr(code)} is drawn and also the same as {chr(other)}")
    cmap[code], shape[code] = cmap[other], shape[other]
put("space", [], 3)
cmap[32] = cmap[0xA0] = "space"

# ---- accents ----
# Each one is drawn twice, for letters with an odd or an even number of columns, so it always sits in the middle and on the grid.
# The number is how many columns to move it from the middle.
ABOVE = {
    0x300: ("#. .#", -.5, "#. .#", 0), 0x301: (".# #.", .5, ".# #.", 0), 0x302: (".#. #.#", 0, ".##. #..#", 0),
    0x303: (".##.# #..#.", 0, ".#.# #.#.", 0), 0x304: ("###", 0, "####", 0), 0x306: ("#...# .###.", 0, "#..# #..# .##.", 0),
    0x307: ("#", 0, "#", .5), 0x308: ("#.#", 0, "#..#", 0), 0x309: ("##. ..# .#.", 0, "##. ..# .#.", .5),
    0x30A: (".#. #.# .#.", 0, ".##. #..# .##.", 0), 0x30B: ("#.# #.#", 1, "#.# #.#", .5), 0x30C: ("#.# .#.", 0, "#..# .##.", 0),
    0x313: ("## .# #.", 0, "## .# #.", 0),
    0x30F: ("#.#. .#.#", -.5, "#.#. .#.#", 0), 0x311: (".###. #...#", 0, ".##. #..# #..#", 0),
}
BELOW = {0x323: ("#", 0, 2), 0x326: (".# #.", 0, 2), 0x327: (".#. ..# ##.", 0, 1), 0x324: ("#.#", 0, 2), 0x331: ("###", 0, 2), 0x32E: ("#.# .#.", 0, 2)}


def place(rows, width, move):
    """the column an accent starts at, over a letter this wide"""
    return int((width - len(rows[0])) / 2 + move + (.5 if (width - len(rows[0])) % 2 and not move % 1 else 0)) if width >= len(rows[0]) else -((len(rows[0]) - width + 1) // 2)


def accent(base, mark):
    """base is (dots, width). Gives the same back with the mark on, or None if there's no such mark"""
    dots, width = set(base[0]), base[1]
    top, low, char = max(y for _, y in dots), min(y for _, y in dots), base[2]
    if mark == 0x30C and char and char in "dtlL":  # d, t and l wear theirs as a tick at the side
        dots |= {(width + 1, 6), (width + 1, 5)}
    elif mark == 0x327 and char and char in "gkKlLnNrRG":  # and these a comma instead of a cedilla
        dots |= {(2, top + 2), (3, top + 3)} if char == "g" else {(width // 2, -2), (width // 2 - 1, -3)}
    elif mark == 0x328:  # an ogonek hangs from the right foot
        x = (min if char in "iI" else max)(x for x, y in dots if y == 0)
        dots |= {(x, -1), (x + 1, -2), (x + 2, -2)} if char not in "iI" else {(x, -1), (x + 1, -2)}
    elif mark == 0x31B:  # a horn
        dots |= {(width, 4 if top <= 5 else 6), (width, 5 if top <= 5 else 7)} | ({(width - 1, 4)} if char == "o" else set()) | ({(width - 1, 6)} if char == "O" else set())
    elif mark in ABOVE:
        odd, a, even, b = ABOVE[mark]
        rows, move = (odd.split(), a) if width % 2 else (even.split(), b)
        x = place(rows, width, move)
        dots |= {(x + i, top + 1 + len(rows) - j) for j, r in enumerate(rows) for i, c in enumerate(r) if c == "#"}
    elif mark in BELOW:
        text, move, gap = BELOW[mark]
        rows = text.split()
        x, foot = place(rows, width, move), min(low, 0) if mark != 0x327 else 0
        dots |= {(x + i, foot - gap - j) for j, r in enumerate(rows) for i, c in enumerate(r) if c == "#"}
    else:
        return None
    left = min(0, min(x for x, _ in dots))
    dots = {(x - left, y) for x, y in dots}
    return dots, max(width - left, max(x for x, _ in dots) + 1), char


def wearing(text, shape=shape):
    """a letter and its accents, as (dots, width), or None"""
    parts = unicodedata.normalize("NFD", text)
    if len(parts) < 2 or ord(parts[0]) not in shape:
        return None
    dots, width = shape[ord(parts[0])]
    if parts[0] in "ijіј" and any(ord(m) in ABOVE for m in parts[1:]):
        dots = [(x, y) for x, y in dots if y < 5]  # the dot makes way
    got = (set(dots), width, parts[0])
    for m in sorted(parts[1:], key=lambda m: ord(m) != 0x31B):
        got = accent(got, ord(m))
        if not got:
            return None
    return got


BLOCKS = [(0xC0, 0x250), (0x386, 0x3CF), (0x400, 0x530), (0x1E00, 0x1F00)]
for a, b in BLOCKS:
    for code in range(a, b):
        got = code not in cmap and wearing(chr(code))
        if got:
            put(f"u{code:04X}", got[0], got[1] + 1)
            cmap[code] = f"u{code:04X}"
            shape[code] = got[:2]

# Cyrillic letters with a tail or a hook at the foot, for the languages of Central Asia and the Caucasus
for pair, base in {"Ққ": "Кк", "Ңң": "Нн", "Ҳҳ": "Хх", "Ҷҷ": "Чч", "Җҗ": "Жж", "Ҭҭ": "Тт", "Ҙҙ": "Зз", "Ҫҫ": "Сс", "Ӌӌ": "Чч", "Ӊӊ": "Нн"}.items():
    for char, b in zip(pair, base):
        dots, width = shape[ord(b)]
        if char in "ҘҙҪҫ":
            got = (set(dots) | {(width // 2, -1), (width // 2 - 1, -2)}, width)
        else:
            foot = width // 2 if char in "Ҭҭ" else width - 1
            got = (set(dots) | ({(foot, -1)} if char in "ӋӌҬҭ" else {(width, 0), (width, -1)}), width + (char not in "ӋӌҬҭ"))
        put(f"u{ord(char):04X}", *got[:1], got[1] + 1)
        cmap[ord(char)], shape[ord(char)] = f"u{ord(char):04X}", got

# the ones that are other characters in a new place
for code, (dots, width) in syllabics.build().items():
    put(f"u{code:04X}", dots, width + 1)
    cmap[code] = f"u{code:04X}"
for code in range(0x3041, 0x30FF):  # kana with two strokes, or a ring, at the top right
    parts = unicodedata.normalize("NFD", chr(code))
    if len(parts) == 2 and code not in cmap and ord(parts[0]) in shape:
        dots, width = shape[ord(parts[0])]
        put(f"u{code:04X}", {*dots} | ({(width - 2, 8), (width, 8)} if parts[1] == "\u3099" else {(width - 1, 8), (width - 2, 9), (width, 9), (width - 1, 10)}), width + 2)
        cmap[code] = f"u{code:04X}"
put("u3000", [], 8)
cmap[0x3000] = "u3000"
# Arabic: a letter that joins the one on its right has no gap there, so the line runs through
arab, holds = {form: {} for form in arabic.FORMS[1:]}, set()  # which shape takes the place of which, and the ones that can't have a gap
lams, over = [], {}  # lam and alef become one, and where the vowel signs go
for (code, form), (dots, width, joins) in arabic.build().items():
    pair = isinstance(code, tuple)
    name = ("u" + "_".join(f"{c:04X}" for c in (code if pair else (code,)))) + (f".{form}" if form else "")
    if name in glyphs:
        continue
    put(name, dots, width + (not joins))
    over[name] = (width // 2, max(y for _, y in dots), min(0, min(y for _, y in dots)))
    if joins:
        holds.add(name)
    if pair:
        lams.append((form, code, name))
    elif form:
        arab[form][f"u{code:04X}"] = name
    else:
        cmap[code] = name
FORMS = {"start": "", "middle": "", "end": ""}  # the characters that ask for one shape of a letter
for code in range(0xFB50, 0xFEFD):
    kind, *parts = unicodedata.decomposition(chr(code)).split() or [""]
    parts, form = tuple(int(c, 16) for c in parts), {"<initial>": "init", "<medial>": "medi", "<final>": "fina"}.get(kind)
    name = "u" + "_".join(f"{c:04X}" for c in parts) + (f".{form}" if form else "")
    if (form or len(parts) == 2 and kind == "<isolated>") and name in made:
        cmap[code] = name
        if form:
            FORMS[{"init": "start", "medi": "middle", "fina": "end"}[form]] += chr(code)
signs, middle = {}, {}  # the vowel signs, and which column of each goes over the middle of a letter
for up, table in ((True, arabic.OVER), (False, arabic.UNDER)):
    for code, rows in table.items():
        rows = rows.split("/")
        signs[f"u{code:04X}"] = up
        cmap[code] = f"u{code:04X}"
        middle[cmap[code]] = len(rows[0]) // 2
        put(cmap[code], [(x, (len(rows) - 1 - y) if up else -y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "#"], 0)
shadda = made["u0651"][0]
stacks = {}  # a shadda and the vowel over it
for code in (0x64E, 0x64F, 0x64B, 0x64C, 0x670):
    stacks[code] = f"u0651_{code:04X}"
    mid = middle[stacks[code]] = max(middle["u0651"], middle[f"u{code:04X}"])
    put(stacks[code], {(x + mid - middle["u0651"], y) for x, y in shadda} | {(x + mid - middle[f"u{code:04X}"], y + 3) for x, y in made[f"u{code:04X}"][0]}, 0)
    signs[stacks[code]] = True
low = {0x2080 + i: c for i, c in enumerate([0x2070, 0xB9, 0xB2, 0xB3] + list(range(0x2074, 0x207A)))}
for code, up in low.items():
    dots, width = [(x, y - 4) for x, y in shape[up][0]], shape[up][1]
    put(f"u{code:04X}", dots, width + 1)
    cmap[code] = f"u{code:04X}"
for i in range(1, 9):  # little bars that climb, for drawing charts in a line of text
    put(f"u{0x2580 + i:04X}", [(x, y) for x in range(3) for y in range(i)], 4)
    cmap[0x2580 + i] = f"u{0x2580 + i:04X}"
for code, other in {0xB5: 0x3BC, 0x2010: 0x2D, 0x2011: 0x2D, 0x2012: 0x2013, 0x2032: 0x27, 0x2033: 0x22, 0x2126: 0x3A9, 0x2219: 0xB7, 0x2009: 32, 0x202F: 32}.items():
    cmap.setdefault(code, cmap[other])

for code, (dots, width) in ethiopic.build().items():
    put(f"u{code:04X}", dots, width + 1)
    cmap[code], shape[code] = f"u{code:04X}", (dots, width)

# Greek and Cyrillic letters that look like Latin ones share their shapes, so they always match. Other alphabets keep their own
# copy, or changing a Latin letter would change them too
for code, _ in same:
    if 0x530 <= code < 0x1D00 or 0x2D00 <= code < 0x1D000:
        put(f"u{code:04X}", shape[code][0], shape[code][1] + 1)
        cmap[code] = f"u{code:04X}"

# Cherokee and Osage small letters are the capitals drawn smaller. There's no room for that here, so they're the same
for small, big, many in ((0xAB70, 0x13A0, 80), (0x13F8, 0x13F0, 6), (0x104D8, 0x104B0, 36)):
    for i in range(many):
        cmap[small + i], shape[small + i] = cmap[big + i], shape[big + i]

# ---- Thai and Lao: vowels and tones that go over or under a letter, lined up with its right side ----
SEA = {  # the last part of the Thai code -> what it looks like. Lao has the same ones 0x80 further on
    0x31: "#...# ####.", 0x34: ".###. #####", 0x35: "....# .##.# #####", 0x36: "...#. .##.# ####.", 0x37: "..#.# .##.# #####",
    0x47: ".#### #.... #.##.", 0x48: "# #", 0x49: "##.. .#.# .##.", 0x4A: "#.#.# .#.#.", 0x4B: ".#. ### .#.", 0x4C: "..## .#.. .##.", 0x4D: ".#. #.# .#.", 0x4E: ".## .#. #..",
    0x38: "## .#", 0x39: "##.# .###", 0x3A: "#",
}
LAO = {0x34: ".###. #...#", 0x35: ".###. #..##", 0x36: ".###. #.#.#", 0x37: ".###. #.###", 0x3B: ".#### #....", 0x3C: ".#.# #.#."}
sea = {"over": [], "tone": [], "under": []}
for base, table in ((0xE00, SEA), (0xE80, {**{k: v for k, v in SEA.items() if k not in (0x47, 0x4E, 0x3A)}, **LAO})):
    for part, text in table.items():
        rows, name = text.split(), f"u{base + part:04X}"
        kind = "under" if part in (0x38, 0x39, 0x3A, 0x3C) else "tone" if part in (0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4E) else "over"
        put(name, spots(rows, 0, -2 if kind == "under" else 6 + len(rows)), 0)
        cmap[base + part] = name
        sea[kind].append((name, len(rows[0])))
for am, aa, ring in ((0xE33, 0xE32, 0xE4D), (0xEB3, 0xEB2, 0xECD)):  # the ring goes over the letter before
    put(f"u{am:04X}", set(shape[aa][0]) | {(x - 4, y) for x, y in made[f"u{ring:04X}"][0]}, 5)
    cmap[am] = f"u{am:04X}"
TALL, TAILS = [0xE1B, 0xE1D, 0xE1F, 0xE2C, 0xE9B, 0xE9D, 0xE9F, 0xEA2], [0xE0D, 0xE0E, 0xE0F, 0xE10, 0xE24, 0xE26, 0xE8A, 0xE96]


def sea_rules():
    """a mark goes to the right side of its letter, further left if the letter is tall there, and a tone goes over a vowel"""
    out = [f"markClass {g} <anchor {w * CELL} 0> @{'SEA_FOOT' if kind == 'under' else 'SEA_TOP'};" for kind, marks in sea.items() for g, w in marks]
    out += ["feature mark {", "  lookup SEA_MARKS {"]
    for code, (dots, width) in shape.items():
        if 0xE01 <= code <= 0xE2E or 0xE81 <= code <= 0xEAE or code in (0xEDC, 0xEDD):
            out.append(f"    pos base {cmap[code]} <anchor {(width - 2 * (code in TALL)) * CELL} 0> mark @SEA_TOP <anchor {width * CELL} {-200 if code in TAILS else 0}> mark @SEA_FOOT;")
    out += ["  } SEA_MARKS;", "} mark;", "feature mkmk {", "  lookup SEA_STACK {"]
    out += [f"    pos mark {g} <anchor {w * CELL} 400> mark @SEA_TOP;" for g, w in sea["over"]]
    tones = " ".join(g for g, _ in sea["tone"])
    return out + ["  } SEA_STACK;", f"  lookup SEA_AM {{ pos [{tones}]' <0 400 0 0> [u0E33 u0EB3]; }} SEA_AM;", "} mkmk;"]


# accents typed on their own after a letter: every Cyrillic vowel, and r, gets a proper joined shape
joined, loose = {}, {}
for mark in (*ABOVE, *BELOW):
    got = accent(({(0, 3)}, 5, ""), mark)
    dots = got[0] - {(0, 3)}
    loose[mark] = f"u{mark:04X}"
    put(loose[mark], [(x, y + 1) if mark in ABOVE else (x, y) for x, y in dots], 0)
    cmap[mark] = loose[mark]
for char in "аеёиіїоуўыэюяєрАЕЁИІЇОУЎЫЭЮЯЄРrR":
    for mark in ABOVE:
        whole = char + chr(mark)
        if len(unicodedata.normalize("NFC", whole)) == 1 and ord(unicodedata.normalize("NFC", whole)) in cmap:
            joined[(ord(char), mark)] = cmap[ord(unicodedata.normalize("NFC", whole))]
            continue
        got = wearing(whole)
        name = f"u{ord(char):04X}_{mark:04X}"
        put(name, got[0], got[1] + 1)
        joined[(ord(char), mark)] = name
box = next(r for n, c, r in drawn if c == 0xFFFD)
put(".notdef", spots(box), 6)

# ---- music: with the ss20 feature on, letters are notes on a staff ----
# a to g are the octave from middle C, A to G the one above. Lines are two rows apart, so each step up is one row.
LINES = (-1, 1, 3, 5, 7)
staff = {}


def on_staff(char, dots, width, ledger=()):
    name = f"staff_{ord(char):04X}"
    dots = set(dots)
    lines = {(x, y) for x in range(width) for y in LINES} | set(ledger)
    put(name, dots, width, lines - dots)
    staff[char] = name


for i, letter in enumerate("cdefgab"):
    for char, row in ((letter, i - 3), (letter.upper(), i + 4)):
        up = row < 3
        head = [(1, row), (2, row), (3, row)] + ([(0, row - 1), (1, row - 1)] if up else [(3, row + 1), (4, row + 1)])
        stem = [(3, row + s) for s in range(1, 7)] if up else [(1, row - s) for s in range(1, 7)]
        ledger = [(x, y) for y in (-3, 9) for x in range(5) if (y == -3 and row <= y) or (y == 9 and row >= y)]
        on_staff(char, head + stem, 6, ledger)
CLEF = ["...##..", "...#.#.", "...#.#.", "...##..", "..##...", ".#.#...", "#..#...", "#..###.", "#.##..#", "#..#..#", ".#.#.#.", "..###..", "...#...", ".#.#...", "..#...."]
on_staff("&", spots(CLEF, 1, 9), 9)
on_staff("|", [(1, y) for y in range(-1, 8)], 3)
on_staff("!", [(1, y) for y in range(-1, 8)] + [(3, y) for y in range(-1, 8)], 4)
on_staff("-", [], 1)
on_staff(" ", [], 2)
on_staff("_", spots(["#..", ".#.", ".##", "##.", ".#.", ".##", "#..", ".#."], 1, 7), 5)
on_staff("#", spots([".#.#.", ".#.##", "####.", ".#.##", "####.", ".#.#."], 0, 5), 5)

# every line is one dot thick, like the letters. Only a dot standing on its own can be two by two
big = []
for name, g in [(name, g) for name, g, _ in icons] + [(f"{c} on the staff", g) for c, g in staff.items()]:
    dots = made[g][0]
    for x, y in dots:
        block = {(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}
        if block <= dots:
            if dots & {(x + i, y + j) for i in range(-1, 3) for j in range(-1, 3)} - block:
                raise SystemExit(f"{name} has a line that is two dots thick")
            big.append(name)
print("big dots:", *big)

# ---- other ways to draw a letter ----
swaps = {}  # tag -> {glyph: the glyph that takes its place}
for tag, (label, redrawn) in sets.items():
    swap = swaps[tag] = {}
    for code, rows in redrawn:
        whole = cmap[code]
        new = (spots(rows), len(rows[0]))
        put(f"{whole}.{tag}", new[0], new[1] + 1)
        swap[whole] = f"{whole}.{tag}"
        alike = {c for c in cmap if cmap[c] == whole}  # the Cyrillic а is the Latin a
        other = {**shape, **{c: new for c in alike}}
        wears = [(chr(c), g) for c, g in cmap.items()] + [(chr(c) + chr(m), g) for (c, m), g in joined.items()]
        for text, g in wears:  # and the same letter with every accent
            parts = unicodedata.normalize("NFD", text)
            if len(parts) > 1 and ord(parts[0]) in alike and g not in swap and (got := wearing(text, other)):
                put(f"{g}.{tag}", got[0], got[1] + 1)
                swap[g] = f"{g}.{tag}"


def squared(dots):
    """fills in the corners that were left out to make a letter look round"""
    more = set()
    for x in range(-1, 12):
        for y in range(-4, 14):
            if (x, y) in dots:
                continue
            for i in (1, -1):
                for j in (1, -1):
                    if all(d in dots for d in ((x + i, y), (x + 2 * i, y), (x, y + j), (x, y + 2 * j))) and not dots & {(x - i, y), (x, y - j), (x + i, y + j)}:
                        more.add((x, y))
    return more


swap = swaps["ss02"] = {}
# not in Hebrew or syllabics, where a square corner can make it a different letter
letters = {cmap[c] for c in cmap if chr(c).isalnum() and (c < 0x530 or 0x1E00 <= c < 0x2D00)} | set(joined.values())
for g in sorted(letters | {new for old in list(swaps.values()) for new in old.values()}):
    dots, width = made[g]
    if more := squared(dots):
        put(f"{g}.sq", dots | more, width)
        swap[g] = f"{g}.sq"
# sets made of the ones above
BUNDLES = {"ss01": ("Hyperlegible", ["cv03", "cv07", "cv10", "cv11", "cv12", "cv13"]), "ss03": ("Schoolbook", ["cv01", "cv05", "cv06", "cv08", "cv09"]), "ss05": ("Crafted", ["cv03", *(f"cv{n}" for n in range(15, 29))])}


def rules():
    letters = {chr(c): g for c, g in cmap.items()}
    out = ["languagesystem DFLT dflt;", "languagesystem latn dflt;", "languagesystem arab dflt;", "feature liga {",
           "  lookup MINE useExtension { sub mine00 mine00 by mine01; } MINE;"]  # does nothing. The website points it at the names of the characters people add
    for name, gid, _ in sorted(icons, key=lambda i: -len(i[0])):
        for word in (name.lower(), name.upper()):  # so a name still works in text that's set in capitals
            out.append("  sub " + " ".join(letters[c] for c in f":{word}:") + f" by {gid};")
    out += ["} liga;", "feature ccmp {"]
    out += sorted({f"  sub {cmap[c]} {loose[m]} by {g};" for (c, m), g in joined.items()})
    out += [f"  sub u0651 u{c:04X} by {g};" for c, g in stacks.items()] + [f"  sub u{c:04X} u0651 by {g};" for c, g in stacks.items()]
    out += ["} ccmp;"]
    for form, swap in arab.items():
        out += [f"feature {form} {{", *(f"  sub {a} by {b};" for a, b in swap.items()), f"}} {form};"]
    out += ["feature rlig {", "  lookupflag IgnoreMarks;"]
    out += [f"  sub u0644{'.medi' if form else '.init'} u{code[1]:04X}.fina by {name};" for form, code, name in lams] + ["} rlig;"]
    # any other letter: the accent finds the middle of its top, or its foot
    seen, tops, feet = set(), [], []
    for code, (dots, width) in shape.items():
        if chr(code).isalpha() and cmap[code] not in seen:
            seen.add(cmap[code])
            x = (width - 5) // 2 * CELL
            tops.append(f"  pos base {cmap[code]} <anchor {x} {(max(y for _, y in dots) - 4) * CELL}> mark @TOP <anchor {x} {min(0, min(y for _, y in dots)) * CELL}> mark @FOOT;")
    out += [f"markClass {loose[m]} <anchor 0 0> @{'TOP' if m in ABOVE else 'FOOT'};" for m in loose]
    out += [f"markClass {g} <anchor {middle[g] * CELL} 0> @{'OVER' if up else 'UNDER'};" for g, up in signs.items()]
    tops += ["  lookup arab_marks {"]
    tops += [f"    pos base {g} <anchor {x * CELL} {(top + 2) * CELL}> mark @OVER <anchor {x * CELL} {(foot - 2) * CELL}> mark @UNDER;" for g, (x, top, foot) in over.items()]
    tops += ["  } arab_marks;"]
    out += ["feature mark {", *tops, "} mark;", *sea_rules(), *styles()]
    out += ["feature ss20 {", '  featureNames { name "Music"; };']
    out += [f"  sub {letters[c]} by {g};" for c, g in staff.items()]
    return "\n".join(out + ["} ss20;"])


def styles():
    out = []
    for tag, swap in swaps.items():
        out += [f"lookup {tag}_swap {{", *(f"  sub {a} by {b};" for a, b in swap.items()), f"}} {tag}_swap;"]
    for tag, (label, _) in sets.items():
        if tag == "ss04":
            continue
        out += [f"feature {tag} {{", f'  cvParameters {{ FeatUILabelNameID {{ name "{plain(label)}"; }}; }};', f"  lookup {tag}_swap;", f"}} {tag};"]
    out += ["feature zero {", "  lookup cv03_swap;", "} zero;"]
    for tag, (label, tags) in {**BUNDLES, "ss02": ("Square corners", ["ss02"]), "ss04": ("Italic letters", ["ss04"])}.items():
        out += [f"feature {tag} {{", f'  featureNames {{ name "{label}"; }};', *(f"  lookup {t}_swap;" for t in tags), f"}} {tag};"]
    return out


def plain(label):
    return "".join(c if ord(c) < 128 else f"\\{ord(c):04x}" for c in label)


# letters, numbers and punctuation can lean. Pictures, arrows and music stay upright, and are made of a dot of their own that never does
def leans(code):
    return code in (0x2C65, 0x2C66) or (code < 0x2190 and code not in (0xA9, 0xAE, 0x2122)) or 0x2150 <= code < 0x2160


upright = ({g for c, g in cmap.items() if not leans(c)} | set(staff.values()) | {".notdef"}) - {g for c, g in cmap.items() if leans(c)}
upright |= {new for swap in swaps.values() for old, new in swap.items() if old in upright}
for g in upright:
    for part in getattr(glyphs[g], "components", []):
        part.glyphName = part.glyphName.replace("dot", "still")
first = [".notdef", "space", "dot", "still", "speck"]
leaning = sorted(set(glyphs) - set(first) - upright)
MINE = 32  # empty places for characters people add on the website: some for letters, which lean, and as many for pictures, which don't
spare = [f"mine{i:02}" for i in range(MINE * 2)]
for g in spare:
    glyphs[g], widths[g] = Glyph(), 5 * CELL
order = first + leaning + spare + sorted(upright - set(first))
fb = FontBuilder(1000, isTTF=True)
fb.setupGlyphOrder(order)
fb.setupCharacterMap(cmap)
fb.setupGlyf(glyphs)
fb.setupHorizontalMetrics({g: (widths[g], getattr(fb.font["glyf"][g], "xMin", 0) or 0) for g in order})
# A line is 1.2 times as tall as the font, with the capitals in the middle of it. The win numbers only say how far an accent can reach
# before old Windows apps cut it off, and bit 7 of fsSelection keeps everyone else from using them, so it looks the same everywhere.
fb.setupHorizontalHeader(ascent=950, descent=-250)
fb.setupNameTable({
    "familyName": "omuo speck Variable", "styleName": "Regular", "uniqueFontIdentifier": "omuo speck Variable 1.4",
    "fullName": "omuo speck Variable", "psName": "OmuoSpeckVariable-Regular", "version": "Version 1.400",
    "copyright": "Copyright 2026 Niko (https://niko.computer)", "manufacturer": "omuo", "designer": "Niko",
    "vendorURL": "https://niko.computer/things/omuo-speck", "designerURL": "https://niko.computer",
    "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.", "licenseInfoURL": "https://openfontlicense.org",
})
fb.setupOS2(version=4, fsSelection=0x40 | 0x80, sTypoAscender=950, sTypoDescender=-250, sTypoLineGap=0, usWinAscent=1500, usWinDescent=500, sCapHeight=700, sxHeight=500, usWeightClass=400, fsType=0)
fb.setupPost()
fb.font["head"].fontRevision = 1.4

# Leave the dots exactly where they are drawn. Without this, browsers nudge whole rows on to the nearest pixel and the gaps come out uneven.
for g in fb.font["glyf"].glyphs.values():
    if g.isComposite():
        for part in g.components:
            part.flags &= ~0x0004
prep = fb.font["prep"] = newTable("prep")
prep.program = Program()
prep.program.fromAssembly(["PUSHW[ ]", "511", "SCANCTRL[ ]", "PUSHB[ ]", "4", "SCANTYPE[ ]", "PUSHB[ ]", "3 1", "INSTCTRL[ ]"])
fb.font["maxp"].maxStackElements = 8  # room for the little program above
gasp = fb.font["gasp"] = newTable("gasp")
gasp.version, gasp.gaspRange = 1, {0xFFFF: 0x000A}
fb.setupFvar([("wght", 100, 400, 1000, "Weight"), ("ROND", 0, 100, 100, "Roundness"), ("slnt", -20, 0, 0, "Slant"), ("SPAC", -100, 0, 200, "Spacing")], [
    {"location": {"wght": w, "ROND": 100, "slnt": -ITALIC * i, "SPAC": 0}, "stylename": f"{n} Italic".replace("Regular ", "") if i else n} for i in (0, 1) for n, w in WEIGHTS.items()])


def box(radius):
    """disc() with its corners pushed out into a square, point for point"""
    q = radius * .92  # a full square has more ink than a circle, so it's drawn a little smaller
    on = [(q, 0), (q, -q), (0, -q), (-q, -q), (-q, 0), (-q, q), (0, q), (q, q)]
    return [p for i in range(8) for p in (on[i], tuple((a + b) / 2 for a, b in zip(on[i], on[(i + 1) % 8])))]


round_, minus, plus, most = (disc(z).coordinates for z in (REGULAR, THIN, BLACK, EXTRA))
AT = (900 - 400) / (1000 - 400)  # how far along Black is


def step(*parts):
    """the moves that take the regular dot to another, less the ones already made"""
    return [tuple(round(sum(k * p[i][a] for k, p in parts)) for a in (0, 1)) for i in range(16)] + [(0, 0)] * 4


def push(*parts):
    """the moves that lean a square dot with the letter, so its edges line up with the ones above and below. Round ones only slide"""
    return [(round(sum(k * box(z)[i][1] for k, z in parts) * SLANT), 0) for i in range(16)] + [(0, 0)] * 4


def slide(name):
    """each dot of a letter moves sideways, further the higher it is. Around the middle of the small letters, so it doesn't drift"""
    return [TupleVariation({"slnt": (-1, -1, 0)}, [(round((part.y - 250) * SLANT), 0) for part in glyphs[name].components] + [(0, 0)] * 4)]


grow = [
    TupleVariation({"wght": (-1, -1, 0)}, step((1, minus), (-1, round_))),
    TupleVariation({"wght": (0, AT, 1)}, step((1, plus), (-1, round_))),
    TupleVariation({"wght": (AT, 1, 1)}, step((1, most), (-1, round_))),
    TupleVariation({"ROND": (-1, -1, 0)}, step((1, box(REGULAR)), (-1, round_))),
    TupleVariation({"wght": (-1, -1, 0), "ROND": (-1, -1, 0)}, step((1, box(THIN)), (-1, box(REGULAR)), (-1, minus), (1, round_))),
    TupleVariation({"wght": (0, AT, 1), "ROND": (-1, -1, 0)}, step((1, box(BLACK)), (-1, box(REGULAR)), (-1, plus), (1, round_))),
    TupleVariation({"wght": (AT, 1, 1), "ROND": (-1, -1, 0)}, step((1, box(EXTRA)), (-1, box(REGULAR)), (-1, most), (1, round_))),
]
moves = {"still": grow, "dot": grow + [
    TupleVariation({"ROND": (-1, -1, 0), "slnt": (-1, -1, 0)}, push((1, REGULAR))),
    TupleVariation({"wght": (-1, -1, 0), "ROND": (-1, -1, 0), "slnt": (-1, -1, 0)}, push((1, THIN), (-1, REGULAR))),
    TupleVariation({"wght": (0, AT, 1), "ROND": (-1, -1, 0), "slnt": (-1, -1, 0)}, push((1, BLACK), (-1, REGULAR))),
    TupleVariation({"wght": (AT, 1, 1), "ROND": (-1, -1, 0), "slnt": (-1, -1, 0)}, push((1, EXTRA), (-1, REGULAR))),
], **{g: slide(g) for g in leaning if getattr(glyphs[g], "components", None)}}
# The gap after a letter is one dot. This slider takes it from none to three, in hundredths of a dot. The staff has no gaps, or its lines would break
for g in order:
    if widths[g] and not g.startswith("staff") and g not in ("dot", "still") and g not in holds:
        n = len(getattr(glyphs[g], "components", None) or getattr(glyphs[g], "coordinates", None) or [])
        moves.setdefault(g, [])
        moves[g] = moves[g] + [TupleVariation({"SPAC": peak}, [(0, 0)] * (n + 1) + [(by, 0), (0, 0), (0, 0)]) for peak, by in (((-1, -1, 0), -100), ((0, 1, 1), 200))]
fb.setupGvar(moves)
addOpenTypeFeaturesFromString(fb.font, rules())
fb.font["OS/2"].recalcUnicodeRanges(fb.font)

for folder in ("fonts", "web", "adjustable"):
    (HERE / folder).mkdir(exist_ok=True)
adjustable = HERE / "adjustable" / "omuo-speck.ttf"
master = io.BytesIO()
fb.save(master)
addFeatureVariations(fb.font, [([{"slnt": (-1, -.3)}], swaps["ss04"])], featureTag="rvrn")  # past 6 degrees, the italic letters come in by themselves
fb.save(adjustable)
fb.font.flavor = "woff2"
fb.font.save(adjustable.with_suffix(".woff2"))


def plain_font(label, weight, italic=False):
    """one weight on its own. iPhones draw the adjustable font at its thinnest whatever weight they're asked for, and these always work"""
    font = instancer.instantiateVariableFont(TTFont(io.BytesIO(master.getvalue())), {"wght": weight, "ROND": 100, "slnt": -ITALIC * italic, "SPAC": 0})
    if italic:  # the italic letters move in for good
        for old, new in swaps["ss04"].items():
            font["glyf"][old], font["hmtx"][old] = font["glyf"][new], font["hmtx"][new]
        font["post"].italicAngle, font["hhea"].caretSlopeRise, font["hhea"].caretSlopeRun = -ITALIC, 1000, round(1000 * SLANT * ITALIC / 20)
    basic = label in ("Regular", "Bold")  # old apps only know these two, so the others look like families of their own to them
    whole_label = f"{label} Italic".replace("Regular ", "") if italic else label
    names = {1: "omuo speck" if basic else f"omuo speck {label}", 2: whole_label if basic else "Italic" if italic else "Regular", 3: f"omuo speck {whole_label} 1.4", 4: f"omuo speck {whole_label}", 6: f"OmuoSpeck-{whole_label.replace(' ', '')}"}
    if not basic:
        names |= {16: "omuo speck", 17: whole_label}
    for n in (1, 2, 3, 4, 6, 16, 17, 25):
        font["name"].removeNames(nameID=n)
    for n, text in names.items():
        font["name"].setName(text, n, 3, 1, 0x409)
        font["name"].setName(text, n, 1, 0, 0)
    bold = label == "Bold"
    font["OS/2"].usWeightClass, font["OS/2"].fsSelection, font["head"].macStyle = weight, 0x80 | (0x20 * bold | italic if bold or italic else 0x40), bold | italic << 1
    return font


def save_one(style):
    label, weight, italic = style
    font, file = plain_font(label, weight, italic), f"omuo-speck-{label}{'Italic' * italic}".replace(" ", "").replace("RegularItalic", "Italic")
    font.save(HERE / "fonts" / f"{file}.ttf")
    font.flavor = "woff2"
    font.save(HERE / "web" / f"{file}.woff2")


styles_made = [(*w, i) for i in (False, True) for w in WEIGHTS.items()]
if "fork" in multiprocessing.get_all_start_methods():  # all at once where the computer can, one by one on Windows
    fork, many = multiprocessing.get_context("fork"), multiprocessing.cpu_count()
    workers = [fork.Process(target=lambda mine: [save_one(one) for one in mine], args=(styles_made[i::many],)) for i in range(min(many, len(styles_made)))]
    for w in workers:
        w.start()
    for w in workers:
        w.join()
    if any(w.exitcode for w in workers):
        raise SystemExit("some of the fonts couldn't be made")
else:
    for one in styles_made:
        save_one(one)
whole = (HERE / "web" / "omuo-speck-Regular.woff2").read_bytes()

# A plain font for pages with sliders. The page writes a new dot over the old one, so any weight and roundness works in every browser.
# The dot is stored at full length, so another always fits in the same 96 bytes.
font = plain_font("Extra Black", 1000)  # the biggest dot, so every letter's box has room for it
font.recalcBBoxes, font["glyf"].padding = False, 4
shape_ = disc(EXTRA)
flat = [(b[0] - a[0], b[1] - a[1]) for a, b in zip([(0, 0), *shape_.coordinates], shape_.coordinates)]
flags = bytes(f & 1 for f in shape_.flags)
font["glyf"]["dot"], font["glyf"]["still"] = (Glyph(struct.pack(">5hHH", 1, -EXTRA, -EXTRA, EXTRA, EXTRA, 15, 0) + flags + struct.pack(">32h", *(x for x, _ in flat), *(y for _, y in flat)) + bytes(2)) for _ in range(2))
dial = io.BytesIO()
font.save(dial)
dial = dial.getvalue()
tables = {dial[i:i + 4]: (i + 4, *struct.unpack(">2L", dial[i + 8:i + 16])) for i in range(12, 12 + 16 * struct.unpack(">H", dial[4:6])[0], 16)}
start, end = TTFont(io.BytesIO(dial))["loca"][order.index("dot")], TTFont(io.BytesIO(dial))["loca"][order.index("speck")]
assert end - start == 192, end - start
ids = sorted(order.index(g) for g in holds)
runs = [[a, a + 1] for a in ids if a - 1 not in ids]
for run in runs:
    while run[1] in ids:
        run[1] += 1
COUNT = len([c for c in cmap if not 0xFB50 <= c < 0xFEFD])  # those are other shapes of the same letters
DOT = {"holds": runs, "at": [tables[b"glyf"][1] + start, tables[b"glyf"][1] + start + 96], "leaning": [len(first), len(first) + len(leaning) + MINE], "mine": [len(first) + len(leaning), MINE], "slant": round(SLANT, 5), "sum": tables[b"glyf"][0], "head": tables[b"head"][1] + 8, "sizes": [THIN, REGULAR, BLACK, EXTRA],
       "round": [n for p in disc(1000).coordinates for n in p], "square": [round(n) for p in box(1000) for n in p]}

# the page that shows it all carries the font and the names inside it, so it's one file that opens anywhere
page = HERE / "specimen.html"
html = page.read_text(encoding="utf8")
named = {c for _, _, c in icons}
GROUPS = {"Latin": [(0x21, 0x300), (0x1E00, 0x1F00), (0x2C65, 0x2C67)], "Cyrillic": [(0x400, 0x530)], "Greek": [(0x370, 0x400)], "Hebrew": [(0x590, 0x600)], "Arabic": [(0x600, 0x700)], "Georgian": [(0x10A0, 0x1100)], "Armenian": [(0x530, 0x590)], "Japanese kana": [(0x3040, 0x3100)], "Thai": [(0xE00, 0xE80)], "Lao": [(0xE80, 0xF00)], "Ethiopic": [(0x1200, 0x1380)], "Cherokee": [(0x13A0, 0x1400)], "Osage": [(0x104B0, 0x10500)], "Tifinagh": [(0x2D30, 0x2D80)], "Canadian syllabics": [(0x1400, 0x1680), (0x18B0, 0x1900), (0x11AB0, 0x11AC0)], "Signs and symbols": [(0x21, 0xC0), (0x2000, 0x2C00)]}
letters = {name: "".join(chr(c) for a, b in spans for c in range(a, b) if c in cmap and (chr(c).isalpha() if name != "Signs and symbols" else not chr(c).isalpha() and (c not in named or c < 0x2300) and c not in (0xA0, 0x2009, 0x202F))) for name, spans in GROUPS.items()}
styles_shown = [[t, BUNDLES[t][0] if t in BUNDLES else "Square corners"] for t in ("ss01", "ss02", "ss03", "ss05")] + [[t, l, "".join(chr(c) for c, _ in g)] for t, (l, g) in sets.items() if t != "ss04"]
for mark, value in (("STYLES", json.dumps(styles_shown, ensure_ascii=False)), ("LETTERS", json.dumps(letters, ensure_ascii=False)), ("FONT", "data:font/woff2;base64," + base64.b64encode(whole).decode()), ("DOT", json.dumps(DOT)), ("DIAL", json.dumps(base64.b64encode(gzip.compress(dial, 9, mtime=0)).decode())), ("ICONS", json.dumps([[n, chr(c)] for n, _, c in icons if n != "box"], ensure_ascii=False))):
    html, n = re.subn(rf"/\*{mark}\*/.*?/\*END\*/", lambda _: f"/*{mark}*/{'src: url(' + value + ')' if mark == 'FONT' else value}/*END*/", html, flags=re.S)
    assert n == 1, mark
page.write_text(html, encoding="utf8", newline="\n")
print(f"{COUNT} characters, {len(icons)} with names, {len(order)} drawings. {len(whole) / 1024:.0f} KB")
