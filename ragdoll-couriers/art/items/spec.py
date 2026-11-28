"""The deliverables: base items x finishes x colourways. Writes src/shared/ItemSpec.luau, which the game
expands into the full list (src/shared/Items.luau) in exactly the order items() does here, so an item's
id means the same thing to the renderer, the icon sheets and the game.

    python3 items/spec.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalogue import HANDLING, NEW  # noqa: E402

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ART), "src", "shared", "ItemSpec.luau")

# Base items. model: art/export/<model>.fbx. pay: coins for a Plain one at the typical distance.
# fragility/tolerance: see Formula.impactDamage. level: when it starts being offered.
# tags: Bulky (Van), Heavy (Cargo Bike or Van), Cold (Van), Live (Cargo Bike or Van). month: seasonal.
# tier: E Everyday, S Special, X Exotic, L Legendary; it raises the rarity of every finish (see TIER_BUMP).
# Order is permanent: new objects go on the end (catalogue.NEW), because an item's id is its position.
BASES = [
    {"id": "Pillow", "name": "Pillow", "model": "Parcel_Pillow", "pay": 60, "fragility": 0.3, "tolerance": 30, "level": 1, "tier": "E", "tags": []},
    {"id": "Post", "name": "Post", "model": "Parcel_Post", "pay": 50, "fragility": 0.4, "tolerance": 28, "level": 1, "tier": "E", "tags": []},
    {"id": "Teddy", "name": "Teddy", "model": "Parcel_Teddy", "pay": 70, "fragility": 0.35, "tolerance": 28, "level": 1, "tier": "E", "tags": []},
    {"id": "Pizza", "name": "Pizza", "model": "Parcel_Pizza", "pay": 90, "fragility": 0.8, "tolerance": 22, "level": 2, "tier": "E", "tags": []},
    {"id": "Present", "name": "Present", "model": "Parcel_Present", "pay": 150, "fragility": 0.9, "tolerance": 22, "level": 2, "tier": "S", "tags": [], "month": 12},
    {"id": "Pumpkin", "name": "Pumpkin", "model": "Parcel_Pumpkin", "pay": 140, "fragility": 0.9, "tolerance": 24, "level": 2, "tier": "S", "tags": [], "month": 10},
    {"id": "Laptop", "name": "Laptop", "model": "Parcel_Laptop", "pay": 220, "fragility": 1.1, "tolerance": 22, "level": 3, "tier": "S", "tags": []},
    {"id": "TV", "name": "TV", "model": "Parcel_TV", "pay": 300, "fragility": 1.2, "tolerance": 22, "level": 4, "tier": "S", "tags": []},
    {"id": "Vase", "name": "Vase", "model": "Parcel_Vase", "pay": 240, "fragility": 1.6, "tolerance": 20, "level": 5, "tier": "S", "tags": []},
    {"id": "Cake", "name": "Cake", "model": "Parcel_Cake", "pay": 280, "fragility": 1.5, "tolerance": 18, "level": 5, "tier": "S", "tags": []},
    {"id": "FishTank", "name": "Fish Tank", "model": "Parcel_FishTank", "pay": 700, "fragility": 1.7, "tolerance": 18, "level": 7, "tier": "X", "tags": ["Live"]},
    {"id": "Chicken", "name": "Chicken", "model": "Parcel_Chicken", "pay": 500, "fragility": 0.6, "tolerance": 24, "level": 8, "tier": "S", "tags": ["Live"]},
    {"id": "Sofa", "name": "Sofa", "model": "Parcel_Sofa", "pay": 650, "fragility": 0.6, "tolerance": 26, "level": 8, "tier": "S", "tags": ["Bulky"]},
    {"id": "Fridge", "name": "Fridge", "model": "Parcel_Fridge", "pay": 900, "fragility": 0.9, "tolerance": 24, "level": 9, "tier": "S", "tags": ["Bulky", "Heavy"]},
    {"id": "Piano", "name": "Piano", "model": "Parcel_Piano", "pay": 1400, "fragility": 1.3, "tolerance": 20, "level": 10, "tier": "X", "tags": ["Bulky", "Heavy"]},
    {"id": "HotTub", "name": "Hot Tub", "model": "Parcel_HotTub", "pay": 1600, "fragility": 0.7, "tolerance": 24, "level": 12, "tier": "X", "tags": ["Bulky", "Heavy"]},
    {"id": "GoldStatue", "name": "Statue", "model": "Parcel_GoldStatue", "pay": 1200, "fragility": 1.2, "tolerance": 20, "level": 11, "tier": "X", "tags": ["Heavy"]},
    {"id": "AlienEgg", "name": "Alien Egg", "model": "Parcel_AlienEgg", "pay": 1500, "fragility": 1.8, "tolerance": 16, "level": 14, "tier": "L", "tags": ["Live"]},
]

BASES += [
    {"id": i, "name": n, "model": "Parcel_" + i, "pay": pay, "fragility": HANDLING[h][0], "tolerance": HANDLING[h][1], "level": lvl, "tier": t, "tags": tags.split()}
    for i, n, t, pay, h, lvl, tags in NEW
]
TIER_BUMP = {"E": 0, "S": 0, "X": 1, "L": 2}  # rarity steps an object's tier adds to its finish's rarity
EXPORT = os.path.join(ART, "export")
for _b in BASES:
    _b["ready"] = os.path.exists(os.path.join(EXPORT, _b["model"] + ".json"))  # only modelled objects are offered

# Finishes set the rarity. pay: multiplier. In game each maps to a Roblox material (see Items.luau).
RARITIES = ["Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic"]
FINISHES = [
    {"id": "Plain", "rarity": "Common", "pay": 1},
    {"id": "Glossy", "rarity": "Uncommon", "pay": 1.5},
    {"id": "Neon", "rarity": "Rare", "pay": 2.5},
    {"id": "Frosted", "rarity": "Rare", "pay": 2.5},
    {"id": "Candy", "rarity": "Epic", "pay": 5},
    {"id": "Camo", "rarity": "Epic", "pay": 5},
    {"id": "Chrome", "rarity": "Epic", "pay": 5},
    {"id": "Golden", "rarity": "Legendary", "pay": 12},
    {"id": "Galaxy", "rarity": "Legendary", "pay": 12},
    {"id": "Rainbow", "rarity": "Mythic", "pay": 30},
]
# Colourways: the item's coloured areas turned to this hue (Classic keeps the original colours).
COLOURWAYS = [
    {"id": "Classic", "hex": None},
    {"id": "Red", "hex": "e8443a"},
    {"id": "Yellow", "hex": "ffd23f"},
    {"id": "Green", "hex": "43b85c"},
    {"id": "Blue", "hex": "3a7bf0"},
    {"id": "Purple", "hex": "8b5cf6"},
    {"id": "Pink", "hex": "f6a5c0"},
]


def name(base, finish, colour):
    words = [] if finish["id"] == "Plain" else [finish["id"]]
    if colour["id"] != "Classic":
        words.append(colour["id"])
    return " ".join(words + [base["name"]])


def rarity(base, finish):
    return RARITIES[min(RARITIES.index(finish["rarity"]) + TIER_BUMP[base["tier"]], len(RARITIES) - 1)]


def items():
    """Every item, in id order (1-based, like Luau)."""
    out = []
    for base in BASES:
        for finish in FINISHES:
            for colour in COLOURWAYS:
                out.append({"id": len(out) + 1, "base": base["id"], "finish": finish["id"], "colour": colour["id"], "name": name(base, finish, colour), "rarity": rarity(base, finish)})
    return out


def write():
    with open(OUT, "w") as f:
        f.write("-- Generated by art/items/spec.py. Do not edit by hand: change the spec and rerun it.\n")
        f.write("-- Items.luau expands this into every deliverable (bases x finishes x colourways).\n")
        f.write("return {\n")
        for key, value in (("bases", BASES), ("finishes", FINISHES), ("colourways", COLOURWAYS), ("rarities", RARITIES), ("tierBump", TIER_BUMP)):
            f.write(f"\t{key} = {lua_table(value)},\n")
        f.write("}\n")
    print("wrote", OUT, len(items()), "items from", len(BASES), "bases")


def lua_table(v, indent=2):
    t = "\t" * indent
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {lua_table(x, indent + 1)}" for k, x in v.items() if x is not None) + " }"
    if isinstance(v, list):
        if not v:
            return "{}"
        if all(isinstance(x, dict) for x in v):
            return "{\n" + "".join(f"{t}{lua_table(x, indent + 1)},\n" for x in v) + "\t" * (indent - 1) + "}"
        return "{ " + ", ".join(lua_table(x, indent + 1) for x in v) + " }"
    if isinstance(v, bool):
        return "true" if v else "false"
    return json.dumps(v)


if __name__ == "__main__":
    write()
