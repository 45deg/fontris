from random import Random

from tests.shaping import FontCase, fixtures, shape


class GameplayTests(FontCase):
    def test_boundaries(self):
        for seed in [0, 0xCAFE, 0xFFFF]:
            for cmd in [
                "",
                "a",
                "d",
                "w",
                "q",
                "s",
                ".",
                "x",
                "xx",
                "xxxxxx",
                "aawxddx",
                "x" * 32,
                "a" * 15 + "q",
                "d" * 15 + "w",
                "s" * 22,
                "wwww",
                "qw",
                "ad" * 41 + "x",
            ]:
                with self.subTest(seed=seed, cmd=cmd):
                    self.compare(seed, cmd, seed == 0)

    def test_completed_row(self):
        self.assertEqual(self.compare(0xCAFE, "aaxaaaqxdddqxddddxaaaqxxdddwxaaw")[1], 1)

    def test_game_over_is_stable(self):
        self.assertTrue(self.compare(0, "x" * 32)[2])
        self.assertEqual(shape(0, "x" * 32)[2], shape(0, "x" * 32 + "adwx")[2])

    def test_random_inputs(self):
        rng = Random(15)
        for _ in range(100):
            self.compare(rng.randrange(65536), "".join(rng.choices("adwqs.xxx", k=32)))

    def test_simultaneous_clears(self):
        replay = (fixtures / "long-replay.txt").read_text().strip()
        for turn, before, cleared in [
            (40, 0, 1),
            (184, 15, 2),
            (142, 10, 3),
            (110, 4, 4),
        ]:
            with self.subTest(turn=turn, cleared=cleared):
                self.assertEqual(replay[turn - 1], "x")
                self.assertEqual(
                    self.compare(0xCAFE, replay[: turn - 1])[1:], (before, False)
                )
                self.assertEqual(
                    self.compare(0xCAFE, replay[:turn])[1:], (before + cleared, False)
                )
