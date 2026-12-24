"""Enumerate every legal horizontal placement and its row masks."""

from random import Random

shapes = ["1111", "11/11", "011/110", "110/011", "100/111", "001/111", "111/010"]


def rotations(pattern):
    a = pattern.split("/")
    for _ in range(4):
        yield [int(row, 2) for row in a], len(a[0])
        a = ["".join(row) for row in zip(*a[::-1], strict=True)]


states = {}
for k, pattern in enumerate(shapes):
    for r, (rows, w) in enumerate(rotations(pattern)):
        for x in range(11 - w):
            states[k, r, x] = tuple(n << (10 - w - x) for n in rows)


def spawn(k):
    return k, 0, (10 - len(shapes[k].split("/")[0])) // 2


def move(p, c):
    k, r, x = p
    return (k, (r + (c == "w") - (c == "q")) % 4, x + (c == "d") - (c == "a"))


def bag(n, count):
    rng = Random(n)
    return [k for _ in range(count) for k in rng.sample(range(7), 7)]
