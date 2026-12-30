"""Makes the fonts with every language: python world.py, after make.py. They go in world/, one for each weight.

Your letters stay as they are. Everything glyphs.txt doesn't have comes from GNU Unifont, which draws 60,000 characters on a grid
of 16 rows, set in dots half the size. unifont.hex.gz is Unifont 16.0.04 (https://unifoundry.com/unifont), under the same licence.
"""

import gzip
import math
import multiprocessing
import struct
import sys
import unicodedata
from pathlib import Path

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates

HERE = Path(__file__).parent
HALF, FOOT = 50, 13  # one step of the finer grid, and the row that stands on the baseline
# alphabets people write with today that live past the first 65,536 characters
FAR = [(0x104B0, 0x10500), (0x10D00, 0x10D40), (0x11100, 0x11150), (0x118A0, 0x11900), (0x16AC0, 0x16B00), (0x16E40, 0x16EA0), (0x1E100, 0x1E150), (0x1E2C0, 0x1E300), (0x1E900, 0x1E960), (0x16A40, 0x16A70), (0x11D60, 0x11DB0)]
# vowels that are written before the letter they follow
BEFORE = {0x93F, 0x94E, 0x9BF, 0x9C7, 0x9C8, 0xA3F, 0xABF, 0xB47, 0xBC6, 0xBC7, 0xBC8, 0xD46, 0xD47, 0xD48, 0xDD9, 0xDDA, 0xDDB, 0x1031, 0x1084, 0x17C1, 0x17C2, 0x17C3, 0x1B3E, 0x1B3F, 0xA9BA, 0xA9BB}
SCRIPTS = "dev2 deva bng2 beng gur2 guru gjr2 gujr ory2 orya tml2 taml tel2 telu knd2 knda mlm2 mlym sinh khmr mym2 mymr bali java".split()
REPH = ["..........####..", ".........#....#.", "..............#."]  # an r before another letter in Hindi
RAKAR = ["", "", "", "", "", "", "", "", "", "", "", "", "", ".......#........", "......#.#.......", ".....#...#......"]  # and one after it


KSSA = ["", "", "", "################", "....##......#...", "...#..#.....#...", "......#.....#...", "....##......#...", "......#.#####...", "...#..##....#...", "....##.#....#...", ".......#....#...", "........#...#..."]
JNYA = ["", "", "", "################", "............#...", "...#........#...", "...#..#######...", "...#.#......#...", "....##......#...", ".....####...#...", ".........#..#...", "....#....#..#...", ".....####...#..."]
AROUND = {0x103C, 0x1B3B, 0x1B3D, 0xA9BE, 0xA9BF, 0xA9C0, 0x17BE, 0x17BF, 0x17C0, 0xCCA, 0xCCB, 0xCC7, 0xCC8, 0xCC0}  # signs that wrap a letter or sit on it, so they take no room


def upright(code):  # these don't lean in an italic
    return 0x2190 <= code < 0x2C00 or 0x2E80 <= code < 0xA4D0 or 0xAC00 <= code < 0xD7B0 or 0xF900 <= code < 0xFB00 or 0xFE30 <= code < 0xFE50 or 0xFF00 <= code < 0xFFF0


def drawings(have):
    """-> {code: (rows as numbers, columns, how far to the left it goes)}"""
    out, back = {}, {}
    for line in gzip.open(HERE / "unifont.hex.gz", "rt", encoding="ascii"):
        kind, _, rest = line.strip().partition(" ")
        code, _, value = rest.partition(":")
        code = int(code, 16)
        if kind == "-":
            back[code] = int(value)
        elif (code not in have or 0x3000 <= code < 0x3100) and unicodedata.category(chr(code)) not in ("Cc", "Cs", "Co", "Cn") and code != 0xFEFF:
            if code > 0xFFFF and not any(a <= code < b for a, b in FAR):
                continue
            wide = len(value) // 16
            rows, wide = [int(value[i * wide:(i + 1) * wide], 16) for i in range(16)], wide * 4
            if code in (0x17BE, 0x17BF, 0x17C0, 0x17C4, 0x17C5):  # apps write the left half of these Khmer vowels themselves
                rows = [r & (0x07FF if code != 0x17C4 and code != 0x17C5 else 0x00FF) if i > 2 else r for i, r in enumerate(rows)]
            move = back.get(code, -wide if code > 0xFFFF and unicodedata.category(chr(code)) == "Mn" else 0)
            out[code] = (rows, wide, max(move, -wide))
    return out


def bits(rows):
    rows = list(rows) + [""] * (16 - len(rows))
    return [int(r.ljust(16, ".").replace("#", "1").replace(".", "0"), 2) for r in rows]


