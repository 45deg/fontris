"""Draw the tile, board, counters and next-piece previews."""

from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from .pieces import shapes

CELL_SIZE = 48
TILE_SIZE = 16


def rect(pen, x, y, w, h):
    pen.moveTo((x, y))
    pen.lineTo((x, y + h))
    pen.lineTo((x + w, y + h))
    pen.lineTo((x + w, y))
    pen.closePath()


def draw_font(names, cmap, rows, scores):
    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(names)
    font.setupCharacterMap(cmap)
    rows, scores = set(rows), set(scores)
    glyphs = {}
    metrics = {}
    pixels = Path(__file__).with_name("block.raw").read_bytes()
    if len(pixels) != TILE_SIZE**2:
        raise ValueError(
            f"block.raw must contain {TILE_SIZE**2} bytes, got {len(pixels)}"
        )
    for g in names:
        pen = TTGlyphPen(glyphs)

        if g == "tile":
            for i, value in enumerate(pixels):
                x, y = i % TILE_SIZE, TILE_SIZE - 1 - i // TILE_SIZE
                if value < 100 or (value < 200 and (x + y) % 2 == 0):
                    rect(pen, x * 3, y * 3, 3, 3)
        elif g in rows:
            for x in range(10):
                if int(g[1:]) & (512 >> x):
                    pen.addComponent("tile", (1, 0, 0, 1, 20 + x * CELL_SIZE, 0))
        elif g in scores:
            rect(pen, 12, -8, 496, 4)
            rect(pen, 12, 964, 496, 4)
            for x in [12, 504]:
                rect(pen, x, -4, 4, 968)
            for y in range(1, 20):
                rect(pen, 16, y * CELL_SIZE, 3, 2)
            digits = [
                0x7B6F,
                0x2492,
                0x73E7,
                0x73CF,
                0x5BC9,
                0x79CF,
                0x79EF,
                0x7249,
                0x7BEF,
                0x7BCF,
            ]
            for column, digit in enumerate(g[1:].zfill(3)):
                for bit in range(15):
                    if digits[int(digit)] & (1 << bit):
                        rect(
                            pen,
                            532 + 40 * column + 10 * (2 - bit % 3),
                            bit // 3 * 10,
                            10,
                            10,
                        )
        elif g.startswith("V"):
            for y, line in enumerate(shapes[int(g[1:])].split("/")):
                for x, b in enumerate(line):
                    if b == "1":
                        pen.addComponent(
                            "tile", (0.5, 0, 0, 0.5, 548 + x * 24, 912 - y * 24)
                        )
        elif g == "end":
            for i in range(9):
                for j in {i, 8 - i}:
                    rect(pen, 548 + i * 10, 440 + j * 10, 9, 9)
        glyphs[g] = pen.glyph()
        glyphs[g].recalcBounds(glyphs)
        metrics[g] = (660 if g == "floor" else 0, getattr(glyphs[g], "xMin", 0))
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=1000, descent=-30)
    font.setupNameTable(
        {
            "familyName": "Fontris",
            "styleName": "Regular",
            "psName": "Fontris-Regular",
            "fullName": "Fontris Regular",
        }
    )
    font.setupOS2(
        sTypoAscender=1000, sTypoDescender=-30, usWinAscent=1000, usWinDescent=30
    )
    font.setupPost()
    return font
