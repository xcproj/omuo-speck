"""Canadian syllabics, for Cree, Inuktitut, Ojibwe, Naskapi, Dene, Carrier, Blackfoot and more.

A consonant is a shape, and its vowel is the way the shape faces. So each shape is drawn once, facing up, and turned to make the others.
Long vowels get a dot on top and a W gets a dot at the side. Which ones a character wears is read from its Unicode name.
"""

import re
import unicodedata

# Shapes, rows from the top. Several to a block, like glyphs.txt. The last row stands on the baseline.
DRAWN = """
= 1401 142F 144C 1450 146B 1489 14A3 14ED 14F4
####### #.....# #....# ####.. .###. .##. #### #... #...
#.....# #.....# #....# ....#. #...# #..# ...# #... #...
.#...#. .#...#. #....# .....# #...# #..# ...# #... ###.
.#...#. .#...#. #....# .....# .#### ...# ...# #... ...#
..#.#.. ..#.#.. #....# .....# ....# ...# ...# .### ...#
..#.#.. ..#.#.. #....# ....#. ....# ...# ...# ...# ...#
...#... ...#... .####. ####.. ....# ...# ...# ...# ...#

= 14C2 14D5 1510 1513 1526 1542 1548 15A0 1586
...... ...... .#... ....... ...#. ....... ####. ....#.. .###.
...... ...... #.#.. ....... ..#.. ....... ....# .....#. #...#
.##### .##### #.#.. .##.... .#... #...### ....# .###### #...#
#..#.. #..... ..#.. #..#..# ##### #...#.. ####. #...... .####
#..#.. #..... ..#.. #..#..# ....# #...#.. #.... #...... ..#.#
#..#.. #..... ..#.# #..#..# ....# #...#.. #.... #...... .#..#
.##... .##... ...#. ....##. ....# .###... #.... .##.... #...#

= 1553 155E 156B 1570 1574 158A 1597 15A7
.##...# .#...# #..#..# #.#.#.# .###... .##... .###. ...#..
#..#..# #.#..# #..#..# #.#.#.# #...#.. #..#.. #...# ..#...
#..#.#. #.#..# #..#..# #..#..# #...#.. #..#.. #.#.# .#....
.##..#. ###..# #.....# #.....# .####.. ...#.. .##.# #####.
.#..#.. #....# #.....# #.....# ....#.. ...#.. ....# ....#.
..#.#.. #....# .#...#. .#...#. ....#.# ...#.# ....# ...###
...#... .####. ..###.. ..###.. ....##. ...##. ....# ....#.

= 15AF 15B0 15B4 15B8 15BC 15C0 157C 14BF 166D
#.... #.## ##### ###..# #...# .##..# #...# .###. #...#
#.... #.## #.... #.#..# ##.#. #..#.# #...# #...# #...#
#.... #... #.... #.#..# #.#.. #..#.# #...# ....# .#.#.
####. #... ####. #..##. #.... #..#.# ##### ...#. ..#..
#...# #... #.... #..... #.... ...#.# #...# ..#.. .#.#.
#...# #... #.... #..... #.... ....## #...# .#... #...#
####. #... #.... #..... #.... .....# #...# ##### #...#

= 14EC
...#
.##.
#...
.###
#...
.##.
...#

= 15C4 15CA 15D0 15D6 15DC 15E2 15E8 15EF 15F5
#.....# #.....# #..#..# #..#..# ####### #.....# #.....# #..#..# #######
#.....# ####### #..#..# #..#..# #.....# ##...## #.....# #..#..# #..#..#
.#...#. .#...#. .#.#.#. .#.#.#. #.....# #.###.# ####### #..#..# #..#..#
.#####. .#...#. .#.#.#. .#####. #.....# #.....# #.....# #..#..# #..#..#
..#.#.. ..#.#.. ..###.. ..###.. #.....# #.....# #.....# #..#..# #..#..#
..#.#.. ..#.#.. ...#... ...#... .#...#. .#...#. .#...#. #..#..# #..#..#
...#... ...#... ...#... ...#... ..###.. ..###.. ..###.. .##.##. .##.##.

= 15FB 1602 1608 160E 1614 1615 161C 1622 1628
#..#..# #...... #...... #..###. ####### ####### #.....# ###...# #.....#
##.#.## #...... #...... #.#...# #...... .#..... .#####. ..#...# #...###
#.###.# #.....# #..#..# #.#...# #..###. #..###. #...... .#....# #....#.
#..#..# #.....# #..#..# #..#..# #.#...# #.#...# #..###. #.....# #.....#
#..#..# #.....# #..#..# #.....# #..#..# #..#..# #.#...# #.....# #.....#
#..#..# .#...#. #..#..# .#...#. #.....# #.....# #..#..# .#...#. .#...#.
.##.##. ..###.. .##.##. ..###.. .#####. .#####. .#####. ..###.. ..###..

= 162E 1634 163A 1640 1648 164E 1654 165B 1661 1667
###.### ......# ......# ##...## #.###.# #..#..# #..#..# #.###.# #.###.# #.###.#
..#.#.. ###.### ###.### ..#.#.. .#.#.#. .#.#.#. .#.#.#. .#.#.#. .#.#.#. .#.#.#.
.#...#. .#...#. .#...#. .#...#. #..#..# #..#..# ####### ####### #..#..# #.#.#.#
#.....# #.....# #.....# #.....# #.....# #..#..# #..#..# #..#..# #..#..# ##.#.##
#.....# #.....# #..#..# #.....# #.....# #..#..# #..#..# #..#..# #..#..# #..#..#
.#...#. .#...#. #..#..# .#...#. .#...#. #..#..# #..#..# #..#..# #..#..# #..#..#
..###.. ..###.. .##.##. ..###.. ..###.. .##.##. .##.##. .##.##. .##.##. .##.##.
"""
# The little ones that close a syllable. They hang from the height of the capitals, or a number says how far down they start.
FINALS = """
= 141C 141D 141E 141F 1420 1421 1422 1423 1424 1425 1426 1428/2 1429/1 142A
#.#.# ....#. ..#.. ..# #.. #.# .#. ##. .#. ..#.# #.# ### .#. ###
#.#.# ...#.# .#.#. .#. .#. #.# #.# ..# #.# .#.#. #.# ... ### .#.
#.#.# .#..#. .#.#. .#. .#. #.# #.# ..# #.# .#.#. #.# ... .#. .#.
.#.#. #.#... ##### #.. ..# .#. #.# ##. .#. #.#.. #.# ... ... .#.
..... .#.... ..... ... ... ... ... ... ... ..... ... ... ... ...

= 1449 144A 144B/3 1466 1483 1484 14A1 14A2 14BB 14BC 14BD 14BE 14D0
..# # #.. .## #.. ..# #.. ..# #.. ### ..# ##. .#..
.#. # ##. #.. #.. ..# #.. ..# #.. #.. ..# ..# #.#.
#.. # #.# #.. ##. .## #.# #.# #.. #.. ..# .#. #.#.
.#. # #.# .## #.# #.# .#. .#. ### ### ### ### .###
..# . ... ... ##. .## ... ... ... ... ... ... ....

= 14D1 14D2 14EA 14EB 1505 1506/3 1507 1508 1509 150A
#.# ..#. .#.. ..# #.. .## ..# #... #... ...#
#.# .#.# #... .#. ##. #.. .## #... ##.. ..##
#.# .#.# #... ..# ..# .#. #.. #... ..#. .#..
### ###. .### .#. ..# ..# #.. .### #..# #..#
... .... .... ..# ... ##. ... .... .##. .##.

= 1525 153E 153F 1540/2 1541/2 1550 1551 155D 156A 156F 157B 157D
.#..# #... .#.#. .#. #.# .## #.. ...#. .###. #.#.#.# ..#.. #.#
#.#.# #... #.#.# ### .#. #.. .#. ..#.# #.#.# .#...#. .##.. .#.
#.#.# #### #.#.# .#. #.# .## #.. .#.#. #..#. #.#.#.# #.##. #.#
#..#. ..#. #...# ... ... ..# .#. #.... #.... ....... ..#.# ...
..... .#.. ..... ... ... ..# #.. .##.. .###. ....... ..##. ...

= 1585 1595 1596 159F 15A6 15AE 15EE 1601 1646 1647 165A 167E 167F/1
.##.#.. .#.... .#..#.... #### .#.. .#.. ... #.# #### ..#.. .#. .#. ###
#...#.. #.#... #.##.#... .... #... ###. .#. #.# ..#. ##### ### ### ...
.##.##. .###.. .##.###.. .#.. #### .### .#. .#. .#.. ..#.. #.. .#. ###
..#.#.# ...#.# ......#.# #.#. ..#. ..#. .#. ... #### .#... ### ### ...
..#.##. ...### ......### .### .#.. .#.. ### ... .... ##### ..# .#. ...
....... ...... ......... .... .... .... ... ... .... ..#.. ### ... ...
....... ...... ......... .... .... .... ... ... .... ..... .#. ... ...

= 18D4 18D5 18D6 18D7 18D8 18D9 18DA 18DB 18DE 18F3 18F4 18F5/3
.#. .##. ##. .#. ### .### ..# ..#. .#. # ### ###
#.# #..# #.# #.# #.. #.#. .## .#.# #.# # #.. #..
#.# #..# ##. #.. #.. #.#. #.. .#.. .#. # #.. ###
#.# #..# #.. #.. #.. .#.. #.. #.#. ... # #.. ..#
... .... ... ... ... .... ... .#.. ... . ... ###
"""
TOP = 6