def halves(signs):
    """Hindi letters that lose their upright line when another letter follows, so the two join"""
    out = {}
    for code in (*range(0x915, 0x93A), *range(0x958, 0x960)):
        rows, wide, _ = signs[code]
        grid = [f"{r:016b}" for r in rows]
        stem = [x for x in range(9, 16) if all(g[x] == "1" for g in grid[3:13])]
        if stem:
            cut = stem[-1]
        elif code in (0x915, 0x92B, 0x958, 0x95E):  # k and ph have it in the middle, and lose a part of their right side
            cut = 13
            grid = [g if i < 8 else g[:12] + "0000" for i, g in enumerate(grid)]
        else:
            continue
        out[code] = ([int(g[:cut] + "0" * (16 - cut), 2) for g in grid], cut, 0)
    return out


def one(file):
    base = TTFont(file)
    glyf, hmtx, cmap = base["glyf"], base["hmtx"].metrics, base.getBestCmap()
    signs, lean = drawings(cmap), math.tan(math.radians(-base["post"].italicAngle))
    half = halves(signs)
    order = base.getGlyphOrder()[:]
    glyphs = {}

    # half of the dot this weight has, then every way to fill eight places in a row with it. A character is at most 32 of those
    dot = glyf["dot"] if base["post"].italicAngle == 0 else glyf["still"]
    small = Glyph()
    small.numberOfContours, small.endPtsOfContours, small.flags, small.program = dot.numberOfContours, dot.endPtsOfContours, dot.flags, dot.program
    small.coordinates = GlyphCoordinates([(round(x / 2), round(y / 2)) for x, y in dot.coordinates])
    small.recalcBounds(glyf)
    glyphs["fine"], hmtx["fine"] = small, (0, small.xMin)
    reach = small.xMax
    first = len(order)
    order.append("fine")

    def pieces(parts, box):
        """a glyph made of others, already packed, which is a lot faster than asking fontTools"""
        data = [struct.pack(">5h", -1, *box)]
        for i, (gid, x, y) in enumerate(parts):
            data.append(struct.pack(">HHhh", 0x0003 | (0x0020 if i + 1 < len(parts) else 0), gid, x, y))
        return Glyph(b"".join(data))

    for n in range(1, 256):
        at = [HALF * i + HALF // 2 for i in range(8) if n & (128 >> i)]
        glyphs[f"row{n:02X}"] = pieces([(first, x, 0) for x in at], (at[0] - reach, -reach, at[-1] + reach, reach))
        hmtx[f"row{n:02X}"] = (0, at[0] - reach)
        order.append(f"row{n:02X}")

    def put(name, rows, width, shift=0, stands=False):
        parts, xs, ys = [], [], []
        for r, row in enumerate(rows):
            y = (FOOT - r) * HALF + HALF // 2
            move = shift + (0 if stands else round((y - 250) * lean))
            for side in (0, 1):
                n = (row >> (8 * (1 - side))) & 255 if wide_ == 16 else (row if side == 0 else 0)
                if n:
                    parts.append((first + n, move + side * 8 * HALF, y))
                    xs += [move + side * 8 * HALF + HALF * i + HALF // 2 for i in range(8) if n & (128 >> i)]
                    ys.append(y)
        if parts:
            box = (min(xs) - reach, min(ys) - reach, max(xs) + reach, max(ys) + reach)
            glyphs[name] = pieces(parts, box)
            hmtx[name] = (width, box[0])
        else:
            glyphs[name] = Glyph()
            hmtx[name] = (width, 0)
        order.append(name)

    new = {}
    for code, (rows, wide_, back) in signs.items():
        if back and unicodedata.category(chr(code)) == "Mc" and code not in AROUND:  # a vowel that stands beside its letter gets room of its own
            body = 0
            for row in rows[3 if code < 0xA80 else 4:14]:
                body |= row
            if body:
                left, right = wide_ - body.bit_length(), wide_ - (body & -body).bit_length()
                new[code] = f"x{code:04X}"
                put(new[code], rows, (right - left + 1 + (code >= 0xA80)) * HALF, -left * HALF, upright(code))
                continue
        name = f"x{code:04X}"
        mark = back and unicodedata.category(chr(code))[0] == "M"
        put(name, rows, 0 if mark else wide_ * HALF, 0 if code in BEFORE or code == 0x103C or not mark else back * HALF, upright(code))
        new[code] = name
    wide_ = 16
    for code, (rows, width, _) in half.items():
        put(f"x{code:04X}.half", rows, width * HALF)
    put("kssa", bits(KSSA), 16 * HALF)
    put("jnya", bits(JNYA), 16 * HALF)
    put("reph", bits(REPH), 0, -16 * HALF)
    put("rakar", bits(RAKAR), 0, -16 * HALF)
    assert len(order) < 65536, len(order)

    base.setGlyphOrder(order)
    glyf.glyphOrder = order
    glyf.glyphs.update(glyphs)
    glyf._reverseGlyphOrder = {}
    for table in base["cmap"].tables:
        table.cmap.update({c: g for c, g in new.items() if table.format == 12 or c < 0x10000})
    if not any(t.format == 12 for t in base["cmap"].tables):
        for platform, encoding in ((0, 4), (3, 10)):
            t = CmapSubtable.newSubtable(12)
            t.platformID, t.platEncID, t.language, t.cmap = platform, encoding, 0, {**cmap, **new}
            base["cmap"].tables.append(t)
    features(base, half)
    os2 = base["OS/2"]
    os2.recalcUnicodeRanges(base)
    os2.recalcCodePageRanges(base)
    os2.recalcAvgCharWidth(base)
    name = base["name"]
    name.setName(name.getDebugName(3) + " World", 3, 3, 1, 0x409)
    name.setName(name.getDebugName(0) + ". Portions " + UNIFONT, 0, 3, 1, 0x409)
    # boxes are already known, and working them out again takes minutes
    base.recalcBBoxes = False
    base["maxp"].numGlyphs = len(order)
    base["maxp"].maxComponentElements = max(base["maxp"].maxComponentElements, 32)
    base["maxp"].maxComponentDepth = 2
    base["maxp"].maxCompositePoints = max(base["maxp"].maxCompositePoints, 256 * 16)
    base["maxp"].maxCompositeContours = max(base["maxp"].maxCompositeContours, 256)
    base["hhea"].advanceWidthMax = max(a for a, _ in hmtx.values())
    base["head"].xMin, base["head"].yMin, base["head"].xMax, base["head"].yMax = -900, -600, 1500, 1500
    out = HERE / "world" / file.name.replace("omuo-speck", "omuo-speck-world")
    base.save(out)
    return out.name, len(base.getBestCmap()), len(order), out.stat().st_size


UNIFONT = "Copyright © 1998-2024 Roman Czyborra, Paul Hardy, Qianqian Fang, Andrew Miller, Johnnie Weaver, David Corbett, Nils Moskopp, Rebecca Bettencourt, Minseo Lee, Ho-Seok Ee, et al."


def features(font, half):
    """adds the joining letters of Hindi, and tells apps which alphabets put a vowel before its letter"""
    text = "\n".join(["languagesystem dev2 dflt;", "languagesystem deva dflt;", "feature akhn { sub x0915 x094D x0937 by kssa; sub x091C x094D x091E by jnya; } akhn;",
                      "feature rphf { sub x0930 x094D by reph; } rphf;", "feature blwf { sub x094D x0930 by rakar; sub x0930 x094D by rakar; } blwf;",
                      "feature half {", *(f"  sub x{c:04X} x094D by x{c:04X}.half;" for c in half), "} half;"])
    other = TTFont()
    other.setGlyphOrder(font.getGlyphOrder())
    addOpenTypeFeaturesFromString(other, text)
    mine, theirs = font["GSUB"].table, other["GSUB"].table
    lookups, tags = len(mine.LookupList.Lookup), len(mine.FeatureList.FeatureRecord)
    mine.LookupList.Lookup += theirs.LookupList.Lookup
    for record in theirs.FeatureList.FeatureRecord:
        record.Feature.LookupListIndex = [i + lookups for i in record.Feature.LookupListIndex]
        mine.FeatureList.FeatureRecord.append(record)
    plain = next(r for r in mine.ScriptList.ScriptRecord if r.ScriptTag == "DFLT").Script.DefaultLangSys
    for tag in SCRIPTS:
        record = otTables.ScriptRecord()
        record.ScriptTag, record.Script = tag, otTables.Script()
        record.Script.LangSysRecord = []
        system = record.Script.DefaultLangSys = otTables.DefaultLangSys()
        system.ReqFeatureIndex, system.LookupOrder = 0xFFFF, None
        more = list(range(tags, tags + len(theirs.FeatureList.FeatureRecord))) if tag in ("dev2", "deva") else []
        system.FeatureIndex = plain.FeatureIndex + more
        mine.ScriptList.ScriptRecord.append(record)
    mine.ScriptList.ScriptRecord.sort(key=lambda r: r.ScriptTag)
    for t in (mine.LookupList, mine.FeatureList, mine.ScriptList):
        for attribute in ("LookupCount", "FeatureCount", "ScriptCount"):
            if hasattr(t, attribute):
                delattr(t, attribute)


if __name__ == "__main__":
    (HERE / "world").mkdir(exist_ok=True)
    files = [f for f in sorted((HERE / "fonts").glob("*.ttf")) if len(sys.argv) < 2 or f.stem.split("-")[-1] in sys.argv[1:]]
    with multiprocessing.Pool(min(4, len(files))) as pool:
        for name, characters, drawn, size in pool.imap(one, files):
            print(f"{name}: {characters} characters, {drawn} drawings, {size / 1e6:.1f} MB", flush=True)
