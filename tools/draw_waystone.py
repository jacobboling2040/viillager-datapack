"""Draws the waystone's texture and writes its 3D model into the resource pack.

Run: uv run --with pillow --with numpy python3 tools/draw_waystone.py [preview.png]
then tools/build_bedrock.py for the Bedrock version.

A placed waystone is a mushroom stem block with all six sides set to "false" (pores outside), which players never
place or see: being a real block, it can be clicked, mined and protected like any other, on Java and on Bedrock.
The model fills that block and stands on top of it, 30 units (almost two blocks) tall. Bedrock allows no more.
"""
import json
import sys
from pathlib import Path

from PIL import Image

from build_xmas import pose

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "resourcepack/assets"
SIDES = ("down", "east", "north", "south", "up", "west")
TEX = 64  # the sheet is 64x64 pixels, and Java counts 16 units across any sheet

INK, DARK, MID_D, MID, LIGHT, HI = (36, 38, 47), (69, 73, 84), (94, 99, 110), (120, 125, 135), (148, 153, 161), (178, 182, 188)
MOSS_D, MOSS, MOSS_L = (62, 86, 36), (93, 125, 46), (138, 170, 66)
GLOW_D, GLOW, GLOW_L, GLOW_W = (40, 120, 140), (64, 190, 200), (132, 236, 232), (224, 255, 250)

RUNE = ("...##...",
        "..#..#..",
        ".#.##.#.",
        "#.#++#.#",
        "#.#++#.#",
        ".#.##.#.",
        "..#..#..",
        "...##...")
MARKS = ("####", "...#", ".###", ".#..", ".###", "...#", "##.#")


def sheet():
    img = Image.new("RGBA", (TEX, TEX))

    def put(x, y, c):
        img.putpixel((x, y), c + (255,))

    def stone(x0, y0, w, h, seed):
        for y in range(h):
            for x in range(w):
                n = (x * 7 + y * 13 + x * y * 3 + seed) % 17
                c = LIGHT if n == 0 else MID_D if n in (5, 11) else MID
                if y == 0 or x == 0:
                    c = HI if y == 0 else LIGHT
                elif y == h - 1 or x == w - 1:
                    c = DARK if y == h - 1 else MID_D
                put(x0 + x, y0 + y, c)

    stone(0, 0, 16, 16, 3)  # the side of the block: a sunken panel with moss creeping up from the ground
    for i in range(3, 13):
        put(i, 3, INK)
        put(3, i, DARK)
        put(i, 12, LIGHT)
        put(12, i, LIGHT)
    for x, top in enumerate((3, 2, 3, 1, 1, 0, 1, 2, 1, 0, 0, 1, 1, 3, 2, 4)):
        for y in range(top):
            put(x, 15 - y, MOSS_L if y == top - 1 else MOSS if (x + y) % 3 else MOSS_D)
    stone(16, 0, 16, 16, 8)  # its top
    for x, y in ((1, 1), (2, 1), (1, 2), (13, 14), (14, 14), (14, 13), (12, 14), (14, 2), (1, 13)):
        put(16 + x, y, MOSS if (x + y) % 2 else MOSS_L)
    stone(32, 0, 16, 16, 5)  # its underside
    stone(0, 16, 12, 12, 2)  # the step and, from its rows, the step's edge
    stone(16, 16, 8, 10, 6)  # the standing stone
    for y in range(1, 9):
        put(23, 16 + y, MID_D)
    stone(24, 16, 8, 8, 9)
    for y, row in enumerate(RUNE):  # what glows
        for x, ch in enumerate(row):
            if ch != ".":
                put(32 + x, 16 + y, GLOW_W if ch == "+" else GLOW_L if x + y < 8 else GLOW)
    for y, row in enumerate(MARKS):
        for x, ch in enumerate(row):
            if ch == "#":
                put(40 + x, 16 + y, GLOW_L if y < 4 else GLOW)
    for y in range(4):  # the crystal
        for x in range(4):
            put(48 + x, 16 + y, (GLOW_W, GLOW_L, GLOW, GLOW_D)[min(3, max(0, x + y - 1))])
    return img


