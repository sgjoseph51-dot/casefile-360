"""
Rebuild the CASEFILE logo files.

The wordmark is stored as path geometry rather than SVG <text>, so the logo
renders identically everywhere with no font to install. The cost is that you
cannot retype the wordmark by editing the SVG: change WORDMARK or DESCRIPTOR
below and run this script instead.

    pip install fonttools
    python tools/build_logo.py

Needs the Inter typeface installed (SIL Open Font License, free to use).
Adjust BLACK and SEMI below if your paths differ.
"""

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# --------------------------------------------------------------- settings
WORDMARK = "CASEFILE"
DESCRIPTOR = "INCIDENT INVESTIGATION & RESPONSE"

BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

NAVY, WHITE, ORANGE, MUTED, SLATE = "#0B1220", "#FFFFFF", "#F97316", "#93A1B8", "#5D6B84"

OUT = Path(__file__).resolve().parent.parent

# The mark: a case folder holding one anomaly spike on an otherwise flat line.
# The folder says "casefile"; the spike says the file is an investigation,
# not storage. Drawn solid so it survives being 16 pixels wide.
FOLDER = (
    "M 16 76 L 16 24 Q 16 20 20 20 L 40 20 L 47 28 L 80 28 "
    "Q 84 28 84 32 L 84 76 Q 84 80 80 80 L 20 80 Q 16 80 16 76 Z"
)
SPIKE = "M 26 60 L 42 60 L 50 42 L 58 60 L 74 60"

MARK = (
    f'<path d="{FOLDER}" fill="{{ink}}"/>\n    '
    f'<path d="{SPIKE}" fill="none" stroke="{{accent}}" stroke-width="7" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
)

MARK_DESC = "A case folder holding a single anomaly spike"

_cache = {}


def _font(path):
    if path not in _cache:
        font = TTFont(path)
        _cache[path] = (font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm)
    return _cache[path]


def outline(text, font_path, size, letter_spacing, x=0, y=0, fill="#000"):
    """Turn text into SVG path geometry, and report how wide it came out.

    Glyph outlines are stored in font units with y pointing up, so each glyph
    is scaled by size/unitsPerEm and flipped vertically for SVG.
    """
    glyphs, cmap, upem = _font(font_path)
    scale = size / upem
    parts, cursor = [], 0.0
    for character in text:
        name = cmap.get(ord(character))
        if name is None:
            cursor += size * 0.4 + letter_spacing
            continue
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        commands = pen.getCommands()
        if commands:  # a space has no outline
            parts.append(
                f'<path transform="translate({x + cursor:.2f} {y}) '
                f'scale({scale:.5f} {-scale:.5f})" d="{commands}"/>'
            )
        cursor += glyphs[name].width * scale + letter_spacing
    body = "\n    ".join(parts)
    return f'  <g fill="{fill}">\n    {body}\n  </g>\n', cursor - letter_spacing


def spacing_to_fit(text, font_path, size, target_width):
    """The letter spacing that makes `text` come out exactly `target_width` wide.

    Width grows linearly with spacing: w(s) = w(0) + s * (gaps). Measuring at
    zero and solving keeps the descriptor flush with the wordmark above it,
    whatever either of them says.
    """
    _, zero_width = outline(text, font_path, size, 0)
    gaps = max(len(text) - 1, 1)
    return (target_width - zero_width) / gaps


def diamond(cx, cy, r, fill):
    return (f'  <path d="M {cx:.1f} {cy - r} L {cx + r:.1f} {cy} '
            f'L {cx:.1f} {cy + r} L {cx - r:.1f} {cy} Z" fill="{fill}"/>\n')


def head(width, height, title, description):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
        f'width="{width:.0f}" height="{height:.0f}" role="img" aria-labelledby="title desc">\n'
        f'  <title id="title">{title}</title>\n  <desc id="desc">{description}</desc>\n'
    )


