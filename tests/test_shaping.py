from fontTools.ttLib import TTFont

from tests.shaping import FontCase, fresh_font, shape


class ShapingTests(FontCase):
    def test_initial_board_and_preview(self):
        _, _, names = shape(0xCAFE, "")
        self.assertEqual(
            [n for n in names if n.startswith("R")], ["R48", "R96"] + ["R0"] * 18
        )
        self.assertIn("V4", names)
        self.assertIn("N0", names)

    def test_known_landing(self):
        _, _, names = shape(0xCAFE, "aax")
        self.assertEqual([n for n in names if n.startswith("R")][-2:], ["R192", "R384"])
        self.assertIn("V6", names)

    def test_row_outlines(self):
        with TTFont(fresh_font()) as font:
            glyphs = font["glyf"]
            self.assertGreater(glyphs["tile"].numberOfContours, 0)
            self.assertEqual(glyphs["R0"].numberOfContours, 0)
            for mask in range(1, 1024):
                components = glyphs[f"R{mask}"].components
                self.assertEqual(
                    [c.getComponentInfo() for c in components],
                    [
                        ("tile", (1, 0, 0, 1, 20 + 48 * x, 0))
                        for x, bit in enumerate(f"{mask:010b}")
                        if bit == "1"
                    ],
                )

    def test_invalid_tile_size(self):
        from unittest.mock import patch

        from fontris.glyphs import draw_font

        for size in (255, 257):
            with (
                self.subTest(size=size),
                patch("fontris.glyphs.Path.read_bytes", return_value=bytes(size)),
            ):
                with self.assertRaisesRegex(
                    ValueError, "block.raw must contain 256 bytes"
                ):
                    draw_font([".notdef"], {}, [], [])
