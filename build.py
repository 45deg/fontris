"""Compile the Fontris OpenType font."""

from pathlib import Path

from fontris.compiler import build

if __name__ == "__main__":
    build(Path(__file__).with_name("Fontris.ttf"))
