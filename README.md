# Fontris

Fontris is a turn-based falling-block puzzle that runs inside an OpenType font. The entire game is a single line of text.

[Play online](https://45deg.github.io/fontris/) · [No JavaScript](https://45deg.github.io/fontris/plain.html) · [Download font](https://45deg.github.io/fontris/Fontris.ttf)

![Fontris renders the text shown below the board. The highlighted character is the latest move.](docs/gameplay.gif)

## Build

Requires Python 3.11+ and uv. Run from the repository root to generate `Fontris.ttf`:

```sh
uv run build.py
```

## Play

Install `Fontris.ttf` and select Fontris in an editor with contextual alternates (`calt`) and kerning (`kern`) enabled. Type `>CAFE`, then add lowercase commands on the same line—for example, `>CAFEaax` moves the first piece left twice and drops it. Delete the last character to undo a move.

| Key | Action |
| --- | --- |
| `a` / `d` | Move left / right |
| `q` / `w` | Rotate counterclockwise / clockwise |
| `s` / `.` | Move down one row (locks if blocked) |
| `x` | Drop and lock immediately |

The four characters after `>` set an optional seed (`0`–`9` and `A`–`Z`, defaulting to `0000`). Case does not matter unless all four characters are lowercase command keys: `>aaxd` plays four moves with the default seed, whereas `>AAXD` uses `AAXD` as the seed. Using uppercase for seeds avoids any ambiguity.

Beside the board, a preview shows the next piece and a counter tracks cleared lines (capped at 999, though play continues). An × marks game over.

## How it works

OpenType [glyph substitution (GSUB)](https://learn.microsoft.com/en-us/typography/opentype/spec/gsub) expands the seed into a 47-glyph game state. Each of the 20 board rows is stored as one glyph representing a 10-bit mask, and the seed drives a stream of shuffled seven-piece bags.

On each command, contextual lookups check collisions, move or lock the active piece, and clear full rows. The state shifts forward by one glyph per turn so the shaper can keep reading commands. Once all commands are processed, [glyph positioning (GPOS)](https://learn.microsoft.com/en-us/typography/opentype/spec/gpos) stacks the row glyphs vertically to draw the board.

There is no fixed move limit, though longer games take more time to shape, and some editors split long lines into separate shaping runs.

## Source files

- `build.py` builds `Fontris.ttf` in the repository root.
- `fontris/pieces.py` defines shapes, rotations, and seeded bags.
- `fontris/glyphs.py` draws the board and preview using a 16×16 grayscale tile in `fontris/block.raw`.
- `fontris/compiler.py` generates the OpenType lookups and schedules each turn.

## Tests

Requires HarfBuzz's `hb-shape` on your PATH:

```sh
uv run python -m unittest discover -s tests
# macOS with a Core Text-enabled hb-shape
SHAPER=coretext uv run python -m unittest discover -s tests
```

Each test run builds a fresh font in a temporary directory. `tests/shaping.py` compares the shaped board, preview, line count, and game-over state against an independent cell-based simulator in `tests/reference.py`.

The saved replays in `tests/fixtures/` use seed `CAFE`: the short replay clears 34 lines in 352 moves, and the long replay covers 10,000 moves on Core Text and 11,000 on HarfBuzz's OpenType shaper.

## Related projects

- [Shellvetica](https://eieio.games/shellvetica/) is a Unix-like shell implemented in a font. It inspired Fontris.
- [Fontemon](https://www.coderelay.io/fontemon.html) is a role-playing game that runs inside a font.
- [font-game-engine](https://github.com/mmulet/font-game-engine) is an open-source engine for building games that run in fonts.
