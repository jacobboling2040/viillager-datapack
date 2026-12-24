"""Builds the Mob Net resource pack: 16x16 sprites, models and item definitions.

Run: uv run --with pillow python tools/build_resourcepack.py [preview_dir]
"""
import json
import math
from collections import Counter
import sys
from pathlib import Path

from PIL import Image

from mob_faces import MOBS, face

# Vanilla fishing-rod wood ramp, darkest to lightest.
WOOD = ["#281e0b", "#493615", "#684e1e", "#896727"]
# String: cool shadow -> warm highlight (hue-shifted, not just darker).
STRING = ["#6f7383", "#a9a9a6", "#e4ddc8"]

CX, CY, R = 10.0, 5.0, 4.6  # hoop centre and radius


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def hexc(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in t)


def mix(a, b, t):
    """Blend colour a toward b by t (0..1)."""
    return hexc(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def shade(c, f):
    """Darken c, nudging the hue cool (toward blue) as it gets darker."""
    r, g, b = rgb(c)
    return hexc((r * f, g * f, b * f + (1 - f) * 40))


def hoop_pixels():
    ring, inside = {}, set()
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - CX, y - CY)
            if R - 1.05 <= d <= R + 0.35:
                # Light from the top-left: shade by which side of the hoop we are on.
                side = ((x - CX) + (y - CY)) / d
                ring[(x, y)] = WOOD[3] if side < -0.55 else WOOD[2] if side < 0.55 else WOOD[1]
            elif d < R - 1.05:
                inside.add((x, y))
    return ring, inside


def draw(full: bool, mob: str | None = None) -> Image.Image:
    px = {}
    ring, inside = hoop_pixels()

    # Pouch: the net bag hangs from the hoop's lower-right edge.
    pouch = {
        (x, y)
        for y in range(16)
        for x in range(16)
        if y >= CY + 1 and ((x - 12.2) / 2.9) ** 2 + ((y - 9.6) / 4.1) ** 2 <= 1.0
    } - set(ring) - inside
    netted = inside | pouch

    caught = {}
    if full:
        # The caught mob's face fills the hoop, seen through the mesh; its body darkens the bag.
        rows = face(mob)
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c and (7 + i, 2 + j) in netted:
                    caught[(7 + i, 2 + j)] = c
        skin = Counter(c for row in rows for c in row if c).most_common(1)[0][0]
        body = shade(skin, 0.55)
        for p in pouch:
            caught[p] = body
        px.update(caught)

    # Diamond mesh: 1px strings on both diagonals with 3px holes.
    for (x, y) in netted:
        if (x + y) % 4 == 1 or (x - y) % 4 == 1:
            light = (x - CX) + (y - CY)
            string = STRING[2] if light < -1.5 else STRING[1] if light < 4 else STRING[0]
            px[(x, y)] = mix(caught[(x, y)], string, 0.28) if (x, y) in caught else string

    # Pouch outline, so the bag reads as one soft shape.
    for (x, y) in pouch:
        if any((x + dx, y + dy) not in netted and (x + dx, y + dy) not in ring
               for dx, dy in ((1, 0), (-1, 0), (0, 1))):
            px[(x, y)] = STRING[0] if x + y > 22 else STRING[1]

    px.update(ring)

    # Handle: vanilla-style 3-tone diagonal from the bottom-left corner into the hoop.
    for x in range(1, 8):
        y = 15 - x
        px[(x - 1, y)] = WOOD[1]  # shaded upper-left edge
        px[(x, y)] = WOOD[3] if x % 2 else WOOD[2]  # lit core
        px[(x, y + 1)] = WOOD[0]  # dark lower-right edge
    px[(0, 15)] = WOOD[0]

    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < 16 and 0 <= y < 16:
            img.putpixel((x, y), rgb(c) + (255,))
    return img


UPGRADE = [
    "................",
    "...DDDDDDDDDD...",
    "..DLLLLLLLLLMD..",
    "..DLMMMMMMMMSD..",
    "..DLMMMggMMMSD..",
    "..DLMMgGEgMMSD..",
    "..DLMgGeEegMSD..",
    "..DLgGGeeeGgSD..",
    "..DLMgGGeGgMSD..",
    "..DLMMgGGgMMSD..",
    "..DLMMMggMMMSD..",
    "..DLMMMMMMMMSD..",
    "..DMSMSSSSMSSD..",
    "...DSSDDDDSSD...",
    "....DD....DD....",
    "................",
]
# Netherite plate (cool dark greys) with an emerald set in it.
UPGRADE_COLOURS = {
    "D": "#1b1718", "L": "#5c5254", "M": "#3e3637", "S": "#2b2526",
    "g": "#00631c", "G": "#17dd62", "e": "#82f6ad", "E": "#e6fff0",
}


def draw_upgrade() -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(UPGRADE):
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), rgb(UPGRADE_COLOURS[ch]) + (255,))
    return img


