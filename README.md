# omuo speck

A free font made entirely of dots. Every letter sits on the same grid, and every line is one dot thick.

[Try it here](https://niko.computer/things/omuo-speck), or [download it](https://github.com/xcproj/omuo-speck/releases/latest/download/omuo-speck.zip).

## What's in it

- 2348 characters: Latin with accents, Vietnamese, Cyrillic, Greek, Hebrew, Arabic, Persian, Urdu, Georgian, Armenian, Japanese kana, Canadian syllabics, and plenty of signs, currencies and arrows.
- 726 syllabics, for Inuktitut, Cree, Ojibwe, Naskapi, Dene, Carrier, Blackfoot and Natsilingmiutut, and extra Latin letters for Salish and Dene languages, Hausa, Fula, Ewe, Akan and Khoisan languages.
- 130 pictures and symbols with names, including the keys on Mac, Windows and Linux keyboards. Type a name between two colons, like `:heart:` or `:coffee:`.
- Seven weights: Thin, Light, Regular, Medium, Bold, Black and Extra Black, each with an italic.
- The italics lean, and a, e, f and k (and г, д, и, п and т) change shape. Pictures, arrows and music stay upright.
- An adjustable version with four sliders: weight from 100 to 1000 (`wght`), roundness from 0 to 100 (`ROND`), which turns the dots into squares, slant from 0 to -20 (`slnt`), and spacing from -100 to 200 (`SPAC`), which is the gap between letters: none, one dot at 0, and three dots at 200. Square dots lean with the letter, so their edges line up.

## Every language

There are two downloads. [omuo-speck.zip](https://github.com/xcproj/omuo-speck/releases/latest/download/omuo-speck.zip) is everything above. [omuo-speck-world.zip](https://github.com/xcproj/omuo-speck/releases/latest/download/omuo-speck-world.zip) is that and 54,000 more characters: Chinese, Japanese, Korean, Hindi, Bengali, Tamil, Thai, Amharic, Cherokee, Osage and most other writing in use today. Both have the same name, so install one or the other.

The extra ones come from [GNU Unifont](https://unifoundry.com/unifont), set in dots half the size, because they need more of them. Some aren't joined the way a reader would expect:

- In Hindi the common joined letters work. In other languages of South and Southeast Asia, letters that should stack or merge stand side by side with a mark between them.
- Mongolian, Syriac, N'Ko and Adlam letters don't connect.
- They're upright or leaning, in every weight, but there's no adjustable version.

## Styles

| Code | What it does |
| --- | --- |
| `ss01` | Hyperlegible |
| `ss02` | Square corners |
| `ss03` | Schoolbook |
| `ss04` | Italic letters, without the lean |
| `cv01` | Single-storey a (a) |
| `cv02` | Two-storey g (g) |
| `cv03` | Slashed zero (0) |
| `cv04` | Dotted zero (0) |
| `cv05` | Straight y (y) |
| `cv06` | Plain l and I (l I) |
| `cv07` | Serifed l and i (l i ı) |
| `cv08` | Plain 1 (1) |
| `cv09` | Open figures (4 6 9) |
| `cv10` | Crossed seven (7) |
| `cv11` | Flat-topped 3 (3) |
| `cv12` | J with a bar (J) |
| `cv13` | Footed d, q and u (d q u) |
| `cv14` | Pointed Л and Д (Л Д л д) |
| `cv15` | High B, P and R (B P R Я) |
| `cv16` | High S (S) |
| `cv17` | High E, F and H (E F H) |
| `cv18` | High K, X and Y (K X Y) |
| `cv19` | High G (G) |
| `cv20` | High M and N (M N) |
| `cv21` | Low W (W) |
| `cv22` | Plain J (J) |
| `cv23` | Spurred stems (b d p q r) |
| `cv24` | Wide h, n and u (h n u) |
| `cv25` | Wide j (j) |
| `cv26` | Flat w (w) |
| `cv27` | Footed 1 and 2 (1 2) |
| `cv28` | Kinked 4, 6, 7 and 9 (4 6 7 9) |
| `ss05` | Crafted: a slashed zero and everything from `cv15` to `cv28` |
| `ss20` | Music: a to g and A to G become notes on a staff |

On a website:

```css
@font-face { font-family: "omuo speck"; src: url("omuo-speck-Regular.woff2") format("woff2"); font-weight: 400; }
@font-face { font-family: "omuo speck"; src: url("omuo-speck-Bold.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "omuo speck"; src: url("omuo-speck-Italic.woff2") format("woff2"); font-weight: 400; font-style: italic; }

p { font-family: "omuo speck"; font-weight: 700; font-feature-settings: "ss01"; }
```

In other apps, look for ligatures (for the pictures) and stylistic sets. Not every app has them.

## Files

- `fonts/` has the seven weights and their italics to install on your computer.
- `web/` has the same ones for websites.
- `adjustable/` has the one with the sliders. iPhones draw it at its thinnest whatever you ask for, and Macs may too, so use the ready-made ones if it has to look right everywhere.
- `specimen.html` shows everything. Open it in a browser.
- `glyphs.txt` is every drawing. A `#` is a dot.
- `syllabics.py` has the drawings for Canadian syllabics. Each shape is drawn once and turned to make the rest.
- `arabic.py` has the Arabic letters, each with the shapes it takes at the start, middle and end of a word.
- `make.py` turns the drawings into the font.
- `world.py` makes the ones with every language, with the drawings in `unifont.hex.gz`, and `pack.py` zips it all up.

## Add your own

Draw it in `glyphs.txt`, then:

```
pip install fonttools brotli
python make.py
python world.py
python pack.py
```

Lines have to stay one dot thick, or it won't build. A dot standing on its own can be two by two.

## Licence

The [SIL Open Font License 1.1](OFL.txt). Use it for anything, including things you sell. Change it and share it, but keep the same licence, and don't sell the font by itself. The characters from GNU Unifont are under it too.
