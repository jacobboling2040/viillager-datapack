"""The guns' 3D shapes: original designs made of boxes, for tools/build_guns.py.

Units are 1/16 block. Barrels point to -z, y is up, and every gun is centred on x = 8.
"""
from PIL import Image

# one 16x16 swatch per material in a 64x64 sheet: (column, row): (base colour, light edge, dark edge)
SWATCHES = {
    "steel": (0, 0, (74, 78, 86)), "dark": (1, 0, (40, 42, 48)), "polymer": (2, 0, (56, 58, 60)), "silver": (3, 0, (150, 156, 164)),
    "walnut": (0, 1, (112, 68, 38)), "tan": (1, 1, (176, 150, 108)), "olive": (2, 1, (92, 98, 62)), "teal": (3, 1, (46, 104, 112)),
    "brass": (0, 2, (204, 158, 66)), "red": (1, 2, (206, 52, 44)), "amber": (2, 2, (228, 150, 34)), "hole": (3, 2, (14, 14, 17)),
    "lens": (0, 3, (92, 160, 200)), "paper": (1, 3, (196, 60, 52)), "rubber": (2, 3, (30, 31, 34)), "glow": (3, 3, (255, 70, 50)),
}


def TEXTURE(rnd):
    img = Image.new("RGBA", (64, 64))
    for name, (cx, cy, base) in SWATCHES.items():
        for x in range(16):
            for y in range(16):
                k = 1 + rnd.uniform(-0.05, 0.05)
                if name in ("walnut", "tan"):  # grain along the part
                    k += 0.07 * ((y * 7 + (x // 5)) % 5 - 2) / 2
                if name not in ("hole", "glow", "lens"):
                    k += 0.28 if y == 0 or x == 0 else 0.10 if y == 1 else -0.26 if y == 15 or x == 15 else 0
                if name == "lens":
                    k += 0.45 if 3 <= x - y + 4 <= 6 else 0
                img.putpixel((cx * 16 + x, cy * 16 + y), tuple(max(0, min(255, round(c * k))) for c in base) + (255,))
    return img


def box(x0, y0, z0, x1, y1, z1, mat, tilt=0, at=None):
    """A box; tilt turns it (degrees) around the x axis at point `at` (y, z), default its centre."""
    cx, cy, _ = SWATCHES[mat]
    uv = [cx * 4, cy * 4, cx * 4 + 4, cy * 4 + 4]
    b = {"from": [x0, y0, z0], "to": [x1, y1, z1],
         "faces": {f: {"uv": uv, "texture": "#p"} for f in ("north", "south", "east", "west", "up", "down")}}
    if tilt:
        y, z = at or ((y0 + y1) / 2, (z0 + z1) / 2)
        b["rotation"] = {"angle": tilt, "axis": "x", "origin": [8, y, z]}
    return b


def mid(w, y0, z0, y1, z1, mat, **k):
    """A box centred on x = 8, w wide."""
    return box(8 - w / 2, y0, z0, 8 + w / 2, y1, z1, mat, **k)


def tube(r, y, z0, z1, mat):
    """A round-looking barrel: two crossed boxes."""
    return [box(8 - r, y - r * .6, z0, 8 + r, y + r * .6, z1, mat), box(8 - r * .6, y - r, z0, 8 + r * .6, y + r, z1, mat)]


def rail(y, z0, z1):
    """A toothed mounting rail."""
    out, z = [mid(1.3, y, z0, y + .25, z1, "dark")], z0
    while z + .5 <= z1:
        out.append(mid(1.5, y + .25, z, y + .5, z + .5, "dark"))
        z += 1
    return out


def sides(dx, y0, z0, y1, z1, mat, t=.15):
    """The same thin plate on both sides, dx out from the middle."""
    return [box(8 - dx - t, y0, z0, 8 - dx, y1, z1, mat), box(8 + dx, y0, z0, 8 + dx + t, y1, z1, mat)]


def irons(y, front, back):
    """Front post and a rear notch; the sight line is y + 1."""
    return [mid(.3, y, front, y + 1, front + .4, "silver"), mid(.9, y, front - .2, y + .3, front + .6, "dark"),
            box(7.1, y, back, 7.7, y + 1, back + .5, "dark"), box(8.3, y, back, 8.9, y + 1, back + .5, "dark"),
            mid(1.8, y, back, y + .4, back + .5, "dark")]


def kestrel():
    e = [mid(2, 9, 3, 10.8, 14, "steel"), mid(1.8, 7.9, 3.4, 9, 13.4, "dark"), mid(1.5, 10.8, 3.2, 11, 13.8, "steel")]
    e += [box(8 - 1.15, 9.2, 11 + i * .7, 8 + 1.15, 10.6, 11.3 + i * .7, "dark") for i in range(4)]  # slide grip
    e += sides(1, 9.7, 6.5, 10.5, 9, "dark")  # ejection port
    e += tube(.55, 9.9, 1.9, 3, "silver") + [mid(.5, 9.65, 1.85, 10.15, 1.95, "hole")]
    e += [mid(1.7, 3, 10.6, 8.2, 13.4, "walnut", tilt=-14, at=(8.2, 12)), mid(1.9, 2.4, 11.6, 3.1, 14.9, "dark", tilt=-14, at=(3, 13.2))]
    e += sides(.85, 4.6, 11.6, 6.6, 13.2, "brass", t=.1)
    e += [mid(.5, 5.6, 8, 5.95, 10.6, "dark"), mid(.5, 5.6, 7.8, 8, 8.15, "dark"), mid(.35, 6.2, 9.4, 7.9, 9.8, "silver", tilt=-12)]
    e += [mid(.8, 9.8, 14, 11, 14.5, "dark", tilt=20)] + irons(11, 3.7, 12.9)
    return e


def hornet():
    e = [mid(2.4, 8, 2, 11, 15, "polymer"), mid(2, 11, 2.6, 11.4, 14.4, "dark")]
    e += sides(1.2, 8.6, 3, 9.2, 14, "amber") + sides(1.2, 9.8, 7, 10.7, 9.6, "hole")
    e += [mid(2.6, 7.6, -2, 10.2, 2, "dark")] + [mid(2.7, 8.2 + i * .8, -1.6, 8.5 + i * .8, 1.6, "polymer") for i in range(2)]
    e += tube(.55, 9.4, -4.2, -2, "silver") + [mid(.5, 9.15, -4.3, 9.65, -4.2, "hole")]
    e += [mid(1.5, 1.4, 4, 8, 6.4, "dark", tilt=8, at=(8, 5)), mid(1.7, .9, 3.8, 1.6, 6.6, "amber", tilt=8, at=(8, 5))]
    e += [mid(1.6, 3.2, 11.6, 8.2, 14, "polymer", tilt=-16, at=(8.2, 12.6))]
    e += [mid(.5, 5.7, 8, 6.05, 11.6, "dark"), mid(.5, 5.7, 7.8, 8, 8.15, "dark"), mid(.35, 6.2, 10, 8, 10.4, "silver", tilt=-12)]
    e += [box(7, 9.6, 15, 7.4, 10.1, 21, "silver"), box(8.6, 9.6, 15, 9, 10.1, 21, "silver"), mid(2.2, 5.4, 20.6, 10.6, 21.6, "rubber")]
    return e + rail(11.4, 4, 14) + irons(11.9, 2.9, 13.6)


def vanguard():
    e = [mid(2.4, 8.4, 4, 11.2, 14.4, "polymer"), mid(2, 7.2, 6, 8.4, 14, "dark"), mid(2.1, 11.2, 4, 11.6, 14.4, "dark")]
    e += sides(1.2, 9.6, 7, 10.8, 10.2, "hole") + [box(9.2, 9.9, 10.4, 9.9, 10.4, 11.2, "silver")]
    e += [mid(2.8, 8, -5, 11, 4, "teal"), mid(2.2, 11, -5, 11.5, 4, "dark")]
    for i in range(4):
        e += sides(1.4, 9.2, -4.2 + i * 2, 10, -3 + i * 2, "hole", t=.06)
    e += tube(.6, 9.6, -11, -5, "steel") + tube(.95, 9.6, -13, -11, "dark") + [mid(.7, 9.25, -13.1, 9.95, -13, "hole")]
    e += [mid(.6, 9.6, -8, 11.4, -7.4, "dark")]
    e += [mid(1.5, 3.6, 5.2, 7.6, 8, "dark", tilt=6, at=(7.6, 6.6)), mid(1.5, .8, 4.2, 4, 7, "dark", tilt=16, at=(4, 6)), mid(1.65, .4, 3.4, 1, 6.2, "teal", tilt=16, at=(4, 6))]
    e += [mid(1.6, 3, 12, 7.6, 14.2, "polymer", tilt=-18, at=(7.6, 13))]
    e += [mid(.5, 5.4, 8.6, 5.75, 12.2, "dark"), mid(.5, 5.4, 8.4, 7.4, 8.75, "dark"), mid(.35, 5.9, 10.4, 7.6, 10.8, "silver", tilt=-12)]
    e += [mid(1.4, 9, 14.4, 10.6, 18, "dark"), mid(2, 7, 17.6, 10.9, 23, "teal"), mid(2, 5.6, 20, 7, 23, "teal"), mid(2.1, 5.4, 23, 11, 23.7, "rubber")]
    return e + rail(11.6, -4.5, 14) + irons(12.1, -4, 13)


def badger():
    e = [mid(2.4, 8, 5, 11, 13.6, "steel"), mid(2, 11, 5.4, 11.3, 13.2, "dark")] + sides(1.2, 8.6, 7, 9.9, 10.6, "hole")
    e += tube(.85, 10.1, -12, 5, "steel") + [mid(1, 9.6, -12.1, 10.6, -12, "hole")] + tube(.75, 8.3, -8.5, 5, "dark")
    e += [mid(2.2, 7.4, -8.9, 11, -8.1, "silver")]
    e += [mid(2.7, 7.1, -5.5, 9.3, .5, "walnut")] + [mid(2.85, 7.1, -5 + i * 1.3, 9, -4.5 + i * 1.3, "dark") for i in range(4)]
    e += [mid(1.8, 6.4, 12.6, 9.6, 16.5, "walnut", tilt=-24, at=(9.6, 13)), mid(2, 5.2, 15.6, 9.2, 23, "walnut", tilt=-6, at=(9, 16)), mid(2.1, 4.4, 22.6, 8.6, 23.5, "rubber", tilt=-6, at=(9, 16))]
    e += [mid(.5, 6, 9.6, 6.35, 13, "dark"), mid(.5, 6, 9.4, 8, 9.75, "dark"), mid(.35, 6.4, 11, 8, 11.4, "silver", tilt=-12)]
    for i in range(4):  # spare shells on the side
        e += [box(6.1, 8.7, 6 + i * 1.6, 6.8, 10.7, 6.9 + i * 1.6, "paper"), box(6.05, 8.4, 5.95 + i * 1.6, 6.85, 8.8, 6.95 + i * 1.6, "brass")]
    return e + [mid(.5, 11.3, -11.4, 12.3, -11, "brass"), mid(.3, 10.9, -11.5, 11.4, -10.9, "dark"),
                box(7.2, 11.3, 12.2, 7.7, 12.3, 12.7, "dark"), box(8.3, 11.3, 12.2, 8.8, 12.3, 12.7, "dark")]


def longreach():
    e = [mid(2.2, 8.6, 4, 11, 14, "steel"), mid(2.6, 7.2, -3, 9.2, 15, "tan"), mid(2.2, 9.2, -3, 9.8, 4, "tan")]
    e += tube(.75, 10, -8, 4, "dark") + tube(.55, 10, -14, -8, "dark") + tube(.9, 10, -16, -14, "steel") + [mid(.6, 9.7, -16, 10.3, -15.95, "hole")]
    e += sides(1.1, 9.6, 6.6, 10.6, 9.6, "hole")
    e += [box(9.1, 9.7, 11, 11, 10.2, 11.5, "silver"), box(10.7, 8.8, 10.8, 11.5, 9.9, 11.7, "dark")]  # bolt
    e += [mid(1.5, 4.2, 6, 7.3, 9, "dark"), mid(1.6, 3.8, 5.9, 4.3, 9.1, "steel")]
    e += [mid(1.6, 3.6, 12.2, 7.8, 14.4, "tan", tilt=-18, at=(7.8, 13))]
    e += [mid(.5, 5.5, 9.4, 5.85, 12.6, "dark"), mid(.5, 5.5, 9.2, 7.3, 9.55, "dark"), mid(.35, 6, 11, 7.6, 11.4, "silver", tilt=-12)]
    e += [mid(2.2, 7.6, 15, 10.4, 24, "tan"), mid(2.2, 5.6, 19, 7.6, 24, "tan"), mid(1.8, 10.4, 17, 11.3, 22.5, "polymer"), mid(2.3, 5.4, 24, 10.6, 24.8, "rubber")]
    for s in (-1, 1):  # folded bipod
        e.append(box(8 + s * 1.5 - .3, 7, -9.5, 8 + s * 1.5 + .3, 7.6, -2.8, "steel"))
    e.append(mid(3.4, 6.9, -3.4, 7.7, -2.6, "steel"))
    return e + rail(11, 4.5, 13.5) + irons(11.5, 4.7, 13)


def mammoth():
    e = [mid(3, 8, 2, 11.2, 15, "olive"), mid(2.6, 11.2, 3, 12, 14, "olive"), mid(2.7, 7.2, 4, 8, 14.6, "dark")]
    e += [mid(3.1, 9, 8 + i * 1.2, 10.6, 8.5 + i * 1.2, "dark") for i in range(4)]
    e += [mid(2.8, 7.8, -5, 10.8, 2, "dark")]
    for i in range(3):
        e += sides(1.4, 8.6, -4.2 + i * 2, 9.9, -3 + i * 2, "olive", t=.1)
    e += tube(.95, 9.6, -12, -5, "steel") + [mid(2.1, 8.6, -11.4 + i * 1.6, 10.6, -10.8 + i * 1.6, "dark") for i in range(4)]
    e += tube(1.2, 9.6, -14.5, -12, "dark") + [mid(.9, 9.15, -14.6, 10.05, -14.5, "hole")]
    e += [box(4.6, 2.6, 4, 8.6, 7.6, 9, "olive"), box(4.4, 7, 3.8, 8.8, 7.8, 9.2, "dark"), box(4.5, 4.6, 5.6, 4.6, 5.8, 7.4, "amber")]
    e += [box(5.6 + i * .45, 7.8 + i * .55, 5.4, 6.4 + i * .45, 8.4 + i * .55, 7.6, "brass") for i in range(3)]  # belt
    e += [mid(1.7, 3, 12.2, 7.6, 14.6, "dark", tilt=-16, at=(7.6, 13))]
    e += [mid(.5, 5.4, 9.6, 5.75, 12.6, "dark"), mid(.5, 5.4, 9.4, 7.3, 9.75, "dark"), mid(.35, 5.9, 11, 7.6, 11.4, "silver", tilt=-12)]
    e += [mid(2.2, 8, 15, 10.6, 19, "dark"), mid(2.4, 6, 19, 11, 24, "olive"), mid(2.5, 5.8, 24, 11.2, 24.8, "rubber")]
    for s in (-1, 1):
        e += [box(8 + s * 1.8 - .3, 6.6, -11, 8 + s * 1.8 + .3, 7.3, -4, "steel")]
    e += [mid(4.4, 7, -4.8, 7.8, -4, "steel")]
    e += [box(10, 12, -1.6, 10.5, 13.6, -1.1, "dark"), box(9.4, 13.4, -1.8, 9.9, 13.9, 2.6, "dark"), box(9.2, 10.6, -1.6, 10.4, 12.1, -1, "dark")]
    return e + rail(12, 4, 14) + irons(12.5, 4.2, 13.4)


def blizzard():
    """A snowball launcher: a red and white striped barrel with a hopper full of snow."""
    e = [mid(3, 7.6, 3, 11, 13.6, "red"), mid(2.6, 11, 3.4, 11.5, 13.2, "silver"), mid(3.2, 8.6, 5, 9.4, 12, "silver")]
    e += tube(1.7, 9.4, -9, 3, "red")
    for i in range(4):
        e += tube(1.78, 9.4, -8.4 + i * 3, -7 + i * 3, "silver")
    e += tube(2.1, 9.4, -10.4, -9, "teal") + [mid(2.4, 8.2, -10.5, 10.6, -10.4, "hole")]
    e += [box(6.2, 11.4, 5, 9.8, 12.2, 10, "teal"), box(5.2, 12.2, 4, 10.8, 15, 11, "teal"), box(5.7, 14.4, 4.5, 10.3, 15.6, 10.5, "silver")]
    e += [box(x - 1, 15, z - 1, x + 1, 16, z + 1, "silver") for x, z in ((7, 6.6), (9.1, 6.6), (7.3, 8.6), (9, 8.8))]
    e += [mid(1.7, 3, 10.8, 7.8, 13.2, "walnut", tilt=-16, at=(7.8, 12)), mid(1.7, 4.4, -3.4, 7.8, -1.2, "walnut", tilt=6)]
    e += [mid(.5, 5.4, 8, 5.75, 11, "dark"), mid(.5, 5.4, 7.8, 7.8, 8.15, "dark"), mid(.35, 5.9, 9.4, 7.7, 9.8, "silver", tilt=-12)]
    return e + [mid(2, 7.4, 13.6, 10.6, 17.5, "walnut"), mid(2.2, 5.4, 17, 11, 21.4, "walnut"), mid(2.3, 5.2, 21.4, 11.2, 22.2, "rubber")] + irons(15.6, 4.7, 10)


SHAPES = {"kestrel": kestrel, "hornet": hornet, "vanguard": vanguard, "badger": badger, "longreach": longreach, "mammoth": mammoth, "blizzard": blizzard}
SCALES = {"kestrel": .85, "hornet": .85, "vanguard": .85, "badger": .85, "longreach": .85, "mammoth": .9, "blizzard": .85}
MODELS = {g: (f(), SCALES[g]) for g, f in SHAPES.items()}

# height of the optics' mount, its z, the muzzle (y, z, radius) and the grip's spot under the barrel (y, z)
ATTACHMENTS_AT = {
    "kestrel": dict(top=11, z=9, muzzle=(9.9, 1.9, .9), grip=None),
    "hornet": dict(top=11.9, z=8, muzzle=(9.4, -4.2, .95), grip=(7.6, .6)),
    "vanguard": dict(top=12.1, z=8, muzzle=(9.6, -13, 1.1), grip=(8, -1.5)),
    "badger": dict(top=11.3, z=8, muzzle=(10.1, -12, 1.2), grip=(7.1, -2.5)),
    "longreach": dict(top=11.5, z=8.5, muzzle=(10, -16, 1), grip=(7.2, -.5)),
    "mammoth": dict(top=12.5, z=8, muzzle=(9.6, -14.5, 1.3), grip=(7.8, -1)),
    "blizzard": dict(top=15.6, z=8, muzzle=(9.4, -10.4, 2), grip=None),
}
OPTIC_LINE = 1.9  # centre of the red dot and scope above the mount
SIGHT = {g: ((12 if g == "kestrel" else 12.3 if g == "badger" else a["top"] + 1), a["top"] + OPTIC_LINE)
         for g, a in ATTACHMENTS_AT.items()}


def reddot(y, z):
    c = y + OPTIC_LINE
    return [mid(1.9, y, z - 1.6, y + .7, z + 1.6, "dark"), box(6.7, y + .7, z - 1, 7, c + 1.1, z + .6, "dark"),
            box(9, y + .7, z - 1, 9.3, c + 1.1, z + .6, "dark"), mid(2.6, c + 1.1, z - 1, c + 1.4, z + .6, "dark"),
            mid(.16, c - .08, z - .6, c + .08, z - .55, "glow"), box(9.3, y + .8, z - .5, 9.6, y + 1.5, z + .3, "red")]


def scope(y, z):
    """Hollow, so you can look through it."""
    c = y + OPTIC_LINE
    def ring(r, z0, z1, mat, t=.25):
        return [box(8 - r, c - r, z0, 8 - r + t, c + r, z1, mat), box(8 + r - t, c - r, z0, 8 + r, c + r, z1, mat),
                box(8 - r + t, c + r - t, z0, 8 + r - t, c + r, z1, mat), box(8 - r + t, c - r, z0, 8 + r - t, c - r + t, z1, mat)]
    e = ring(1.3, z - 5, z - 2.6, "dark") + ring(1.05, z - 2.6, z + 2, "steel") + ring(1.25, z + 2, z + 4, "dark")
    e += [mid(1.5, y, z - 1.8, c - 1.05, z - .9, "dark"), mid(1.5, y, z + .7, c - 1.05, z + 1.6, "dark")]
    e += [mid(.8, c + 1.05, z - .7, c + 1.7, z + .1, "dark"), box(9.05, c - .4, z - .7, 9.7, c + .4, z + .1, "dark")]
    e += [mid(.06, c - 1.05, z - 2.5, c - .25, z - 2.45, "hole"), mid(.06, c + .25, z - 2.5, c + 1.05, z - 2.45, "hole"),
          box(6.95, c - .03, z - 2.5, 7.75, c + .03, z - 2.45, "hole"), box(8.25, c - .03, z - 2.5, 9.05, c + .03, z - 2.45, "hole"),
          mid(.1, c - .05, z - 2.5, c + .05, z - 2.45, "glow")]
    return e


def suppressor(y, z, r):
    z0 = max(-15.99, z - 6.5)  # models cannot go past -16 (the hole sits a hair further), so long barrels get it pulled back over the muzzle
    z1 = z0 + 6.7
    e = tube(r, y, z0, z1, "dark") + [mid(.6, y - .3, z0 - .001, y + .3, z0 + .05, "hole")]
    return e + [b for i in range(3) for b in tube(r + .08, y, z0 + 1 + i * 1.6, z0 + 1.5 + i * 1.6, "polymer")]


def foregrip(y, z):
    return [mid(1.8, y - .6, z - 1.3, y, z + 1.3, "dark"), mid(1.4, y - 4.6, z - .9, y - .5, z + .9, "rubber", tilt=10, at=(y, z)),
            mid(1.6, y - 5, z - 1.05, y - 4.4, z + 1.05, "dark", tilt=10, at=(y, z))]


def attachment(kind, gun):
    if kind == "rounds":  # three bullets
        return [b for i, (x, z) in enumerate(((5.6, 8), (8, 7), (10.4, 8.4))) for b in (
            box(x - .9, 3, z - .9, x + .9, 8.6, z + .9, "brass"), box(x - 1.05, 2.6, z - 1.05, x + 1.05, 3.1, z + 1.05, "amber"),
            box(x - .75, 8.6, z - .75, x + .75, 10.2, z + .75, "walnut"), box(x - .4, 10.2, z - .4, x + .4, 11.4, z + .4, "walnut"))]
    if kind == "snowballs":
        return [box(x - r, y - r, z - r, x + r, y + r, z + r, "silver") for x, y, z, r in ((5.6, 5, 9, 2.4), (10.4, 5, 9, 2.4), (8, 5, 5.2, 2.4), (8, 9, 7.8, 2.4))]
    if kind == "shells":
        return [b for x, z in ((5.6, 8), (8.6, 7), (11, 9)) for b in (
            box(x - 1.15, 4.4, z - 1.15, x + 1.15, 10.6, z + 1.15, "paper"), box(x - 1.25, 2.6, z - 1.25, x + 1.25, 4.4, z + 1.25, "brass"))]
    if gun is None:  # the loose item, in the middle
        return {"reddot": lambda: reddot(6, 8), "scope": lambda: scope(6, 8.5), "supp": lambda: suppressor(8, 11.3, 1.2),
                "grip": lambda: foregrip(10.5, 8)}[kind]()
    a = ATTACHMENTS_AT[gun]
    if kind == "supp":
        return suppressor(*a["muzzle"])
    if kind == "grip":
        return foregrip(*a["grip"])
    return (reddot if kind == "reddot" else scope)(a["top"], a["z"])