def read(text):
    found = {}
    for block in text.strip().split("\n\n"):
        head, *rows = block.splitlines()
        rows = [r.split() for r in rows]
        for i, code in enumerate(head[2:].split()):
            code, _, down = code.partition("/")
            grid = [r[i] for r in rows]
            assert len({len(r) for r in grid}) == 1 and not set("".join(grid)) - set("#."), code
            assert int(code, 16) not in found, code
            found[int(code, 16)] = ({(x, TOP - int(down or 0) - y) for y, r in enumerate(grid) for x, c in enumerate(r) if c == "#"}, len(grid[0]))
    return found


def mirror(s):
    return {(s[1] - 1 - x, y) for x, y in s[0]}, s[1]


def flip(s):  # top to bottom, staying on the same rows
    rows = [y for _, y in s[0]]
    return {(x, min(rows) + max(rows) - y) for x, y in s[0]}, s[1]


def turn(s):
    return mirror(flip(s))


def lay(s):  # what was on the left goes to the top. Only for the ones seven dots wide
    return {(TOP - y, TOP - x) for x, y in s[0]}, 7


def beside(*parts, gap=1):
    dots, at = set(), 0
    for d, w in parts:
        dots |= {(x + at, y) for x, y in d}
        at += w + gap
    return dots, at - gap