def build_mark(name, background, ink):
    rect = f'  <rect width="100" height="100" fill="{background}"/>\n' if background else ""
    (OUT / f"{name}.svg").write_text(
        head(100, 100, "CASEFILE mark", MARK_DESC) + rect
        + "  " + MARK.format(ink=ink, accent=ORANGE) + "\n</svg>\n",
        encoding="utf-8",
    )


def build_horizontal(name, ink, subtle, background=None):
    """Mark on the left, wordmark and descriptor stacked to its right."""
    text_x = 128
    word, word_width = outline(WORDMARK, BLACK, 40, 7, text_x, 61, ink)
    # Space the descriptor to end exactly where the wordmark does.
    desc_spacing = spacing_to_fit(DESCRIPTOR, SEMI, 8.6, word_width)
    descriptor, _ = outline(DESCRIPTOR, SEMI, 8.6, desc_spacing, text_x, 86, subtle)
    width = text_x + word_width + 42
    rect = f'  <rect width="{width:.0f}" height="112" fill="{background}"/>\n' if background else ""
    (OUT / f"{name}.svg").write_text(
        head(width, 112, "CASEFILE", "CASEFILE logo: the case-folder mark, wordmark and descriptor")
        + rect
        + '  <g transform="translate(10 12) scale(0.88)">\n    '
        + MARK.format(ink=ink, accent=ORANGE) + "\n  </g>\n"
        + diamond(112, 50, 5, ORANGE) + word
        + diamond(text_x + word_width + 13, 50, 5, ORANGE) + descriptor
        + "</svg>\n",
        encoding="utf-8",
    )


def build_stacked(name, ink, subtle, background=None):
    """Mark above, wordmark and descriptor centred beneath it."""
    _, word_width = outline(WORDMARK, BLACK, 34, 6)
    desc_spacing = spacing_to_fit(DESCRIPTOR, SEMI, 7.4, word_width)
    width = word_width + 92
    word_x = (width - word_width) / 2
    word, _ = outline(WORDMARK, BLACK, 34, 6, word_x, 170, ink)
    descriptor, _ = outline(DESCRIPTOR, SEMI, 7.4, desc_spacing, word_x, 194, subtle)
    rect = f'  <rect width="{width:.0f}" height="222" fill="{background}"/>\n' if background else ""
    (OUT / f"{name}.svg").write_text(
        head(width, 222, "CASEFILE", "CASEFILE stacked logo: mark above the wordmark")
        + rect
        + f'  <g transform="translate({width / 2 - 55:.1f} 22) scale(1.05)">\n    '
        + MARK.format(ink=ink, accent=ORANGE) + "\n  </g>\n"
        + diamond(word_x - 16, 160, 4.5, ORANGE) + word
        + diamond(word_x + word_width + 16, 160, 4.5, ORANGE) + descriptor
        + "</svg>\n",
        encoding="utf-8",
    )


def build_favicon():
    """The mark alone, scaled up inside a rounded tile, for 16px and avatars."""
    (OUT / "favicon.svg").write_text(
        head(100, 100, "CASEFILE", "Case-folder mark sized for favicons and avatars")
        + f'  <rect width="100" height="100" rx="18" fill="{NAVY}"/>\n'
        + '  <g transform="translate(50 50) scale(1.12) translate(-50 -50)">\n    '
        + MARK.format(ink=WHITE, accent=ORANGE) + "\n  </g>\n"
        + "</svg>\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    # Both marks are transparent: a logo should not carry its own background.
    # "dark" and "light" name the background it is meant to sit on.
    build_mark("mark-dark", None, WHITE)
    build_mark("mark-light", None, NAVY)
    build_horizontal("logo-horizontal-dark", WHITE, MUTED, NAVY)
    build_horizontal("logo-horizontal-light", NAVY, SLATE)
    build_stacked("logo-stacked-dark", WHITE, MUTED, NAVY)
    build_stacked("logo-stacked-light", NAVY, SLATE)
    build_favicon()
    print(f"Logo files written to {OUT}")
