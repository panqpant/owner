"""The big world's own colour sheet: lib.PALETTE's 8 x 8 swatches with the loud ones calmed. Every world mesh is coloured by
one small texture, so this regrades the whole map at once, without touching a model. Vehicles, parcels and people keep
the bright original: they're what should stand out.

python art/map/world_palette.py  ->  art/export/map/palette_world.png (upload; its id goes on the world meshes' SurfaceAppearances)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import GRID, PALETTE, SWATCH  # noqa: E402

WORLD = {
    "white": "ece7dc", "cream": "ecdcbc", "lightgrey": "bfc1c6", "grey": "8b8e96", "charcoal": "41434c", "black": "26272d",
    "red": "c8473d", "coral": "dc7a5f", "orange": "dd9445", "yellow": "e8bd57", "lime": "a4bf5b", "green": "56a052", "darkgreen": "35704a",
    "teal": "45998f", "skyblue": "86b2d3", "blue": "4472bd", "navy": "2e3d63", "purple": "7d6bb8", "pink": "dba0b4", "magenta": "b9567f",
    "brown": "87583c", "darkbrown": "55382a", "tan": "cda678", "wood": "ab774a", "brick": "ab5542", "stone": "a39d92", "concrete": "b1aea6",
    "asphalt": "4b4c50", "grass": "71b950", "sand": "e2cb93", "rust": "9c5433", "tint": "84abc4", "tintdark": "38597a", "glass": "b5d5e6",
    "pumpkin": "e08a3c", "steel": "929aa6",
}


def main():
    im = Image.new("RGBA", (GRID * SWATCH, GRID * SWATCH), (255, 0, 255, 255))
    for i, (name, (hexc, _, _, _)) in enumerate(PALETTE.items()):
        h = WORLD.get(name, hexc)
        x, y = i % GRID * SWATCH, i // GRID * SWATCH
        im.paste(tuple(int(h[j : j + 2], 16) for j in (0, 2, 4)) + (255,), (x, y, x + SWATCH, y + SWATCH))
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export", "map", "palette_world.png")
    im.save(out)
    print(out)


if __name__ == "__main__":
    main()