def add(s, *more):
    """puts dots on, and moves it all along if some of them stick out on the left"""
    dots = s[0] | set(more)
    left = min(0, min(x for x, _ in dots))
    return {(x - left, y) for x, y in dots}, max(s[1], max(x for x, _ in dots) + 1) - left


def build():
    got = {**read(DRAWN), **read(FINALS)}

    def four(e, i, o, a, how):
        """the first one is drawn, facing the way of E"""
        s = got[e]
        got[i], got[o], got[a] = {
            "spin": lambda: (flip(s), lay(s), mirror(lay(s))),
            "mirror": lambda: (mirror(s), turn(s), flip(s)),
            "stand": lambda: (mirror(s), flip(s), turn(s)),
        }[how]()

    four(0x1401, 0x1403, 0x1405, 0x140A, "spin")
    four(0x142F, 0x1431, 0x1433, 0x1438, "spin")
    got[0x144E], got[0x1455] = flip(got[0x144C]), mirror(got[0x1450])
    four(0x146B, 0x146D, 0x146F, 0x1472, "mirror")
    # KO is KE upside down, and KA its mirror
    got[0x146F], got[0x1472] = flip(got[0x146B]), turn(got[0x146B])
    four(0x1489, 0x148B, 0x148D, 0x1490, "stand")
    four(0x14A3, 0x14A5, 0x14A7, 0x14AA, "stand")
    for e, i, o, a in ((0x14C0, 0x14C2, 0x14C4, 0x14C7), (0x14D3, 0x14D5, 0x14D7, 0x14DA)):
        got[e], got[o], got[a] = mirror(got[i]), turn(got[i]), flip(got[i])
    got[0x14EF], got[0x14F1] = mirror(got[0x14ED]), mirror(got[0x14F4])
    got[0x1511], got[0x1515] = mirror(got[0x1510]), mirror(got[0x1513])
    four(0x1526, 0x1528, 0x152A, 0x152D, "stand")
    got[0x1543], got[0x1544], got[0x1546] = mirror(got[0x1542]), turn(got[0x1542]), flip(got[0x1542])
    got[0x154A], got[0x154B], got[0x154D] = flip(got[0x1548]), mirror(got[0x1548]), turn(got[0x1548])
    four(0x1553, 0x1555, 0x1557, 0x1559, "spin")
    e = got[0x155E]
    got[0x155F], got[0x1560], got[0x1561] = mirror(e), flip(e), turn(e)
    wide = {(x + (x > 3), y) for x, y in e[0]} | {(4, 0)}, 7  # a dot wider, so it can lie down
    got[0x1564], got[0x1566] = lay(wide), mirror(lay(wide))
    four(0x156B, 0x156C, 0x156D, 0x156E, "spin")
    four(0x1570, 0x1571, 0x1572, 0x1573, "spin")
    for e, i, o, a in ((0x1574, 0x1575, 0x1577, 0x1579), (0x158A, 0x158B, 0x158C, 0x158D), (0x1597, 0x1598, 0x1599, 0x159A), (0x1586, 0x1587, 0x1588, 0x1589),
                       (0x15A7, 0x15A8, 0x15AA, 0x15AC), (0x15C0, 0x15C1, 0x15C2, 0x15C3)):
        four(e, i, o, a, "stand")
    got[0x1552] = mirror(got[0x14EC])
    got[0x15A2], got[0x15A4] = turn(got[0x15A0]), flip(got[0x15A0])
    for e in (0x15B0, 0x15B4, 0x15B8, 0x15BC):
        got[e + 1], got[e + 2], got[e + 3] = turn(got[e]), flip(got[e]), mirror(got[e])
    for i, n in enumerate((0x14C0, 0x14C2, 0x14C4, 0x14C7)):  # Woods Cree TH is N with a line over it
        got[0x159B + i] = add(got[n], *((x, 6) for x in range(got[n][1])))

    # Carrier. Each shape makes six: up, down, right, right with a bar in it, right with a dot in it, left
    CARRIER = {0x15C4: 1, 0x15CA: 3, 0x15D0: 1, 0x15D6: 1, 0x15DC: 3, 0x15E2: 4, 0x15E8: 4, 0x15EF: 3, 0x15F5: 3, 0x15FB: 4, 0x1602: 3, 0x1608: 4, 0x160E: 3, 0x161C: 5,
               0x1622: 3, 0x1628: 3, 0x162E: 3, 0x1634: 3, 0x163A: 4, 0x1640: 3, 0x1648: 4, 0x164E: 4, 0x1654: 4, 0x165B: 4, 0x1661: 4, 0x1667: 5}

    def six(u, o, e, ee, i, a, at):
        s = got[u]
        got[o], got[e] = turn(s), lay(s)
        got[a] = mirror(got[e]) if u not in (0x1602, 0x1608, 0x160E, 0x1614, 0x161C, 0x1622, 0x1628, 0x1634, 0x163A) else turn(got[e])
        d = got[e][0]
        if u in (0x160E, 0x1614, 0x161C):  # the curl gets a bar on its end, or lets go of a dot
            got[ee] = d | {(at, y) for y in (2, 3, 4)}, 7
            got[i] = (d - {(at, 3)} | {(at, 2)}, 7)
        else:
            got[ee] = d | {(at, y) for y in (2, 3, 4)}, 7
            got[i] = d - {(at - 1, 3), (at + 1, 3)} | {(at, 3)}, 7

    for u, at in CARRIER.items():
        six(u, *range(u + 1, u + 6), at)
    six(0x1614, 0x1616, 0x1617, 0x1618, 0x1619, 0x161B, 4)
    got[0x161A] = flip(lay(got[0x1615]))
    for code, base in ((0x1408, 0x1405), (0x1436, 0x1433), (0x1453, 0x1450)):
        at = {0x1405: 2, 0x1433: 1, 0x1450: 2}[base]
        got[code], got[code + 1] = add(got[base], *((at, y) for y in (2, 3, 4))), add(got[base], (at, 3))

    # the ones with something in front or behind
    tick, slant = ({(0, 6), (0, 5), (0, 4)}, 1), ({(0, 6), (0, 5), (1, 4), (1, 3)}, 2)
    small_r, ng, nng = got[0x1550], got[0x1595], got[0x1596]
    for i, b in enumerate((0x144C, 0x144E, 0x1450, 0x1455)):
        got[0x1467 + i] = beside(got[b], tick)
    for i, b in enumerate((0x146B, 0x146D, 0x146F, 0x1472)):
        got[0x1485 + i] = beside(got[b], tick)
    for i, b in enumerate((0x1401, 0x1403, 0x1405, 0x140A)):
        got[0x142B + i] = beside(got[b], slant)
    for b, q, g, n in ((0x146B, 0x166F, 0x1670, None), (0x146D, 0x157F, 0x158F, 0x1671), (0x146F, 0x1581, 0x1591, 0x1673), (0x1472, 0x1583, 0x1593, 0x1675)):
        got[q] = beside(small_r, got[b])
        c = {0x146B: 0x1489, 0x146D: 0x148B, 0x146F: 0x148D, 0x1472: 0x1490}[b]
        got[g] = beside(ng, got[c])
        if n:
            got[n] = beside(nng, got[c])
    s = {(0, 8), (0, 6), (0, 5), (1, 5), (2, 5), (2, 4), (2, 3), (2, 1)}, 3
    got[0x150B] = s
    for i, b in enumerate((0x1438, 0x1455, 0x1472, 0x1490)):
        got[0x150C + i] = beside(s, got[b])
    got[0x1427], got[0x18DF], got[0x166E] = ({(0, 3)}, 1), ({(0, 6)}, 1), ({(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)}, 3)
    got[0x18DC], got[0x18DD] = add(got[0x141E], (-2, 4)), add(got[0x141E], (6, 4))

    # everything else is one of those with marks on
    names = {c: unicodedata.name(chr(c), "").replace("CANADIAN SYLLABICS ", "") for c in (*range(0x1400, 0x1680), *range(0x18B0, 0x18F6))}
    code_of = {n: c for c, n in names.items()}

    def wear(code, over="", side=""):
        dots, width = got[code]
        top = max(y for _, y in dots)
        across = [x for x, y in dots if y == top]
        middle = (min(across) + max(across)) // 2
        more = {"": [], "dot": [(middle, top + 2)], "two": [(middle - 1, top + 2), (middle + 1, top + 2)], "slope": [(middle - 1, top + 2), (middle + 1, top + 3)],
                "ring": [(middle, top + 2), (middle - 1, top + 3), (middle + 1, top + 3), (middle, top + 4)],
                "ring dot": [(middle - 2, top + 2), (middle - 3, top + 3), (middle - 1, top + 3), (middle - 2, top + 4), (middle + 1, top + 3)]}[over]
        level = 3 if top > 4 else 2
        more += {"": [], "left": [(-2, level)], "right": [(width + 1, level)], "colon": [(-2, level + 1), (-2, level - 1)]}[side]
        return add(got[code], *more)

    AY = dict(zip(range(0x18B0, 0x18C6), "O A A A PO PA PO TA KA KA MA NO NA LA SO SA SHO SHA SHO YO YA RA".split()))
    for code, base in AY.items():
        got[code] = wear(code_of[base], "ring dot" if code == 0x18B2 else "ring", "left" if code in (0x18B3, 0x18B6, 0x18B9, 0x18C2) else "")
    ODD = {0x141B: (0x140A, "slope"), 0x1416: (0x1405, "slope"), 0x1448: (0x1438, "slope"), 0x14CF: (0x14C7, "two"), 0x18E1: (0x154A, "dot"), 0x18E2: (0x154D, "dot"),
           0x18C6: (0x14C2, "", "left"), 0x18C7: (0x14C2, "", "right"), 0x18C8: (0x14C2, "dot", "left"), 0x18C9: (0x14C2, "dot", "right"),
           0x18CA: (0x14C4, "", "left"), 0x18CB: (0x14C4, "", "right"), 0x18CC: (0x14C4, "dot", "left"), 0x18CD: (0x14C4, "dot", "right"),
           0x18CE: (0x1543, "", "left"), 0x18E0: (0x1543, "", "right"), 0x18E3: (0x155E, "", "right"), 0x18E4: (0x1566, "", "right"), 0x18E5: (0x156B, "", "right"),
           0x18E6: (0x156D, "dot"), 0x18E7: (0x156E, "dot"), 0x18E8: (0x1586, "", "right"), 0x18E9: (0x1588, "dot"), 0x18EA: (0x1597, "", "right"), 0x18EB: (0x1599, "dot"),
           0x18EC: (0x15C2, "dot"), 0x18ED: (0x15EF, "", "right"), 0x18EE: (0x15F1, "dot"), 0x18EF: (0x15F4, "dot"), 0x18F0: (0x15F4, "", "right"), 0x18F1: (0x1615, "dot"), 0x18F2: (0x161B, "", "right"),
           0x1677: (0x15A7, "", "right"), 0x1678: (0x15A8, "", "right"), 0x1679: (0x15A8, "dot", "right"), 0x167A: (0x15AA, "", "right"), 0x167B: (0x15AA, "dot", "right"),
           0x167C: (0x15AC, "", "right"), 0x167D: (0x15AC, "dot", "right"), 0x1672: (0x1671, "dot"), 0x1674: (0x1673, "dot"), 0x1676: (0x1675, "dot")}
    for code, how in ODD.items():
        got[code] = wear(*how)
    WHOSE = ("WEST-CREE ", "Y-CREE ", "NASKAPI ", "N-CREE ", "R-CREE ", "TH-CREE ", "NUNAVIK ")
    for code, name in names.items():
        if not name or code in got or code == 0x1400:
            continue
        whose = next((w for w in WHOSE if name.startswith(w)), "")
        parts = re.fullmatch(r"([^AEIOUW]*)(W?)(AAI|AA|II|OO|E|I|O|A)", name.removeprefix(whose))
        if not parts:
            raise SystemExit(f"{code:04X} {name} isn't drawn")
        consonant, w, vowel = parts.groups()
        own = whose if whose in ("N-CREE ", "TH-CREE ", "NUNAVIK ") else ""
        base = code_of[own + consonant + {"AAI": "I", "AA": "A", "II": "I", "OO": "O"}.get(vowel, vowel)]
        over = "two" if whose == "Y-CREE " and not w else {"AAI": "ring", "AA": "dot", "II": "dot", "OO": "dot"}.get(vowel, "")
        side = "" if not w else "colon" if whose == "NASKAPI " else "right" if whose == "WEST-CREE " else "left"
        got[code] = wear(base, over, side)
    # the newest ones, for Natsilingmiutut. H is S with a bar through its foot, and SHR is S with a hook
    si, so = got[0x14EF], got[0x14F1]
    hi = add(({(x + 1, y) for x, y in si[0]}, si[1] + 1), (0, 0), (2, 0))
    ho = add(so, (2, 6), (4, 6))
    shri = add(si, (4, 5), (5, 4))
    shro = add(so, (-1, 1), (-2, 2))
    got[0x11AB0], got[0x11AB2], got[0x11AB4] = hi, ho, mirror(ho)
    got[0x11AB6], got[0x11AB8], got[0x11ABA] = shri, shro, mirror(shro)
    for code in range(0x11AB0, 0x11ABC, 2):
        dots, width = got[code]
        at = sorted(x for x, y in dots if y == 6)[-1 if code < 0x11AB2 else len([x for x, y in dots if y == 6]) // 2]
        got[code + 1] = add(got[code], (at, 8))
    z = {(x, y) for x in range(5) for y in (0, 6)} | {(4, 5), (3, 4), (2, 3), (1, 2), (0, 1)}, 5
    n = {(x, y) for x in (0, 5) for y in range(7)} | {(1, 5), (2, 4), (3, 3), (3, 2), (4, 1)}, 6
    got[0x11ABC], got[0x11ABD], got[0x11ABE], got[0x11ABF] = z, mirror(z), n, mirror(n)
    got[0x1400] = {(0, 4), (1, 4), (2, 4), (0, 2), (1, 2), (2, 2)}, 3  # the hyphen
    return {c: (sorted(d), w) for c, (d, w) in sorted(got.items())}


if __name__ == "__main__":
    print(len(build()), "syllabics")