def box(x0, y0, z0, x1, y1, z1, side, top=None, bottom=None, faces=None, glow=0, turn=0):
    """uv areas are (x, y, width, height) in pixels."""
    pick = {"up": top or side, "down": bottom or side}
    out = {}
    for f in faces or SIDES:
        x, y, w, h = pick.get(f, side)
        out[f] = {"uv": [v * 16 / TEX for v in (x, y, x + w, y + h)], "texture": "#w"}
    e = {"from": [x0, y0, z0], "to": [x1, y1, z1], "faces": out}
    if glow:
        e.update(light_emission=glow, shade=False)
    if turn:
        e["rotation"] = {"x": 0, "y": turn, "z": 0, "origin": [8, 8, 8]}
    return e


def elements():
    round_ = ("north", "south", "east", "west")
    block = box(0, 0, 0, 16, 16, 16, (0, 0, 16, 16), (16, 0, 16, 16), (32, 0, 16, 16))
    for name, face in block["faces"].items():
        if name != "up":  # the step stands on it
            face["cullface"] = name
    d = .03  # just in front of the stone, so the two don't flicker
    return [
        block,
        box(2, 16, 2, 14, 18, 14, (0, 16, 12, 2), (0, 16, 12, 12), faces=(*round_, "up")),
        box(4, 18, 4, 12, 26, 12, (16, 16, 8, 8), (24, 16, 8, 8), faces=(*round_, "up")),
        box(5, 26, 5, 11, 27, 11, (17, 16, 6, 1), (25, 17, 6, 6), faces=(*round_, "up")),
        box(4, 4, -d, 12, 12, 16 + d, (32, 16, 8, 8), faces=("north", "south"), glow=12),
        box(-d, 4, 4, 16 + d, 12, 12, (32, 16, 8, 8), faces=("east", "west"), glow=12),
        box(6, 18.5, 4 - d, 10, 25.5, 12 + d, (40, 16, 4, 7), faces=("north", "south"), glow=12),
        box(4 - d, 18.5, 6, 12 + d, 25.5, 10, (40, 16, 4, 7), faces=("east", "west"), glow=12),
        box(6.5, 27, 6.5, 9.5, 30, 9.5, (48, 16, 4, 4), faces=(*round_, "up"), glow=15, turn=45),
    ]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def blockstate(block="mushroom_stem", special="waystone"):
    """The vanilla mushroom block, except where all six sides are "false"."""
    turns = {"north": {}, "east": {"y": 90}, "south": {"y": 180}, "west": {"y": 270}, "up": {"x": 270}, "down": {"x": 90}}
    parts = [{"when": {side: "true"}, "apply": {"model": f"minecraft:block/{block}", **({"uvlock": True} if t else {}), **t}} for side, t in turns.items()]
    for side, t in turns.items():
        others = {"OR": [{o: "true"} for o in turns if o != side]}
        parts.append({"when": {"AND": [{side: "false"}, others]}, "apply": {"model": "minecraft:block/mushroom_block_inside", **t}})
    return {"multipart": [*parts, {"when": {s: "false" for s in turns}, "apply": {"model": f"mobnet:block/{special}"}}]}


def main():
    path = RP / "mobnet/textures/block/waystone.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img = sheet()
    img.save(path)
    model = elements()
    write(RP / "mobnet/models/block/waystone.json", {
        "textures": {"w": "mobnet:block/waystone", "particle": "minecraft:block/stone_bricks"}, "elements": model, "display": pose(model)})
    write(RP / "mobnet/items/waystone.json", {"model": {"type": "minecraft:model", "model": "mobnet:block/waystone"}})
    write(RP / "minecraft/blockstates/mushroom_stem.json", blockstate())
    if len(sys.argv) > 1:
        import numpy as np
        from preview_xmas import render
        render(model, (22, -28, 0), 700, tex=np.asarray(img, float), bg=(150, 176, 205)).save(sys.argv[1])


if __name__ == "__main__":
    main()
