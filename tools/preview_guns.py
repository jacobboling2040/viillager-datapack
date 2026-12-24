"""Draws the gun models without the game, to check their look. Not the real renderer, but it uses the
same model files, poses and first-person camera.

Run: uv run --with pillow --with numpy python3 tools/preview_guns.py out.png
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PACK = Path(__file__).resolve().parent.parent / "resourcepack/assets/mobnet"
TEX = np.asarray(Image.open(PACK / "textures/item/gun/parts.png").convert("RGB"), float)
SHADE = {"up": 1, "down": .5, "north": .8, "south": .8, "east": .65, "west": .65}


def load(ref):
    m = json.loads((PACK / f"models/{ref.split(':')[1]}.json").read_text())
    if "parent" in m:
        p = load(m["parent"])
        return {**p, **m, "display": {**p.get("display", {}), **m.get("display", {})}}
    return m


def resolve(node, ctx, flags, sneak):
    kind = node["type"].split(":")[1]
    if kind == "model":
        return [load(node["model"])]
    if kind == "composite":
        return [m for n in node["models"] for m in resolve(n, ctx, flags, sneak)]
    if kind == "condition":
        ok = sneak if node["property"].endswith("keybind_down") else flags[node["index"]]
        return resolve(node["on_true" if ok else "on_false"], ctx, flags, sneak)
    if kind == "select":
        return resolve(next((c["model"] for c in node["cases"] if ctx in c["when"]), node["fallback"]), ctx, flags, sneak)
    return []


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def quads(el):
    a, b = np.array(el["from"], float), np.array(el["to"], float)
    (x0, y0, z0), (x1, y1, z1) = a, b
    f = {"north": [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)], "south": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
         "west": [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)], "east": [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
         "up": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], "down": [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]}
    for name, face in el["faces"].items():
        p = np.array(f[name], float)
        if "rotation" in el:
            r = el["rotation"]
            o = np.array(r["origin"], float)
            p = (p - o) @ rot(r["axis"], r["angle"]).T + o
        yield name, face["uv"], p


def draw(item, ctx, flags=(0, 0, 0, 0), sneak=False, size=(480, 300), first=False, pose=None):
    W, H = size
    img = np.zeros((H, W, 3)) + (np.array([120, 150, 185]) if first else np.array([198, 198, 198]))
    zb = np.full((H, W), 1e9)
    tree = json.loads((PACK / f"items/gun/{item}.json").read_text())["model"]
    for m in resolve(tree, ctx, flags, sneak):
        d = {**m["display"][ctx], **(pose or {})}
        R = rot("x", d["rotation"][0]) @ rot("y", d["rotation"][1]) @ rot("z", d["rotation"][2])
        for el in m["elements"]:
            for name, uv, p in quads(el):
                q = ((p / 16 - .5) * d["scale"]) @ R.T + np.array(d["translation"]) / 16
                if first:
                    q = q + (.56, -.52, -.72)
                    if (q[:, 2] > -.05).any():
                        q[:, 2] = np.minimum(q[:, 2], -.05)
                    f = H / 2 / math.tan(math.radians(35))
                    s = np.stack([W / 2 + q[:, 0] / -q[:, 2] * f, H / 2 - q[:, 1] / -q[:, 2] * f, -q[:, 2]], 1)
                else:
                    s = np.stack([W / 2 + q[:, 0] * W / 2.0, H / 2 - q[:, 1] * W / 2.0, -q[:, 2]], 1)
                tri(img, zb, s, uv, SHADE[name], first)
    out = Image.fromarray(np.clip(img, 0, 255).astype("uint8"))
    if pose:  # an icon: see-through background
        out.putalpha(Image.fromarray(np.where(zb < 1e9, 255, 0).astype("uint8")))
    return out


def tri(img, zb, s, uv, shade, persp):
    H, W = zb.shape
    u0, v0, u1, v1 = [k * 4 for k in uv]
    t = np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float)
    for idx in ((0, 1, 2), (0, 2, 3)):
        a, b, c = s[list(idx)]
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(W - 1, int(max(a[0], b[0], c[0])) + 1)
        y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(H - 1, int(max(a[1], b[1], c[1])) + 1)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if x1 < x0 or y1 < y0 or abs(den) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        l0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den
        l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den
        l2 = 1 - l0 - l1
        z = 1 / (l0 / a[2] + l1 / b[2] + l2 / c[2]) if persp else l0 * a[2] + l1 * b[2] + l2 * c[2]
        ok = (l0 >= 0) & (l1 >= 0) & (l2 >= 0) & (z < zb[y0:y1 + 1, x0:x1 + 1] - 1e-6)
        T = [t[i] / (s[i][2] if persp else 1) for i in idx]
        w = z if persp else 1
        U = (l0 * T[0][0] + l1 * T[1][0] + l2 * T[2][0]) * w
        V = (l0 * T[0][1] + l1 * T[1][1] + l2 * T[2][1]) * w
        col = TEX[np.clip(V, min(v0, v1), max(v0, v1) - .01).astype(int), np.clip(U, min(u0, u1), max(u0, u1) - .01).astype(int)] * shade
        img[y0:y1 + 1, x0:x1 + 1][ok] = col[ok]
        zb[y0:y1 + 1, x0:x1 + 1][ok] = z[ok]


def main(out):
    guns = ["kestrel", "hornet", "vanguard", "badger", "longreach", "mammoth"]
    full = {"kestrel": (1, 0, 1, 0)}
    cols = [("side", lambda g: draw(g, "fixed")), ("fitted", lambda g: draw(g, "gui", full.get(g, (0, 1, 1, 1)))),
            ("hip", lambda g: draw(g, "firstperson_righthand", first=True)),
            ("aim", lambda g: draw(g, "firstperson_righthand", sneak=True, first=True)),
            ("aim, red dot", lambda g: draw(g, "firstperson_righthand", (1, 0, 0, 0), True, first=True)),
            ("aim, scope", lambda g: draw(g, "firstperson_righthand", (0, 1, 0, 0), True, first=True))]
    sheet = Image.new("RGB", (480 * len(cols), 300 * len(guns)))
    for r, g in enumerate(guns):
        for c, (label, f) in enumerate(cols):
            im = f(g)
            ImageDraw.Draw(im).text((6, 4), f"{g}: {label}", fill=(0, 0, 0))
            sheet.paste(im, (c * 480, r * 300))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
