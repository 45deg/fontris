"""Cell-based oracle. Keep independent of the font compiler and its row masks."""

from itertools import product
from random import Random

# Occupied cells numbered left to right on a four-column grid.
CELLS = (
    (0, 1, 2, 3),
    (0, 1, 4, 5),
    (1, 2, 4, 5),
    (0, 1, 5, 6),
    (0, 4, 5, 6),
    (2, 4, 5, 6),
    (0, 1, 2, 5),
)
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
EXTRA = [a + b for a, b in product(DIGITS, repeat=2) if max(a, b) > "F"]


def pair(value):
    if value in EXTRA:
        return 256 + EXTRA.index(value)
    return int(value, 16)


def pieces(seed):
    token = seed.upper() if isinstance(seed, str) else f"{seed:04X}"
    high, low = pair(token[:2]), pair(token[2:])
    yield from Random(low).sample(range(7), 7)
    if high >= 256:
        yield from Random(512 + high).sample(range(7), 7)
        high = (high - 256) % 256
    rng = Random(high)
    for _ in range(4):
        yield from rng.sample(range(7), 7)
    while True:
        yield from Random(256 + high).sample(range(7), 7)
        high = (high + 1) % 256


def initial(kind):
    return {(n % 4, n // 4) for n in CELLS[kind]}


def rotate(cells, clockwise):
    turned = {(-y, x) if clockwise else (y, -x) for x, y in cells}
    left = min(x for x, y in turned)
    top = min(y for x, y in turned)
    return {(x - left, y - top) for x, y in turned}


def spawn(kind):
    cells = initial(kind)
    return cells, (9 - max(x for x, y in cells)) // 2, 0


def reference(seed, commands):
    stream = pieces(seed)
    board = set()
    cells, x, y = spawn(next(stream))
    lines = 0

    def fits(shape, left, top):
        return all(
            0 <= left + i < 10 and top + j < 20 and (left + i, top + j) not in board
            for i, j in shape
        )

    def result(over):
        rows = [0] * 20
        for i, j in board:
            rows[j] |= 512 >> i
        return rows, lines, over, next(stream)

    for c in commands:
        if c in "adqw":
            candidate = rotate(cells, c == "w") if c in "qw" else cells
            left = x + {"a": -1, "d": 1}.get(c, 0)
            if fits(candidate, left, y):
                cells, x = candidate, left
            continue
        if c not in "s.x":
            raise ValueError(c)
        if c == "x":
            while fits(cells, x, y + 1):
                y += 1
        if fits(cells, x, y + 1):
            y += 1
            continue
        board.update((x + i, y + j) for i, j in cells)
        full = {j for j in range(20) if all((i, j) in board for i in range(10))}
        lines += len(full)
        board = {(i, j + sum(k > j for k in full)) for i, j in board if j not in full}
        cells, x, y = spawn(next(stream))
        if not fits(cells, x, y):
            return result(True)
    board.update((x + i, y + j) for i, j in cells)
    return result(False)
