"""Build once per test process and shape the fresh font with HarfBuzz."""

import atexit
import json
import os
import unittest
from functools import cache
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from fontris.compiler import build
from tests.reference import reference

engine = os.environ.get("SHAPER", "ot")
fixtures = Path(__file__).parent / "fixtures"


@cache
def fresh_font():
    directory = TemporaryDirectory()
    atexit.register(directory.cleanup)
    path = Path(directory.name) / "Fontris.ttf"
    build(path)
    return path


def shape(seed, cmd, default=False, *, font=None):
    token = seed if isinstance(seed, str) else f"{seed:04X}"
    text = ">" + ("" if default else token) + cmd
    glyphs = json.loads(
        check_output(
            [
                "hb-shape",
                "--shapers=" + engine,
                str(font or fresh_font()),
                text,
                "-O",
                "json",
            ]
        )
    )
    names = [g["g"] for g in glyphs]
    return text, glyphs, names


class FontCase(unittest.TestCase):
    def compare(self, seed, cmd, default=False):
        text, glyphs, names = shape(seed, cmd, default)
        rows, lines, over, preview = reference(seed, cmd)
        context = (text[:40], len(text))
        self.assertFalse(any(g.startswith("u") for g in names), context)
        self.assertEqual(
            [g for g in names if g.startswith("R")],
            [f"R{mask}" for mask in rows],
            context,
        )
        self.assertEqual(
            [g for g in names if g.startswith("N")], [f"N{min(999, lines)}"], context
        )
        self.assertEqual(
            [g for g in names if g.startswith("V")], [f"V{preview}"], context
        )
        self.assertNotIn("dead", names, context)
        self.assertEqual("end" in names, over, context)
        self.assertEqual(
            [g["dy"] for g in glyphs if g["g"].startswith("R")],
            list(range(912, -1, -48)),
            context,
        )
        return rows, lines, over
