"""Draws the Storage Heart (a block) and the Storage Remote (an item) and writes their models into the resource pack.

Run: uv run --with pillow --with numpy python3 tools/draw_storage.py [preview.png]
then tools/build_bedrock.py for the Bedrock version.

A placed Heart is a brown mushroom block with all six sides set to "false" (pores outside), which players never place or
see, just as a waystone is a mushroom stem (tools/draw_waystone.py).
"""
import sys

from PIL import Image

from build_resourcepack import draw_pattern
from build_xmas import pose
from draw_waystone import RP, TEX, blockstate, box, write

SIDE = ["KKKKKKKKKKKKKKKK",
        "KgGGbBBBBBBbgGGK",
        "KGggbwwwwwwbggdK",
        "KGgKKKKKKKKKKgdK",
        "KbbKiiiiiiiiKbbK",
        "KBwKiiiiiiiiKwBK",
        "KBwKiiiiiiiiKwBK",
        "KBwKiiiiiiiiKwBK",
        "KBwKiiiiiiiiKwBK",
        "KBwKiiiiiiiiKwBK",
        "KBwKiiiiiiiiKwBK",
        "KbbKiiiiiiiiKbbK",
        "KGgKKKKKKKKKKgdK",
        "KGggbwwwwwwbggdK",
        "KgddbBBBBBBbdddK",
        "KKKKKKKKKKKKKKKK"]
HEART = ["........",
         ".rr..rr.",
         "rWRrrRRr",
         "rRWRRRRd",
         "rRRRRRRd",
         ".rRRRRd.",
         "..rRRd..",
         "...dd..."]
COLOURS = {"K": "#2a1a10", "B": "#8b5a30", "b": "#5f3b1f", "w": "#a87343", "g": "#c98f1e", "G": "#fdd835", "d": "#8d5f14", "i": "#231a33",
           "r": "#e0407a", "R": "#ff6f9f", "W": "#fff0f6", "D": "#a02055"}
REMOTE = ["......K..K......",
          ".....KPKKPK.....",
          "......KggK......",
          "....KKKGGKKK....",
          "...KwwwwwwwbK...",
          "...KwKKKKKKbK...",
          "...KwKriirKbK...",
          "...KwKRrrRKbK...",
          "...KwKiRRiKbK...",
          "...KwKKKKKKbK...",
          "...KwwwwwwwbK...",
          "...KwGwPwGwbK...",
          "...KwwwwwwwbK...",
          "...KwPwGwPwbK...",
          "...KbbbbbbbbK...",
          "....KKKKKKKK...."]


def pattern(rows, size=16):
    padded = [r.ljust(16, ".") for r in rows] + ["." * 16] * (16 - len(rows))
    return draw_pattern(padded, {**COLOURS, "P": "#6fe3d6"}).crop((0, 0, size, size))


def sheet():
    img = Image.new("RGBA", (TEX, TEX))
    img.paste(pattern(SIDE), (0, 0))
    img.paste(pattern([r.replace("d", "D") for r in HEART], 8), (16, 0))
    return img


def elements():
    d = .03  # just in front of the panel, so the two don't flicker
    block = box(0, 0, 0, 16, 16, 16, (0, 0, 16, 16))
    for name, face in block["faces"].items():
        face["cullface"] = name
    heart = (16, 0, 8, 8)
    return [block,
            box(4, 4, -d, 12, 12, 16 + d, heart, faces=("north", "south"), glow=12),
            box(-d, 4, 4, 16 + d, 12, 12, heart, faces=("east", "west"), glow=12),
            box(4, -d, 4, 12, 16 + d, 12, heart, faces=("up", "down"), glow=12)]


def main():
    img = sheet()
    img.save(RP / "mobnet/textures/block/storage_heart.png")
    remote = pattern(REMOTE)
    remote.save(RP / "mobnet/textures/item/storage_remote.png")
    model = elements()
    write(RP / "mobnet/models/block/storage_heart.json", {
        "textures": {"w": "mobnet:block/storage_heart", "particle": "minecraft:block/barrel_side"}, "elements": model, "display": pose(model)})
    write(RP / "mobnet/models/item/storage_remote.json", {"parent": "minecraft:item/generated", "textures": {"layer0": "mobnet:item/storage_remote"}})
    for name, where in (("storage_heart", "block"), ("storage_remote", "item")):
        write(RP / f"mobnet/items/{name}.json", {"model": {"type": "minecraft:model", "model": f"mobnet:{where}/{name}"}})
    write(RP / "minecraft/blockstates/brown_mushroom_block.json", blockstate("brown_mushroom_block", "storage_heart"))
    if len(sys.argv) > 1:
        import numpy as np
        from preview_xmas import render
        both = Image.new("RGB", (900, 500), (150, 176, 205))
        both.paste(render(model, (22, -28, 0), 480, tex=np.asarray(img, float), bg=(150, 176, 205)), (0, 0))
        big = remote.resize((384, 384), Image.Resampling.NEAREST)
        both.paste(big, (500, 50), big)
        both.save(sys.argv[1])


if __name__ == "__main__":
    main()
