from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

from tests.shaping import FontCase, engine, fixtures, fresh_font, shape


class ReplayTests(FontCase):
    def test_replay(self):
        replay = (fixtures / "replay.txt").read_text().strip()
        self.assertEqual(len(replay), 352)
        for size in (33, 128, 256, 351, 352):
            result = self.compare(0xCAFE, replay[:size])
        self.assertEqual(result[1:], (34, False))
        self.compare(0xCAFE, replay[:-1] + "x")

    def test_long_game(self):
        self.compare(0, "ad" * 5000, True)
        replay = (fixtures / "long-replay.txt").read_text().strip()
        for size, lines in [
            (353, 34),
            (512, 49),
            (1000, 97),
            (3000, 288),
            (10000, 953),
        ]:
            with self.subTest(size=size):
                self.assertEqual(
                    self.compare(0xCAFE, replay[:size])[1:], (lines, False)
                )
        if engine == "ot":
            self.assertEqual(self.compare(0xCAFE, replay)[1:], (1045, False))
            self.compare(0xCAFE, replay + "x")

    def test_counter_saturates(self):
        # Change only the empty board's initial count so both shapers can
        # exercise the actual increment lookup with a short input.
        replay = (fixtures / "long-replay.txt").read_text().strip()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "near-limit.ttf"
            with TTFont(fresh_font()) as font:
                starts = []
                for lookup in font["GSUB"].table.LookupList.Lookup:
                    for table in lookup.SubTable:
                        sub = getattr(table, "ExtSubTable", table)
                        mapping = getattr(sub, "mapping", {})
                        if "boardStart" in mapping:
                            starts.append(mapping["boardStart"])
                self.assertEqual(len(starts), 1)
                self.assertEqual(starts[0][0], "M0")
                starts[0][0] = "M998"
                font.save(path)
            for turn, expected in [(39, 998), (40, 999), (110, 999)]:
                with self.subTest(turn=turn):
                    names = shape("CAFE", replay[:turn], font=path)[2]
                    self.assertEqual(
                        [g for g in names if g.startswith("N")], [f"N{expected}"]
                    )
