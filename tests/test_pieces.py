import unittest

from fontris.pieces import bag, move, spawn, states
from tests.reference import initial, rotate
from tests.reference import spawn as expected_spawn


class PiecesTests(unittest.TestCase):
    def test_every_piece_in_each_bag(self):
        for seed in [0, 0xCAFE, 0xFFFF]:
            stream = iter(bag(seed, 264))
            for _ in range(264):
                self.assertEqual(sorted(next(stream) for _ in range(7)), list(range(7)))

    def test_all_placements_and_moves(self):
        expected = {}
        for kind in range(7):
            cells = initial(kind)
            self.assertEqual(spawn(kind), (kind, 0, expected_spawn(kind)[1]))
            for angle in range(4):
                for x in range(10 - max(i for i, j in cells)):
                    state = kind, angle, x
                    expected[state] = tuple(
                        sum(512 >> (i + x) for i, j in cells if j == row)
                        for row in range(1 + max(j for i, j in cells))
                    )
                    for key, turn, dx in [
                        ("a", 0, -1),
                        ("d", 0, 1),
                        ("w", 1, 0),
                        ("q", -1, 0),
                    ]:
                        self.assertEqual(
                            move(state, key), (kind, (angle + turn) % 4, x + dx)
                        )
                cells = rotate(cells, True)
        self.assertEqual(states, expected)
