#!/usr/bin/env python3
"""Makes the font files the site serves from a Geist release, and the small copies every page carries inside itself.

A page shows its first screen with only a part of each font, so that part rides in the page as data
(_plugins/inline_fonts.rb puts it there) and the first paint already has it: no wait for a font file, and
no flash of a system font. The whole fonts stay in assets/fonts/ for whatever the copies leave out.

- Geist Serif has one cut, Regular: no italic and no bold. The site serves a "latin" file of it and every page
  carries a "basic" copy: the letters, digits and punctuation of English prose with their kerning, three
  quarters the size.
- Geist Mono is served as a "latin" file that holds every weight from 400 to 700, and a regular italic for the
  comments in code. Every page carries a "labels" copy for tags, links and other labels: plain ASCII, a little
  over half the size. Code uses the latin file.

Needs fonttools and brotli. From the repository root:

  python3 _tools/fonts.py                       remakes the small copies from the latin files
  python3 _tools/fonts.py path/to/geist-font    remakes the latin files first, from an unzipped release
                                                (https://github.com/vercel/geist-font/releases)

If you change BASIC, change the matching unicode-range in _includes/style.css too.
"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
ASCII = list(range(0x20, 0x7F))
# ASCII; the no-break space, (c), (R), degree, middle dot and multiplication signs; accented small letters;
# en and em dashes, curly quotes, the ellipsis, and the right arrow of the hint under a wide table.
BASIC = ASCII + [0xA0, 0xA9, 0xAE, 0xB0, 0xB7, 0xD7, *range(0xE0, 0x100), 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2026, 0x2192]
# Western European letters, general punctuation, and the arrows, currency and comparison signs prose and code reach for.
LATIN = [*range(0x20, 0x7F), *range(0xA0, 0x100), 0x131, 0x152, 0x153, 0x2BB, 0x2BC, 0x2C6, 0x2DA, 0x2DC, *range(0x2000, 0x2070),
         0x20AC, 0x2122, 0x2190, 0x2191, 0x2192, 0x2193, 0x2212, 0x2215, 0x2248, 0x2260, 0x2264, 0x2265, 0xFEFF, 0xFFFD]


def copy(source, target, characters, features=("*",), weights=None):
    """Writes a WOFF2 copy of a font with just these characters. weights narrows or pins a variable font's weight."""
    options = subset.Options()
    options.layout_features = list(features)
    options.layout_closure = bool(features)
    # A copy keeps the whole font's glyph names and bounding box. Without either, macOS smooths its small text
    # a little differently; with both, it draws each letter on exactly the pixels the whole font does.
    options.glyph_names = True
    font = TTFont(source, recalcBBoxes=False, recalcTimestamp=False)  # Its own date too, so a rerun writes the same bytes.
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=characters)
    subsetter.subset(font)
    if weights is not None:
        font = instancer.instantiateVariableFont(font, {"wght": weights})
    target.parent.mkdir(parents=True, exist_ok=True)
    font.flavor = "woff2"
    font.save(target)
    print(f"wrote {target.relative_to(ROOT)}: {target.stat().st_size} bytes, was {source.stat().st_size}")


if __name__ == "__main__":
    serif, mono = FONTS / "geist-serif", FONTS / "geist-mono"
    if len(sys.argv) > 1:
        release = Path(sys.argv[1])
        # Kerning, marks and the letter forms each language needs; not the alternate shapes the site never asks for.
        plain = ("kern", "mark", "mkmk", "ccmp", "locl")
        copy(release / "GeistSerif" / "ttf" / "GeistSerif-Regular.ttf", serif / "normal-latin.woff2", LATIN, plain)
        copy(release / "GeistMono" / "variable" / "GeistMono[wght].ttf", mono / "normal-latin.woff2", LATIN, plain, (400, 700))
        copy(release / "GeistMono" / "variable" / "GeistMono-Italic[wght].ttf", mono / "italic-latin.woff2", LATIN, plain, 400)
        for folder in (serif, mono):
            (folder / "OFL.txt").write_bytes((release / "OFL.txt").read_bytes())
    copy(serif / "normal-latin.woff2", serif / "normal-basic.woff2", BASIC)
    copy(mono / "normal-latin.woff2", mono / "labels.woff2", ASCII, ())
