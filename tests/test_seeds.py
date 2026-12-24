from itertools import islice

from tests.reference import pieces
from tests.shaping import FontCase, shape


class SeedsTests(FontCase):
    def test_alphanumeric_seeds(self):
        for token in ["Z9GX", "PLAY", "G000", "00G0", "ZZZZ", "ZKR1", "CAFE", "W0RD"]:
            with self.subTest(token=token):
                for moves in ["", "aax", "aaaxdddx" * 5]:
                    names = shape(token, moves)[2]
                    self.assertEqual(names, shape(token.lower(), moves)[2])
                    self.assertEqual(sum(g.startswith("R") for g in names), 20)
                    self.assertFalse(any(g.startswith("u") for g in names))
                    self.assertIn("Y19", names)
        self.assertNotEqual(shape("Z9GX", "")[2], shape("0000", "")[2])
        self.assertNotEqual(shape("AAXD", "")[2], shape(0, "aaxd", True)[2])

    def test_extended_seed_bag_transition(self):
        self.assertIn("high16233", shape("ZZZZ", "")[2])
        self.assertIn(
            "V" + str(list(islice(pieces("ZZZZ"), 9))[-1]), shape("ZZZZ", "x" * 7)[2]
        )
        self.compare("ZZZZ", "x" * 7)

    def test_pair_boundaries_and_handoff(self):
        for seed in ("FF0G", "0GFF", "0G0G", "ZZZZ", "G000", "00G0", "PLAY"):
            for count in (0, 6, 7, 13, 14, 15):
                with self.subTest(seed=seed, count=count):
                    moves = ("aaaxdddx" * 8)[: 4 * count]
                    self.assertFalse(self.compare(seed, moves)[2])

    def test_default_seed(self):
        for cmd in ["", "aax", "wwdx", "x" * 16]:
            self.assertEqual(shape(0, cmd, True)[2], shape(0, cmd)[2])
