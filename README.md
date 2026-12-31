<img src="images/icon.webp" width="96" alt="">

# omuo speck

**A font made of dots.** Free, for anything.

### [Download it](https://github.com/xcproj/omuo-speck/releases/latest/download/omuo-speck.zip)

![The word speck in white dots. The dots grow, turn square, lean over and shrink back again](images/slide.webp)

## One dot thick

I wanted a dotted font for my website, so I made one.

Every letter sits on the same grid, and every line is one dot thick. That's the whole rule.

[See it in action](https://niko.computer/things/omuo-speck), or [draw your own letters](https://niko.computer/type) in Letterpad.

## Good morning

It speaks a lot of languages. There are more than 3,000 characters, in Latin, Cyrillic, Greek, Arabic, Hebrew, Georgian, Armenian, Amharic, Thai, Lao, Japanese kana, Cherokee, Osage, Tifinagh and Canadian syllabics.

![Greetings in fifteen languages on coloured stripes](images/languages.webp)

## Little pictures

There are 130 pictures and symbols, and they're letters too, so they go anywhere text goes. Type a name between two colons and it turns into the picture.

![Someone types :cat: and it turns into a cat, then a heart, a cup of coffee and a robot](images/names.webp)

![Rows of little pictures, from a sun and a cloud to a ghost, a robot and a globe](images/pictures.webp)

The keys on Mac, Windows and Linux keyboards are in there as well.

## Round, square, fat, thin

It comes in seven weights, from Thin to Extra Black, and each one has an italic. In the italics some letters change shape, not just lean.

![Square letters that say Lean in, then Quick, fix a lynx in italics](images/italics.webp)

There's also an adjustable one with four sliders:

| Slider | Code | What it does |
| --- | --- | --- |
| Weight | `wght` | 100 to 1000, from tiny dots to fat ones |
| Roundness | `ROND` | 100 is a circle, 0 is a square |
| Lean | `slnt` | 0 to -20 |
| Spacing | `SPAC` | -100 to 200, the gap between letters |

## Change the letters

Don't like the a? There's another one. There are 28 swaps for single letters, and a few sets that change lots at once, like Hyperlegible, Schoolbook and Crafted.

![The same letters twice, plain on the left and in the Crafted set on the right](images/crafted.webp)

<details>
<summary>Every swap and its code</summary>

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

</details>

## It sings

One switch, `ss20`, turns the letters a to g into notes.

![A tune written on a staff, all in dots](images/music.webp)

## Yours too

1. [Download the zip](https://github.com/xcproj/omuo-speck/releases/latest/download/omuo-speck.zip) and unpack it.
2. Open the `fonts` folder and install the ones you like.

On a website, use the ones in `web`:

```css
@font-face { font-family: "omuo speck"; src: url("omuo-speck-Regular.woff2") format("woff2"); font-weight: 400; }
@font-face { font-family: "omuo speck"; src: url("omuo-speck-Bold.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "omuo speck"; src: url("omuo-speck-Italic.woff2") format("woff2"); font-weight: 400; font-style: italic; }

p { font-family: "omuo speck"; font-weight: 700; font-feature-settings: "ss01"; }
```

In other apps, look for ligatures (for the pictures) and stylistic sets (for the letters). Not every app has them.

If you use the adjustable one, iPhones draw it at its thinnest whatever you ask for, and Macs might too. The ready-made ones look right everywhere.

---

## Draw your own

Every letter is a drawing in [glyphs.txt](glyphs.txt), where a `#` is a dot. Add yours, then build it with [Python](https://www.python.org):

```
pip install fonttools brotli
python make.py
```

Lines have to stay one dot thick, or it won't build. A dot standing on its own can be two by two.

Arabic, Amharic and the syllabics have files of their own: `arabic.py`, `ethiopic.py` and `syllabics.py`. To see everything at once, open `specimen.html` in a browser.

## Licence

omuo speck is under the [SIL Open Font License](OFL.txt). Use it for anything, even things you sell. You can change it and share it too, as long as it keeps the same licence. The only thing you can't do is sell the font by itself.
