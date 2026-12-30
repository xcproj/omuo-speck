"""Makes the two downloads in dist/: python pack.py, after make.py and world.py"""

import zipfile
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).parent
UNIFONT = """The characters in small dots are from GNU Unifont 16.0.04 (https://unifoundry.com/unifont), under this same licence:
Copyright (c) 1998-2024 Roman Czyborra, Paul Hardy, Qianqian Fang, Andrew Miller, Johnnie Weaver, David Corbett, Nils Moskopp,
Rebecca Bettencourt, Minseo Lee, Ho-Seok Ee, et al.

"""
START = "These fonts have every character of omuo speck and 54,000 more, in dots half the size.\nThey have the same name as the smaller ones, so if you have those, take them off your computer first.\n"


def pack(which):
    file = HERE / "dist" / f"{which}.zip"
    licence = (HERE / "OFL.txt").read_text(encoding="utf8")
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        if which == "omuo-speck":
            for folder in ("fonts", "web", "adjustable"):
                for f in sorted((HERE / folder).iterdir()):
                    z.write(f, f"{which}/{folder}/{f.name}")
            z.write(HERE / "specimen.html", f"{which}/specimen.html")
            z.writestr(f"{which}/OFL.txt", licence)
        else:
            for f in sorted((HERE / "world").glob("*.ttf")):
                z.write(f, f"{which}/{f.name}")
            z.writestr(f"{which}/READ ME FIRST.txt", START)
            first, rest = licence.split("\n", 1)
            z.writestr(f"{which}/OFL.txt", f"{first}\n\n{UNIFONT}{rest.lstrip()}")
    return f"{file.name}: {file.stat().st_size / 1e6:.1f} MB"


if __name__ == "__main__":
    (HERE / "dist").mkdir(exist_ok=True)
    with Pool(2) as pool:
        print(*pool.map(pack, ["omuo-speck", "omuo-speck-world"]), sep="\n")