LEDGER = [
    "................",
    "...KKKKKKKKKK...",
    "..KbbbbbbbbbbK..",
    "..KbBBBBBBBBdKK.",
    "..KbBBBggBBBdKPK",
    "..KbBBgGEgBBdKPK",
    "..KbBgGeEEgBdKPK",
    "..KbBgGeeEgBdKPK",
    "..KbBBgGGgBBdKPK",
    "..KbBBBggBBBdKPK",
    "..KbBBBBBBBBdKPK",
    "..KbBBBBBBBBdKPK",
    "..KbBBBBBRBBdKPK",
    "..KddddddRdddKpK",
    "...KKKKKKRKKKKK.",
    ".........r......",
]
# Brown leather ledger with an emerald set in the cover, pages on the right, red ribbon.
LEDGER_COLOURS = {
    "K": "#2a1a10", "b": "#a8743f", "B": "#7f512a", "d": "#5a371c",
    "P": "#efe6cf", "p": "#c4b591", "R": "#c0303a", "r": "#7d1a22",
    "g": "#00631c", "G": "#17dd62", "e": "#82f6ad", "E": "#e6fff0",
}


BACKPACK = [
    "......KKKK......",
    ".....Ks..sK.....",
    "....KKKKKKKK....",
    "...KbbbbbbbbK...",
    "..KbBBBBBBBBdK..",
    "..KbBBBBBBBBdK..",
    "..KbBBBggBBBdK..",
    "..KdddgGGgdddK..",
    "..KKKKKggKKKKK..",
    ".KKbBBBBBBBBdKK.",
    "KbKBKKKKKKKKdKBK",
    "KBKBKbBBBBdKdKdK",
    "KBKBKBBBBBdKdKdK",
    "KdKBKddddddKdKdK",
    ".KKdKKKKKKKKdKK.",
    "...KKKKKKKKKK...",
]
# Leather with a gold buckle on the flap, a front pocket and one on each side.
BACKPACK_COLOURS = {
    "K": "#2a1a10", "b": "#b9814a", "B": "#8b5a30", "d": "#5f3b1f", "s": "#6f4826",
    "g": "#a8741a", "G": "#fdd835",
}


def draw_pattern(rows, colours) -> Image.Image:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        assert len(row) == 16, row
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), rgb(colours[ch]) + (255,))
    return img


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def model(name):
    return {"parent": "minecraft:item/handheld_rod", "textures": {"layer0": f"mobnet:item/{name}"}}


def main():
    root = Path(__file__).resolve().parent.parent
    assets = root / "resourcepack/assets/mobnet"
    tex = assets / "textures/item"
    (tex / "net_full").mkdir(parents=True, exist_ok=True)
    preview_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None

    draw(False).save(tex / "net.png")
    draw(True).save(tex / "net_full.png")  # generic: any mob without its own face
    sprites = [("empty", draw(False)), ("generic", draw(True))]
    for name in sorted(MOBS):
        img = draw(True, name)
        img.save(tex / "net_full" / f"{name}.png")
        sprites.append((name, img))

    write_json(assets / "models/item/net.json", model("net"))
    write_json(assets / "models/item/net_full.json", model("net_full"))
    for name in sorted(MOBS):
        write_json(assets / f"models/item/net_full/{name}.json", model(f"net_full/{name}"))

    write_json(assets / "items/net.json", {"model": {"type": "minecraft:model", "model": "mobnet:item/net"}})
    # The datapack stores the caught mob's id as custom_model_data string 0.
    write_json(assets / "items/net_full.json", {"model": {
        "type": "minecraft:select",
        "property": "minecraft:custom_model_data",
        "index": 0,
        "cases": [
            {"when": f"minecraft:{name}",
             "model": {"type": "minecraft:model", "model": f"mobnet:item/net_full/{name}"}}
            for name in sorted(MOBS)
        ],
        "fallback": {"type": "minecraft:model", "model": "mobnet:item/net_full"},
    }})

    draw_upgrade().save(tex / "unbreakable_upgrade.png")
    write_json(assets / "models/item/unbreakable_upgrade.json",
               {"parent": "minecraft:item/generated", "textures": {"layer0": "mobnet:item/unbreakable_upgrade"}})
    write_json(assets / "items/unbreakable_upgrade.json",
               {"model": {"type": "minecraft:model", "model": "mobnet:item/unbreakable_upgrade"}})
    sprites.insert(2, ("upgrade", draw_upgrade()))

    ledger = draw_pattern(LEDGER, LEDGER_COLOURS)
    ledger.save(tex / "trade_ledger.png")
    write_json(assets / "models/item/trade_ledger.json",
               {"parent": "minecraft:item/generated", "textures": {"layer0": "mobnet:item/trade_ledger"}})
    write_json(assets / "items/trade_ledger.json",
               {"model": {"type": "minecraft:model", "model": "mobnet:item/trade_ledger"}})
    sprites.insert(3, ("ledger", ledger))

    backpack = draw_pattern(BACKPACK, BACKPACK_COLOURS)
    backpack.save(tex / "backpack.png")
    write_json(assets / "models/item/backpack.json",
               {"parent": "minecraft:item/generated", "textures": {"layer0": "mobnet:item/backpack"}})
    write_json(assets / "items/backpack.json", {"model": {"type": "minecraft:model", "model": "mobnet:item/backpack"}})
    sprites.insert(4, ("backpack", backpack))

    if preview_dir:
        contact_sheet(sprites).save(preview_dir / "contact_sheet.png")


def contact_sheet(sprites, scale=6, cols=10):
    cell = 16 * scale + 8
    rows = (len(sprites) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * cell, rows * cell), (58, 58, 64, 255))
    for k, (_, img) in enumerate(sprites):
        big = img.resize((16 * scale, 16 * scale), Image.NEAREST)
        sheet.paste(big, ((k % cols) * cell + 4, (k // cols) * cell + 4), big)
    return sheet


if __name__ == "__main__":
    main()
