"""Draws the gravestone textures and writes its 3D model into the resource pack.

Run: uv run --with pillow tools/draw_gravestone.py [preview.png]

The model has three boxes: a mossy base, an upright stone and a stepped round top.
Faces use the default UVs (taken from each box's position), so every texture is painted
as if the stone were laid flat on the 16x16 grid:
  front.png  the south face: rows 0-1 are the stepped top, rows 2-12 the upright with a
             carved cross. The base's south face uses base.png.
  stone.png  every other face of the upright and the top steps.
  base.png   rows 3-12 are the base's top (moss), rows 13-15 its sides.
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
RP = ROOT / "resourcepack" / "assets" / "mobnet"

# stone ramp, hue-shifted: cool shadows, slightly warm lights
INK = (36, 38, 47)       # carved shadow
DARK = (69, 73, 84)
MID_D = (94, 99, 110)
MID = (120, 125, 135)
LIGHT = (148, 153, 161)
HI = (178, 182, 188)
MOSS_D = (62, 86, 36)
MOSS = (93, 125, 46)
MOSS_L = (138, 170, 66)

# fixed speckles so the stone isn't flat (x, y, colour)
SPECKLE = [(4, 4, MID_D), (10, 3, LIGHT), (6, 9, MID_D), (11, 8, LIGHT), (3, 11, MID_D),
           (9, 11, LIGHT), (12, 5, MID_D), (5, 6, LIGHT), (8, 2, MID_D), (2, 7, LIGHT),
           (13, 10, MID_D), (7, 13, LIGHT), (1, 3, MID_D), (14, 14, LIGHT), (12, 12, MID_D)]


def canvas(fill=MID):
    return Image.new("RGBA", (16, 16), fill + (255,))


def put(img, x, y, c):
    if 0 <= x < 16 and 0 <= y < 16:
        img.putpixel((x, y), c + (255,))


def speckle(img, cols=range(16), rows=range(16)):
    for x, y, c in SPECKLE:
        if x in cols and y in rows:
            put(img, x, y, c)


def draw_stone():
    img = canvas()
    speckle(img)
    # a hairline crack
    for x, y in [(9, 5), (10, 6), (10, 7), (11, 8)]:
        put(img, x, y, DARK)
    return img


def draw_front():
    img = canvas()
    speckle(img, range(3, 13), range(2, 13))
    # stepped top: lit on top, darker at the ends
    for x in range(6, 10):
        put(img, x, 0, HI)
    for x in range(4, 12):
        put(img, x, 1, LIGHT if x in (4, 11) else HI)
    # upright: lit top and left rim, shadowed right rim
    for x in range(3, 13):
        put(img, x, 2, LIGHT)
    for y in range(2, 13):
        put(img, 3, y, LIGHT)
        put(img, 12, y, MID_D)
    put(img, 12, 2, MID)
    # carved cross: 2px arms, shadow along the top inner edge
    cross = {(x, y) for x in (7, 8) for y in range(4, 11)} | {(x, y) for x in range(5, 11) for y in (6, 7)}
    for x, y in cross:
        put(img, x, y, INK if (x, y - 1) not in cross or (x - 1, y) not in cross else DARK)
    for x in (7, 8):  # lit lip under the foot of the cross only; under the arms it reads as a stray line
        put(img, x, 11, LIGHT)
    # moss creeping up from the base on the left
    for x, y, c in [(3, 12, MOSS), (4, 12, MOSS_D), (5, 12, MOSS), (3, 11, MOSS_D), (4, 11, MOSS),
                    (3, 10, MOSS_L), (11, 12, MOSS_D), (12, 12, MOSS), (12, 11, MOSS_D)]:
        put(img, x, y, c)
    return img


def draw_base():
    img = canvas()
    speckle(img)
    # top (rows 3-12): moss blanket with stone showing through, lit front edge
    moss = ["..MMm..........",
            ".MgMMm.....mM..",
            "mMMgMm....mMgM.",
            ".mMMm.....MMMm.",
            "..mm.......mm..",
            "...............",
            ".m..........m..",
            "mMm.......mMMm.",
            "MgMm.....mMgMMm",
            "mMMMm...mMMMMgM"]
    pal = {"m": MOSS_D, "M": MOSS, "g": MOSS_L}
    for row, line in enumerate(moss):
        for col, ch in enumerate(line):
            if ch in pal:
                put(img, col + 1, row + 3, pal[ch])
    # sides (rows 13-15): lit top edge, darker toward the ground, moss drips
    for x in range(16):
        put(img, x, 13, LIGHT)
        put(img, x, 14, MID)
        put(img, x, 15, MID_D)
    for x, y, c in [(1, 13, MOSS), (2, 13, MOSS_L), (2, 14, MOSS_D), (3, 13, MOSS),
                    (10, 13, MOSS_D), (11, 13, MOSS), (12, 13, MOSS), (12, 14, MOSS_D),
                    (13, 13, MOSS_L), (6, 15, DARK), (8, 14, MID_D)]:
        put(img, x, y, c)
    return img


def box(frm, to, tex, south=None):
    faces = {f: {"texture": tex} for f in ("north", "east", "west", "up", "down")}
    faces["south"] = {"texture": south or tex}
    return {"from": frm, "to": to, "faces": faces}


MODEL = {
    "textures": {
        "front": "mobnet:block/gravestone/front",
        "stone": "mobnet:block/gravestone/stone",
        "base": "mobnet:block/gravestone/base",
        "particle": "mobnet:block/gravestone/stone",
    },
    "elements": [
        box([1, 0, 3], [15, 3, 13], "#base"),
        box([3, 3, 6], [13, 14, 10], "#stone", "#front"),
        box([4, 14, 6], [12, 15, 10], "#stone", "#front"),
        box([6, 15, 6], [10, 16, 10], "#stone", "#front"),
    ],
    "display": {
        "gui": {"rotation": [30, 225, 0], "scale": [0.625, 0.625, 0.625]},
        "ground": {"translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
        "fixed": {"scale": [0.5, 0.5, 0.5]},
        "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375, 0.375, 0.375]},
        "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]},
    },
}


def preview(textures, out: Path, scale=12):
    """Oblique render of the model (front, top and right side) to check the look."""
    W = 40 * scale
    img = Image.new("RGBA", (W, W), (40, 44, 52, 255))
    px = img.load()
    shade = {"south": 1.0, "up": 1.15, "east": 0.75}

    def project(x, y, z):  # model units -> screen; depth goes up and to the right
        return (8 + x + (16 - z) * 0.5) * scale, (30 - y - (16 - z) * 0.5) * scale

    quads = []
    for el in MODEL["elements"]:
        (x0, y0, z0), (x1, y1, z1) = el["from"], el["to"]
        tex = lambda f: textures[el["faces"][f]["texture"].lstrip("#")]
        quads.append((z1, "south", tex("south"), lambda u, v, a=(x0, y1, x1, y0, z1): (a[0] + u * (a[2] - a[0]), a[1] - v * (a[1] - a[3]), a[4]),
                      (x0, 16 - y1, x1, 16 - y0)))
        quads.append((z0, "up", tex("up"), lambda u, v, a=(x0, z0, x1, z1, y1): (a[0] + u * (a[2] - a[0]), a[4], a[1] + v * (a[3] - a[1])),
                      (x0, z0, x1, z1)))
        quads.append((z0, "east", tex("east"), lambda u, v, a=(z1, y1, z0, y0, x1): (a[4], a[1] - v * (a[1] - a[3]), a[0] - u * (a[0] - a[2])),
                      (16 - z1, 16 - y1, 16 - z0, 16 - y0)))
    # painter's order: far boxes first, top faces before fronts of the same box
    # boxes are listed bottom-to-top and each one sits behind or above the last, so drawing
    # them in order (top, side, then front of each) is a correct painter's order here
    rank = {"up": 0, "east": 1, "south": 2}
    order = sorted(range(len(quads)), key=lambda i: (i // 3, rank[quads[i][1]]))
    for _, face, tex, at, uv in (quads[i] for i in order):
        u0, v0, u1, v1 = uv
        steps = 48
        for i in range(steps):
            for j in range(steps):
                u, v = (i + 0.5) / steps, (j + 0.5) / steps
                tx = min(15, int(u0 + u * (u1 - u0)))
                ty = min(15, int(v0 + v * (v1 - v0)))
                r, g, b, _ = tex.getpixel((tx, ty))
                k = shade[face]
                sx, sy = project(*at(u, v))
                for dx in range(-scale // 4, scale // 4 + 1):
                    for dy in range(-scale // 4, scale // 4 + 1):
                        X, Y = int(sx + dx), int(sy + dy)
                        if 0 <= X < W and 0 <= Y < W:
                            px[X, Y] = (min(255, int(r * k)), min(255, int(g * k)), min(255, int(b * k)), 255)
    sheet = Image.new("RGBA", (W + 3 * 16 * 8 + 40, W), (40, 44, 52, 255))
    sheet.paste(img, (0, 0))
    for i, name in enumerate(("front", "stone", "base")):
        sheet.paste(textures[name].resize((128, 128), Image.NEAREST), (W + 10 + i * 138, 20))
    sheet.save(out)


def main():
    textures = {"front": draw_front(), "stone": draw_stone(), "base": draw_base()}
    tdir = RP / "textures" / "block" / "gravestone"
    tdir.mkdir(parents=True, exist_ok=True)
    for name, img in textures.items():
        img.save(tdir / f"{name}.png")
    (RP / "models" / "item").mkdir(parents=True, exist_ok=True)
    (RP / "models" / "item" / "gravestone.json").write_text(json.dumps(MODEL, indent=2) + "\n")
    (RP / "items" / "gravestone.json").write_text(json.dumps(
        {"model": {"type": "minecraft:model", "model": "mobnet:item/gravestone"}}, indent=2) + "\n")
    if len(sys.argv) > 1:
        preview(textures, Path(sys.argv[1]))
    print("wrote gravestone textures, model and item definition")


if __name__ == "__main__":
    main()
