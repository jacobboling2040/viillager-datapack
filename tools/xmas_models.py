"""The Christmas items' 3D shapes, for tools/build_xmas.py. Original designs made of boxes.

Units are 1/16 block, y is up, the front faces +z (south) and models are centred on x = z = 8.
Everything shares one 128x128 sheet of 16x16 materials.
"""
import math
import random

from PIL import Image

GOLD, SNOW = (240, 190, 60), (238, 245, 252)
# name: (base colour, pattern). "edge" materials are lit at the top left like a small block; the others tile
MATS = {
    "needle": ((38, 92, 50), "needle"), "needle2": ((56, 122, 62), "needle"), "frond": ((52, 116, 60), "frond"), "deep": ((22, 58, 36), "noise"),
    "snow": (SNOW, "snow"), "bark": ((92, 62, 40), "bark"), "red": ((200, 36, 44), "edge"), "green": ((40, 140, 66), "edge"),
    "gold": (GOLD, "edge"), "blue": ((52, 104, 208), "edge"), "purple": ((146, 70, 190), "edge"), "silver": ((200, 208, 220), "edge"),
    "pink": ((240, 130, 176), "edge"), "white": ((240, 240, 244), "edge"), "candy": ((214, 40, 48), "stripe"), "knit": ((190, 34, 42), "knit"),
    "fur": ((244, 244, 248), "fur"), "antler": ((142, 100, 62), "bark"), "glass": ((214, 238, 250), "glass"), "wood": ((120, 74, 42), "wood"),
    "ginger": ((186, 114, 56), "crumb"), "icing": ((252, 248, 244), "edge"), "skin": ((240, 190, 156), "plain"), "black": ((34, 34, 42), "edge"),
    "coat": ((186, 30, 40), "cloth"), "trouser": ((236, 236, 240), "cloth"), "choco": ((92, 54, 34), "swirl"), "cream": ((252, 244, 226), "swirl"),
    "nog": ((248, 224, 160), "swirl"), "wrapred": ((198, 34, 44), "dots"), "wrapgreen": ((34, 122, 62), "dots"), "wrapblue": ((44, 88, 178), "dots"),
    "ribbon": (GOLD, "ribbon"), "wire": ((26, 60, 34), "plain"), "bred": ((255, 74, 64), "bulb"), "bgreen": ((90, 240, 110), "bulb"),
    "bblue": ((90, 160, 255), "bulb"), "byellow": ((255, 220, 90), "bulb"), "bwhite": ((255, 246, 214), "bulb"), "sgold": ((255, 214, 74), "bulb"),
    "ssilver": ((226, 236, 250), "bulb"), "sred": ((255, 86, 80), "bulb"), "sblue": ((104, 170, 255), "bulb"), "spink": ((255, 150, 200), "bulb"),
    "mug": ((176, 40, 46), "mug"), "cinnamon": ((146, 82, 42), "bark"), "steel": ((92, 104, 120), "edge"), "ice": ((150, 206, 240), "edge"),
    "tag": ((240, 226, 190), "plain"), "teeth": ((250, 250, 244), "teeth"), "plank": ((150, 98, 56), "wood"), "hole": ((16, 18, 24), "plain"),
}
CELL = {name: (i % 8, i // 8) for i, name in enumerate(MATS)}
EDGE = {"edge", "bulb"}


def pixel(kind, x, y, rnd):
    """(brightness, alpha, override colour) of one texel."""
    n = rnd.uniform(-.05, .05)
    if kind == "needle":
        k = 1 + rnd.choice((-.3, -.16, 0, 0, .14, .3))
        return k, 255, None
    if kind == "frond":  # a sprig: spine along v, needles slanting off it, see-through between them
        d = abs(x - 7.5)
        on = d < 1.2 or ((y + int(d)) % 3 != 0 and d < 7.6 - (0 if y > 1 else 3) - (y % 2))
        return 1 + n * 3 + (.22 if (y + int(d)) % 3 == 1 else -.08), 255 if on else 0, (84, 60, 40) if d < 1 else None
    if kind == "noise":
        return 1 + n * 4, 255, None
    if kind == "snow":
        return 1 + n * .6 - (.07 if (x * 5 + y * 3) % 11 == 0 else 0), 255, None
    if kind == "bark":
        return 1 + n + .16 * ((x * 7 + (y // 5) * 3) % 5 - 2) / 2, 255, None
    if kind == "wood":
        return 1 + n + .1 * ((y * 7 + x // 6) % 5 - 2) / 2 - (.2 if y % 8 == 7 else 0), 255, None
    if kind == "stripe":
        s = (x + y) % 4
        return 1 + n, 255, None if s < 2 else (248, 246, 246)
    if kind == "knit":
        return 1 + n + (.14 if (x + (y % 2) * 2) % 4 < 2 else -.12), 255, None
    if kind == "fur":
        return 1 + rnd.choice((-.12, -.06, 0, .04)), 255, None
    if kind == "glass":  # nearly clear, with a frame and a slanting shine
        shine = x + y in (7, 8, 11) and 1 < x < 12
        rim = x in (0, 15) or y in (0, 15)
        return (1.1 if shine else .92), 255 if shine or rim else 0, None
    if kind == "crumb":
        return 1 + rnd.choice((-.14, -.05, 0, 0, .06, .12)), 255, None
    if kind == "cloth":
        return 1 + n + (.05 if y % 2 else -.05), 255, None
    if kind == "swirl":
        a = math.atan2(y - 7.5, x - 7.5) + math.hypot(x - 7.5, y - 7.5) * .7
        return 1 + n + .12 * math.sin(a * 2), 255, None
    if kind == "dots":
        dot = (x % 8, y % 8) in {(2, 1), (1, 2), (2, 2), (3, 2), (2, 3), (6, 5), (5, 6), (6, 6), (7, 6), (6, 7)}
        return 1 + n, 255, (252, 244, 236) if dot else None
    if kind == "ribbon":
        return 1 + n + (.22 if x in (4, 5, 12, 13) else -.18 if x in (0, 15) else 0), 255, None
    if kind == "mug":
        band = y in (5, 6, 9, 10)
        return 1 + n + (.15 if x < 2 else 0), 255, (250, 244, 240) if (y in (4, 11)) or (band and (x + y) % 4 < 2) else None
    if kind == "teeth":
        return 1 - (.5 if x % 4 == 3 or y in (7, 8) else 0), 255, None
    if kind == "bulb":
        return 1.0 + (.35 if 3 <= x <= 6 and 2 <= y <= 5 else 0) - (.16 if y == 15 or x == 15 else 0) + n * .5, 255, None
    if kind == "edge":
        k = 1 + n + (.24 if y == 0 or x == 0 else .08 if y == 1 else -.24 if y == 15 or x == 15 else 0)
        return k + (.3 if 3 <= x <= 5 and 3 <= y <= 5 else 0), 255, None
    return 1 + n, 255, None


def texture():
    rnd = random.Random(25)
    img = Image.new("RGBA", (128, 128))
    for name, (base, kind) in MATS.items():
        cx, cy = CELL[name]
        for y in range(16):
            for x in range(16):
                k, a, c = pixel(kind, x, y, rnd)
                img.putpixel((cx * 16 + x, cy * 16 + y), tuple(max(0, min(255, round(v * k))) for v in (c or base)) + (a,))
    return img


def r3(v):
    return round(v, 3) + 0


def box(x0, y0, z0, x1, y1, z1, mat, rot=None, at=None, glow=0, skip=(), whole=False):
    """A box. rot = (x, y, z) degrees around point `at` (default its centre), applied x first, then y,
    then z. glow 0-15 keeps it bright in the dark. skip: faces nobody can see."""
    kind = MATS[mat][1]
    cx, cy = CELL[mat]
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    faces = {}
    for f, (w, h) in {"north": (dx, dy), "south": (dx, dy), "east": (dz, dy), "west": (dz, dy), "up": (dx, dz), "down": (dx, dz)}.items():
        if f in skip or w < 1e-6 or h < 1e-6:
            continue
        if kind in EDGE or whole:
            uv = [cx * 2, cy * 2, cx * 2 + 2, cy * 2 + 2]
        else:  # one texel per unit, so patterns are not stretched
            w, h = max(1, min(16, w)), max(1, min(16, h))
            uv = [cx * 2, cy * 2, cx * 2 + w / 8, cy * 2 + h / 8]
        faces[f] = {"uv": [r3(v) for v in uv], "texture": "#p"}
    e = {"from": [r3(x0), r3(y0), r3(z0)], "to": [r3(x1), r3(y1), r3(z1)], "faces": faces}
    if rot and any(rot):
        o = at or ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        e["rotation"] = {"x": r3(rot[0]), "y": r3(rot[1]), "z": r3(rot[2]), "origin": [r3(v) for v in o]}
    if glow:
        e["light_emission"] = glow
    return e


def cube(x, y, z, w, h, d, mat, **k):
    """A box from the middle of its underside."""
    return box(x - w / 2, y, z - d / 2, x + w / 2, y + h, z + d / 2, mat, **k)


def round_(x, y, z, r, h, mat, **k):
    """An eight-sided-looking column: two boxes, one turned 45 degrees."""
    w = r * 1.85
    return [cube(x, y, z, w, h, w, mat, **k), cube(x, y + .01, z, w, h - .02, w, mat, rot=(0, 45, 0), **k)]


def ball(x, y, z, r, mat, **k):
    """A round-looking bauble centred on x y z."""
    a, b = r * 2, r * 1.4
    return [cube(x, y - r * .7, z, a, b, b, mat, **k), cube(x, y - r * .7, z, b, b, a, mat, **k), cube(x, y - r, z, b, a, b, mat, **k)]


def bow(x, y, z, s, mat="ribbon"):
    """A bow facing the front, about 5s wide."""
    out = [cube(x, y - .6 * s, z, 1.2 * s, 1.2 * s, 1.1 * s, mat)]
    for d in (-1, 1):
        out += [box(x + min(0, d * 2.4 * s), y - .8 * s, z - .35 * s, x + max(0, d * 2.4 * s), y + .8 * s, z + .35 * s, mat, rot=(0, 0, d * 24), at=(x, y, z)),
                box(x - .5 * s, y - 2.8 * s, z - .2 * s, x + .5 * s, y, z + .2 * s, mat, rot=(0, 0, d * 28), at=(x, y, z))]
    return out


def star(x, y, z, r, mat, depth=2.0, glow=15):
    """A five-pointed star facing the front: each point tapers in four steps."""
    out = []
    for i in range(5):
        for j, w in enumerate((.36, .3, .18, .08)):
            out.append(box(x - w * r, y + r * j * .25, z - depth * (1 - j * .2) / 2, x + w * r, y + r * (j + 1) * .25 + .02,
                           z + depth * (1 - j * .2) / 2, mat, rot=(0, 0, i * 72), at=(x, y, z), glow=glow))
    return out + [cube(x, y - r * .22, z, r * .44, r * .44, depth * 1.35, mat, rot=(0, 0, 45), glow=glow)]


# ------------------------------------------------------------------ the tree
BAUBLES = ["red", "gold", "blue", "silver", "purple", "pink"]
BULBS = ["bred", "byellow", "bblue", "bgreen", "bwhite"]


def tree_shapes(tiers=9, boughs=12, bottom=20, top=94, wide=37, narrow=7, unit=1.0, dress=1):
    """The whole tree around x = z = 0, standing on y = 0, 16 units to the block."""
    u = unit
    out = [cube(0, 0, 0, 9 * u, bottom + 8, 9 * u, "bark"), cube(0, 0, 0, 7 * u, bottom + 8, 11 * u, "bark"), cube(0, 0, 0, 11 * u, bottom + 8, 7 * u, "bark")]
    # the red skirt around the foot
    for a in (0, 30, 60):
        out += [cube(0, 0, 0, 30 * u, 1.0 * u, 30 * u, "knit", rot=(0, a, 0)), cube(0, 0, 0, 32 * u, .5 * u, 32 * u, "fur", rot=(0, a, 0))]
    for t in range(tiers):
        f = t / (tiers - 1)
        y = bottom + (top - bottom) * f
        r = wide + (narrow - wide) * f ** .92
        tilt = 17 + 14 * f
        turn = t * 17
        n = boughs if f < .7 else boughs - 3 if f < .95 else boughs - 5
        step = (top - bottom) / (tiers - 1)
        core = max(1.6 * u, r * (.5 - .2 * f))
        out += [cube(0, y - step * (.25 + .35 * f), 0, core * 1.7, step * 1.15, core * 1.7, "deep", rot=(0, turn + a, 0), skip=("down",)) for a in (0, 45)]
        for i in range(n):
            yaw = turn + i * 360 / n
            ln = r * (1 if i % 2 else .9)
            w = max(3.2 * u, 2 * math.pi * r / n * .5)
            pose = dict(rot=(tilt, yaw, 0), at=(0, y, 0))
            mat = "needle" if (i + t) % 2 else "needle2"
            out += [box(-w / 2, y - 1.5 * u, core * .5, w / 2, y + 1.3 * u, ln * .93, mat, skip=("north",), **pose),
                    box(-w * .85, y - .3 * u, core * .4, w * .85, y - .3 * u, ln * 1.07, "frond", whole=True, **pose)]
            if (i * 5 + t * 3) % 7 < 5:
                out.append(box(-w * .36, y + 1.2 * u, ln * .5, w * .36, y + 2 * u, ln * .95, "snow", skip=("down", "north"), **pose))
            # ornaments hang under the tips
            a, d = math.radians(yaw), ln * .93
            x1, z1 = d * math.cos(math.radians(tilt)) * math.sin(a), d * math.cos(math.radians(tilt)) * math.cos(a)
            y1 = y - d * math.sin(math.radians(tilt))
            k = (i * 3 + t * 5) % 12
            if k % 3 == 0 and f < .97:
                s = (3.1 - 1.1 * f) * u * dress
                out += ball(x1, y1 - s - 1.2 * u, z1, s, BAUBLES[(i + t) % 6]) + [cube(x1, y1 - 1.6 * u, z1, 1.2 * u, 1.4 * u, 1.2 * u, "gold")]
            elif k % 3 == 1:
                s = 1.25 * u * dress
                out += [cube(x1, y1 - 2.6 * u, z1, s * 2, s * 2.2, s * 2, BULBS[(i + t) % 5], rot=(0, yaw, 0), glow=15)]
        if t % 2 == 0 and f < .95:  # a string of gold beads over every other tier
            m = max(10, int(r * .62 / u))
            for i in range(m):
                a = math.tau * i / m
                d = r * .8
                sag = 1.6 * u * math.cos(a * 6)
                out.append(cube(d * math.sin(a), y - d * math.tan(math.radians(tilt)) + 2.2 * u + sag, d * math.cos(a), 1.5 * u, 1.5 * u, 1.5 * u, "gold", rot=(0, math.degrees(a), 0)))
    return out


def move(e, dx, dy, dz, k=1.0):
    """The element scaled by k around 0, then moved."""
    f = lambda p: [r3(p[0] * k + dx), r3(p[1] * k + dy), r3(p[2] * k + dz)]
    e = {**e, "from": f(e["from"]), "to": f(e["to"])}
    if "rotation" in e:
        e["rotation"] = {**e["rotation"], "origin": f(e["rotation"]["origin"])}
    return e


TREE_SCALE = 5 / 3  # the placed tree is drawn this much bigger than its model, as models stop at 3 blocks


def tree_parts():
    """(lower, upper): each is one model, 3 blocks a side. Lower starts at the ground, upper 3 blocks up."""
    parts = ([], [])
    for e in tree_shapes():
        ys = e["rotation"]["origin"][1] if "rotation" in e else (e["from"][1] + e["to"][1]) / 2
        hi = ys > 62
        parts[hi].append(move(e, 8, -16 - (48 / TREE_SCALE if hi else 0), 8, 1 / TREE_SCALE))
    return parts


def tree_item():
    return [move(e, 8, 0, 8, .148) for e in tree_shapes(tiers=5, boughs=9, dress=1.9)] + star(8, 15.3, 8, 2.5, "sgold", 1)


# ------------------------------------------------------------------ decorations
def wreath():
    out = []
    for i in range(16):
        a = i * 22.5
        m = "needle" if i % 2 else "needle2"
        out += [box(6.2, 12.0, .2, 9.8, 15.2, 2.9 + (i % 2) * .4, m, rot=(0, 0, a), at=(8, 8, 1.5)),
                box(5.4, 10.6, 1.6 + (i % 2) * .3, 10.6, 16.2, 1.6 + (i % 2) * .3, "frond", whole=True, rot=(0, 0, a + 11), at=(8, 8, 1.5))]
    for i in range(12):
        a = math.radians(i * 30 + 12)
        x, y = 8 + 5.6 * math.sin(a), 8 + 5.6 * math.cos(a)
        if i % 2:
            out += [cube(x, y - .7, 3.4, 1.3, 1.4, 1.2, BULBS[i // 2 % 5], glow=15)]
        else:
            out += ball(x, y, 3.3, .85, "red") + ball(x + .9, y + .8, 3.1, .6, "red")
    return out + bow(8, 2.7, 4.1, 1.35, "red") + [cube(8, 2.1, 4.9, 1.2, 1.2, .5, "gold")]


def stocking():
    out = [box(4.6, 11, .5, 11.4, 14.2, 4.7, "fur"), box(4.3, 11.5, .3, 11.7, 13.7, 4.9, "fur"), box(5, 6, .8, 11, 11.2, 4.4, "knit"),
           box(5, 1.6, .8, 11, 6.2, 4.5, "knit"), box(1.6, 1.4, .9, 5.4, 5.2, 4.4, "knit"), box(.9, 1.7, 1.1, 2.9, 4.6, 4.2, "fur"),
           box(9.2, 1.4, .7, 11.2, 4.4, 4.6, "fur"), box(5, 7.6, .7, 11.05, 8.4, 4.5, "white"), box(5, 9.2, .7, 11.05, 9.8, 4.5, "white"),
           box(10.4, 14, 1.6, 11.2, 16, 2.4, "ribbon")]
    out += star(8, 6, 4.6, 1.5, "gold", .5, 0)
    # a candy cane and a present peeking out
    out += [box(5.9, 13, 2, 7, 17.4, 3.1, "candy"), box(5.9, 17, 2, 9, 18.1, 3.1, "candy"), box(8, 15.9, 2, 9, 17.4, 3.1, "candy")]
    return out + [box(8.6, 13, 1.4, 10.9, 15.4, 3.7, "wrapgreen", rot=(0, 0, -9)), box(9.4, 13, 1.3, 10, 15.6, 3.8, "ribbon", rot=(0, 0, -9))]


def cane_path(k, x, y, z, height, r, n=9):
    """A candy cane k units thick: a twisted pole and a hook bending to -x."""
    out, h = [], height / 14
    for i in range(14):
        m = "red" if i % 2 else "white"
        out.append(cube(x, y + i * h, z, k, h + .01, k, m, rot=(0, i * 11, 0)))
        out.append(cube(x, y + i * h + h * .2, z, k * 1.02, h * .42, k * 1.02, "white" if i % 2 else "red", rot=(0, i * 11 + 45, 0)))
    for i in range(n):
        a = math.pi * 1.12 * (i + .5) / n
        px, py = x - r + r * math.cos(a), y + height + r * math.sin(a)
        ln = math.pi * 1.12 * r / n
        out.append(box(px - k / 2, py - ln * .62, z - k / 2, px + k / 2, py + ln * .62, z + k / 2, "red" if i % 2 else "white", rot=(0, 0, math.degrees(a))))
    return out


def candy_cane_post():
    out = [cube(8, 0, 8, 8, 1.2, 8, "snow"), cube(8, .02, 8, 8, 1.1, 8, "snow", rot=(0, 45, 0)), cube(8, 1, 8, 5.6, .9, 5.6, "snow", rot=(0, 20, 0))]
    out += [move(e, 0, 0, 0) for e in cane_path(3, 10, 1, 8, 18, 4.2)] + bow(10, 13.4, 9.8, 1.35, "green") + [cube(10, 12.8, 10.6, 1.2, 1.2, .5, "gold")]
    # a little lantern on the hook
    lx = 1.7
    out += [cube(lx, 14.4, 8, .5, 3.4, .5, "black"), cube(lx, 13.8, 8, 3, .8, 3, "black"), cube(lx, 10.6, 8, 2.2, 3.2, 2.2, "byellow", glow=15),
            cube(lx, 10, 8, 3, .7, 3, "black")]
    return out + [cube(lx + a, 10.6, 8 + b, .4, 3.3, .4, "black") for a in (-1.1, 1.1) for b in (-1.1, 1.1)]


def snow_globe():
    out = round_(8, 0, 8, 5.6, 1.4, "wood") + round_(8, 1.4, 8, 4.9, 1.4, "plank") + round_(8, 2.7, 8, 5.2, .6, "gold")
    out += [box(5.8, .7, 13, 10.2, 2.3, 13.4, "gold")]
    out += round_(8, 3.2, 8, 4.4, 1.0, "snow") + [cube(6.6, 4, 9, 3.4, .5, 3, "snow", rot=(0, 20, 0))]
    # inside: a tree, a cottage with a lit window, a snowman
    for i, w in enumerate((3.6, 2.8, 1.9, 1)):
        out += [cube(6, 4.5 + i * 1.25, 7, w, 1.35, w, "needle2", rot=(0, i * 30, 0)), cube(6, 5.6 + i * 1.25, 7, w * .8, .3, w * .8, "snow", rot=(0, i * 30, 0))]
    out += [cube(6, 9.6, 7, .8, .8, .8, "sgold", rot=(0, 45, 0), glow=15)]
    out += [cube(10, 4.2, 7.2, 3, 2.3, 2.8, "plank"), box(9.7, 4.6, 8.55, 10.5, 5.6, 8.75, "byellow", glow=15),
            box(8.1, 6.9, 5.6, 10.3, 7.4, 8.9, "snow", rot=(0, 0, 32)), box(9.7, 6.9, 5.6, 11.9, 7.4, 8.9, "snow", rot=(0, 0, -32)), cube(10.9, 6.8, 6.5, .7, 1.9, .7, "red")]
    out += [cube(8, 4.2, 10.3, 1.5, 1.3, 1.5, "white"), cube(8, 5.4, 10.3, 1, .9, 1, "white"), cube(8, 6.3, 10.3, .8, .6, .8, "black"), cube(8, 5.7, 11, .2, .2, .6, "gold")]
    out += [cube(8 + 3.5 * math.sin(i * 2.4) * (.4 + i % 3 * .28), 6.4 + (i * 1.7) % 5.6, 8 + 3.5 * math.cos(i * 2.4) * (.4 + i % 3 * .28), .35, .35, .35, "white", glow=8) for i in range(16)]
    g = dict(whole=True)
    return out + [cube(8, 3.3, 8, 9.6, 9, 9.6, "glass", **g), cube(8, 12.3, 8, 7.2, 1.2, 7.2, "glass", skip=("down",), **g)]


def nutcracker():
    out = [cube(8, 0, 8, 10, 1.2, 8, "wood"), cube(8, 1.2, 8, 9, .5, 7, "gold")]
    for s in (-1, 1):
        x = 8 + s * 1.75
        out += [cube(x, 1.7, 8.5, 2.6, 1.2, 4, "black"), cube(x, 2.6, 8, 2.5, 3.2, 2.7, "black"), cube(x, 5.6, 8, 2.7, .4, 2.9, "gold"),
                cube(x, 5.9, 8, 2.4, 3.4, 2.5, "trouser"), box(x + s * 1.2 - .1, 6, 7.6, x + s * 1.2 + .1, 9.2, 8.4, "gold")]
        # arm, cuff, hand, epaulette with a fringe
        a = 8 + s * 4.5
        out += [cube(a, 10.6, 8, 2.1, 5.6, 2.4, "coat"), cube(a, 10.2, 8, 2.4, .9, 2.7, "gold"), cube(a, 8.8, 8.1, 1.8, 1.5, 2, "skin"),
                cube(a, 16, 8, 2.8, .9, 3.2, "gold")] + [cube(a + s * 1.1, 15.2, 6.9 + i * .75, .4, 1, .4, "gold") for i in range(4)]
    out += [cube(8, 9, 8, 6.6, 1.6, 4, "coat"), cube(8, 10, 8, 6.4, 6.6, 3.8, "coat"), cube(8, 10.3, 8, 6.8, 1, 4.2, "black"), cube(8, 10.2, 10.1, 1.4, 1.2, .4, "gold"),
            cube(8, 11.4, 9.95, 2.2, 4.8, .2, "white")]
    for i in range(4):
        out += [cube(8, 11.8 + i * 1.15, 10.1, .6, .6, .4, "gold")] + [box(8 + s * 1.7 - 1, 11.95 + i * 1.15, 9.9, 8 + s * 1.7 + 1, 12.25 + i * 1.15, 10.1, "gold") for s in (-1, 1)]
    # head: jaw with teeth, white beard and hair, moustache, rosy cheeks
    out += [cube(8, 16.4, 8, 4.8, 5.4, 4.6, "skin"), cube(8, 16.6, 10.35, 2.6, 1.5, .3, "teeth", whole=True), cube(8, 16.2, 8, 2, .6, 2, "coat"),
            cube(8, 14.7, 10.3, 3, 2, .7, "fur"), cube(8, 14, 10.3, 1.8, 1, .6, "fur"), cube(8, 16.4, 6.6, 5.6, 5, 2.6, "fur"),
            cube(8, 18.9, 10.6, 1, 1.2, 1, "skin")]
    for s in (-1, 1):
        out += [box(8 + min(0, s * 2.4), 18.1, 10.2, 8 + max(0, s * 2.4), 18.8, 10.8, "black", rot=(0, 0, s * 14), at=(8, 18.4, 10.5)),
                cube(8 + s * 1.25, 19.7, 10.3, 1, 1, .2, "white"), cube(8 + s * 1.2, 19.8, 10.45, .5, .7, .15, "black"),
                cube(8 + s * 1.25, 21, 10.35, 1.3, .35, .2, "black"), cube(8 + s * 1.8, 18.5, 10.3, .8, .7, .15, "pink"), cube(8 + s * 2.6, 16.6, 8.2, .7, 3.6, 2.6, "fur")]
    # tall hat
    out += [cube(8, 21.6, 8, 5.4, 6, 5.2, "black"), cube(8, 27.4, 8, 5.9, .8, 5.7, "gold"), cube(8, 21.5, 8, 5.7, .9, 5.5, "gold"),
            cube(8, 21.6, 10.4, 4.6, .5, 1.8, "black")] + star(8, 24.7, 10.75, 1.5, "gold", .4, 0)
    out += [cube(8, 27, 10.4, 1, 2.6, 1, "coat")]
    # a lantern in the left hand, a candy cane staff in the right
    out += [cube(12.5, 8.2, 9.6, 1.8, .4, 1.8, "gold"), cube(12.5, 6.2, 9.6, 1.4, 2, 1.4, "byellow", glow=15), cube(12.5, 5.8, 9.6, 1.9, .5, 1.9, "gold"), cube(12.5, 8.5, 9.2, .3, .8, 1, "gold")]
    return out + [cube(3.5, 1.7 + i * 1.1, 9.8, .8, 1.11, .8, "red" if i % 2 else "white", rot=(0, i * 15, 0)) for i in range(13)] + ball(3.5, 16.6, 9.8, 1, "gold")


def present(paper="wrapred", ribbon="ribbon"):
    out = [cube(8, 0, 8, 11, 7.6, 11, paper), cube(8, 7.4, 8, 12, 2.4, 12, paper), cube(8, 0, 8, 2, 7.7, 11.2, ribbon), cube(8, 0, 8, 11.2, 7.7, 2, ribbon),
           cube(8, 7.35, 8, 2, 2.6, 12.2, ribbon), cube(8, 7.35, 8, 12.2, 2.6, 2, ribbon), cube(8, 9.8, 8, 1.8, 1.6, 1.8, ribbon)]
    for a in (35, 125, 215, 305):
        out += [box(7.1, 10.4, 8, 8.9, 11, 12.2, ribbon, rot=(-38, a, 0), at=(8, 10.4, 8)), box(7.1, 10, 8, 8.9, 10.5, 11.8, ribbon, rot=(-8, a, 0), at=(8, 10.2, 8))]
    return out + [box(10.3, 9.9, 10, 13.3, 10.1, 11.8, "tag", rot=(0, -24, 0)), box(10.9, 10.1, 10.6, 12.8, 10.15, 10.8, "wire", rot=(0, -24, 0), at=(11.8, 10, 10.9))]


def lights_item():
    out = []
    for i in range(20):  # the coiled wire
        a = math.tau * i / 10
        r = 4.6 - (i // 10) * .9
        x, y = 8 + r * math.sin(a), 8 + r * math.cos(a)
        out.append(cube(x, y - .35, 7.6 + (i // 10) * .9, r * .68, .7, .7, "wire", rot=(0, 0, -math.degrees(a))))
        if i % 2 == 0:
            b = BULBS[(i // 2) % 5]
            d = r + 1.6
            bx, by = 8 + d * math.sin(a + .15), 8 + d * math.cos(a + .15)
            out += [cube(bx, by - 1, 7.8 + (i // 10) * .9, 1.7, 2, 1.7, b, rot=(0, 0, -math.degrees(a)), glow=15)]
    return out


def lights_segment():
    """One block of string along z, hanging at y = 8. The function stretches it to fit."""
    out = [box(7.7, 7.75, 0, 8.05, 8.1, 16, "wire"), box(7.95, 7.95, 0, 8.3, 8.3, 16, "wire")]
    for i, z in enumerate((1.6, 4.8, 8, 11.2, 14.4)):
        out += [cube(8, 6.8, z, .9, 1.2, .9, "wire"), cube(8, 5.0, z, 1.5, 1.9, 1.5, BULBS[i], glow=15), cube(8, 4.4, z, .8, .7, .8, BULBS[i], glow=15)]
    return out


def lights_hook():
    return [cube(8, 6.6, 8, 2.6, 2.6, 2.6, "gold"), cube(8, 7.2, 8, 3.2, 1.4, 3.2, "gold", rot=(0, 45, 0))]


# ------------------------------------------------------------------ things to wear
def santa_hat():
    """Fits a head that fills 1.6 to 14.4 on every side (the game's scale for worn items)."""
    out = [cube(8, 10.6, 8, 15, 3.6, 15, "fur"), cube(8, 11.1, 8, 15.8, 2.6, 13.8, "fur"), cube(8, 11.1, 8, 13.8, 2.6, 15.8, "fur")]
    x, y, lean = 8, 13.6, 0
    for w, h, tip in ((13, 3, 4), (11.2, 2.8, 9), (9.2, 2.6, 16), (7.2, 2.4, 26), (5.4, 2.4, 42), (3.8, 2.4, 64), (2.8, 2.6, 92)):
        out.append(box(x - w / 2, y, 8 - w / 2, x + w / 2, y + h + .9, 8 + w / 2, "knit", rot=(0, 0, -tip), at=(x, y, 8)))
        a = math.radians(tip)
        x, y = x + h * math.sin(a), y + h * math.cos(a)
    return out + ball(x + .6, y - 1.6, 8, 2.3, "fur")


def antlers():
    out = [cube(8, 5.4, 8, 9, 1.2, 2, "knit"), cube(8, 5.2, 8, 3, 1.7, 2.3, "gold")]
    for s in (-1, 1):
        x = 8 + s * 2.6
        out += [box(x - .7, 6, 7.3, x + .7, 12, 8.7, "antler", rot=(0, 0, -s * 26), at=(x, 6, 8)),
                box(x + s * 2.4 - .6, 10.8, 7.4, x + s * 2.4 + .6, 16.4, 8.6, "antler", rot=(0, 0, -s * 8), at=(x + s * 2.4, 11, 8)),
                box(x + s * 1.2 - .5, 8.4, 7.5, x + s * 1.2 + .5, 11.8, 8.5, "antler", rot=(0, 0, s * 26), at=(x + s * 1.2, 8.4, 8)),
                box(x + s * 2.6 - .5, 11.6, 7.5, x + s * 2.6 + .5, 15.4, 8.5, "antler", rot=(0, 0, -s * 58), at=(x + s * 2.6, 11.6, 8)),
                box(x + s * 2.9 - .4, 13.6, 7.6, x + s * 2.9 + .4, 16.2, 8.4, "antler", rot=(0, 0, s * 34), at=(x + s * 2.9, 13.6, 8))]
        out += ball(x + s * 1.5, 7.4, 9.2, .8, "red" if s < 0 else "gold")
    return out


# ------------------------------------------------------------------ food and fun
def mug(drink, toppings):
    out = [cube(8, 2, 8, 7, 1, 7, "mug")]
    for a in range(0, 360, 45):  # eight walls around a hollow
        out.append(box(5.9, 2, 11, 10.1, 11, 11.9, "mug", rot=(0, a, 0), at=(8, 6, 8)))
    out += [cube(8, 3, 8, 5.4, 7, 5.4, drink), cube(8, 3, 8, 5.4, 6.98, 5.4, drink, rot=(0, 45, 0))]
    out += [box(11.6, 8.6, 7.3, 14.6, 9.8, 8.7, "mug"), box(13.4, 4.2, 7.3, 14.6, 9, 8.7, "mug"), box(11.6, 3.6, 7.3, 14.2, 4.8, 8.7, "mug")]
    return out + toppings


def hot_cocoa():
    return mug("choco", [cube(6.7, 9.8, 7.2, 2, 1.4, 2, "white", rot=(8, 20, 0)), cube(9.2, 9.8, 7.4, 1.9, 1.5, 1.9, "white", rot=(0, 50, 9)),
                         cube(7.8, 9.8, 9.6, 2, 1.4, 2, "white", rot=(-7, 75, 0)), box(9.6, 8, 9.3, 10.5, 15.5, 10.2, "candy", rot=(0, 0, -14), at=(10, 9, 9.7)),
                         cube(8.2, 11, 8.2, 1.7, 1.2, 1.7, "white", rot=(12, 12, 0))])


def eggnog():
    return mug("nog", [cube(8, 9.8, 8, 5, 1, 5, "cream"), cube(8, 10.6, 8, 3.6, 1.1, 3.6, "cream", rot=(0, 30, 0)), cube(8, 11.5, 8, 2, 1, 2, "cream", rot=(0, 60, 0)),
                       box(9, 8, 6.4, 9.8, 15.6, 7.2, "cinnamon", rot=(-10, 0, -10)), box(9.9, 8, 6.6, 10.6, 14.8, 7.3, "cinnamon", rot=(-10, 0, -16))]
               + [cube(8 + math.sin(i * 2.4) * 2, 10.85, 8 + math.cos(i * 2.4) * 2, .35, .25, .35, "cinnamon") for i in range(9)])


def gingerbread_man():
    z = dict(z0=7, z1=9)
    b = lambda x0, y0, x1, y1, m="ginger", a=0, at=None, lift=0: box(x0, y0, z["z0"] - lift, x1, y1, z["z1"] + lift, m, rot=(0, 0, a) if a else None, at=at)
    out = [b(5.4, 9.6, 10.6, 14), b(6.2, 9, 9.8, 14.7), b(4.9, 10.4, 11.1, 13.2), b(5.6, 4.4, 10.4, 9.4), b(5.2, 5, 10.8, 8.6)]
    for s in (-1, 1):
        x = 8 + s * 2
        out += [b(x + min(0, s * 4.6), 6.6, x + max(0, s * 4.6), 9, a=s * 10, at=(x, 7.8, 8)), b(x + s * 3.9 - .3, 6.4, x + s * 3.9 + .3, 9.2, "icing", a=s * 10, at=(x, 7.8, 8), lift=.15),
                b(x - 1.4, .8, x + 1.4, 5, a=s * 14, at=(x, 5, 8)), b(x - 1.6, 1.8, x + 1.6, 2.4, "icing", a=s * 14, at=(x, 5, 8), lift=.15),
                b(8 + s * 1.3 - .45, 11.8, 8 + s * 1.3 + .45, 12.8, "black", lift=.2), b(8 + s * 1.35 - .5, 10.3, 8 + s * 1.35 + .5, 10.8, "icing", a=s * 32, lift=.2)]
    out += [b(7.1, 10, 8.9, 10.5, "icing", lift=.2)]
    for i, m in enumerate(("red", "green")):
        out += [cube(8, 7.4 - i * 2, 9.2, 1.1, 1.1, .8, m)]
    return out + [cube(8, 8.7, 9.2, .9, .9, .8, "red"), b(6.4, 8.6, 9.6, 9.4, "red", lift=.25)]


def candy_cane():
    return [e for e in cane_path(2, 10.4, 1, 8, 9.6, 2.6, 8)] + bow(10.4, 7.6, 9.4, .8, "green")


def ornament():
    out = []
    for w, y, h in ((6, 2.2, 1), (8.4, 3, 1.2), (9.8, 4.1, 5), (8.4, 9, 1.2), (6, 10, 1)):
        out += [cube(8, y, 8, w, h, w * .7, "red"), cube(8, y, 8, w * .7, h, w, "red"), cube(8, y + .01, 8, w * .84, h - .02, w * .84, "red")]
    out += [cube(8, 6, 8, 9.95, 1.2, 7.05, "gold"), cube(8, 6, 8, 7.05, 1.2, 9.95, "gold"), cube(8, 6.01, 8, 8.4, 1.18, 8.4, "gold")]
    out += [cube(8 + 4.9 * math.sin(a), 4.6 + d, 8 + 4.9 * math.cos(a), .8, .8, .8, "white", rot=(0, math.degrees(a), 0)) for a in (0, math.pi / 2, math.pi, 4.712) for d in (0, 3)]
    return out + [cube(8, 11, 8, 3, 1.6, 3, "gold"), box(7, 12.5, 7.7, 7.5, 14.5, 8.3, "gold"), box(8.5, 12.5, 7.7, 9, 14.5, 8.3, "gold"), box(7, 14.2, 7.7, 9, 14.8, 8.3, "gold")]


def snowball_pack():
    out = []
    for x, y, z in ((5.4, 4.4, 9.4), (10.6, 4.4, 9.4), (8, 4.4, 5.4), (8, 8.8, 8.2)):
        out += ball(x, y, z, 2.9, "snow")
    return out


def gingerbread_faces():
    """16x16 textures for the gingerbread block: side with icing drips, top with icing and sweets, plain."""
    rnd = random.Random(12)
    base = lambda: Image.new("RGBA", (16, 16))
    tex = {}
    def dough(img):
        for y in range(16):
            for x in range(16):
                k = pixel("crumb", x, y, rnd)[0] - (.16 if x in (0, 15) or y in (0, 15) else 0)
                img.putpixel((x, y), tuple(min(255, round(c * k)) for c in MATS["ginger"][0]) + (255,))
        return img
    ice, shade = (252, 248, 244, 255), (222, 210, 212, 255)
    tex["gingerbread_bottom"] = dough(base())
    side = dough(base())
    for x, d in enumerate((3, 4, 5, 4, 3, 3, 4, 6, 6, 4, 3, 4, 5, 5, 3, 3)):
        for y in range(d):
            side.putpixel((x, y), ice)
        side.putpixel((x, d), shade)
    for x in range(1, 15):
        side.putpixel((x, 13 if x % 4 < 2 else 12), ice)
    for x, y, c in ((3, 9, (206, 44, 50)), (8, 9, (56, 160, 78)), (13, 9, (250, 200, 70))):
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
            side.putpixel((min(15, x + a - 1), y + b), c + (255,))
        side.putpixel((x - 1, y), (255, 236, 226, 255))
    tex["gingerbread_side"] = side
    top = base()
    for y in range(16):
        for x in range(16):
            edge = x in (0, 15) or y in (0, 15)
            top.putpixel((x, y), shade if edge or rnd.random() < .06 else ice)
    for i in range(26):
        x, y = rnd.randrange(1, 15), rnd.randrange(1, 15)
        top.putpixel((x, y), rnd.choice(((206, 44, 50, 255), (56, 160, 78, 255), (250, 200, 70, 255), (80, 140, 226, 255))))
    tex["gingerbread_top"] = top
    return tex


STARS = {"gold": "sgold", "silver": "ssilver", "red": "sred", "blue": "sblue", "pink": "spink"}
