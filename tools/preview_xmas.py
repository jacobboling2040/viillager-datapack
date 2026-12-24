"""Draws the Christmas models without the game: to check their look, and for the Bedrock icons.

Run after tools/build_xmas.py: uv run --with pillow --with numpy python3 tools/preview_xmas.py out.png
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PACK = Path(__file__).resolve().parent.parent / "resourcepack/assets/mobnet"
SHADE = {"up": 1, "down": .5, "north": .8, "south": .8, "east": .65, "west": .65}


def turn(rx, ry, rz):
    x, y, z = (math.radians(v) for v in (rx, ry, rz))
    X = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]])
    Y = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]])
    Z = np.array([[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]])
    return Z @ Y @ X  # the order the game uses for a model element: x first


def corners(el):
    (x0, y0, z0), (x1, y1, z1) = el["from"], el["to"]
    f = {"north": [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)], "south": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
         "west": [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)], "east": [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
         "up": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], "down": [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]}
    for name, face in el["faces"].items():
        p = np.array(f[name], float)
        if "rotation" in el:
            r = el["rotation"]
            o = np.array(r["origin"], float)
            p = (p - o) @ turn(r["x"], r["y"], r["z"]).T + o
        yield name, face, p


def render(elements, view=(25, 215, 0), size=512, fit=None, tex=None, bg=None):
    """Orthographic picture, scaled to fit. elements: model elements, already in one space."""
    tex = tex if tex is not None else np.asarray(Image.open(PACK / "textures/item/xmas/parts.png").convert("RGBA"), float)
    R = turn(view[0], 0, 0) @ turn(0, view[1], 0)
    quads = [(n, f, p @ R.T, el.get("light_emission", 0)) for el in elements for n, f, p in corners(el)]
    pts = np.concatenate([q[2] for q in quads])
    lo, hi = pts.min(0), pts.max(0)
    k = fit or (size * .94) / max(hi[0] - lo[0], hi[1] - lo[1])
    mid = (lo + hi) / 2
    img, zb = np.zeros((size, size, 4)), np.full((size, size), -1e9)
    if bg:
        img[:] = (*bg, 255)
    for name, face, p, glow in quads:
        s = np.stack([size / 2 + (p[:, 0] - mid[0]) * k, size / 2 - (p[:, 1] - mid[1]) * k, p[:, 2]], 1)
        u0, v0, u1, v1 = [v * tex.shape[1] / 16 for v in face["uv"]]
        # shade by where the face really points
        nrm = np.cross(p[1] - p[0], p[3] - p[0])
        shade = 1 if glow else .72 + .28 * abs((nrm / (np.linalg.norm(nrm) + 1e-9)) @ (R @ np.array([.2, .9, .4])) )
        o, a, b = s[0], s[1] - s[0], s[3] - s[0]
        den = a[0] * b[1] - a[1] * b[0]
        if abs(den) < 1e-6:
            continue
        x0, x1 = max(0, int(s[:, 0].min())), min(size - 1, int(s[:, 0].max()) + 1)
        y0, y1 = max(0, int(s[:, 1].min())), min(size - 1, int(s[:, 1].max()) + 1)
        if x1 < x0 or y1 < y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5 - o[0], np.arange(y0, y1 + 1) + .5 - o[1])
        u, v = (X * b[1] - Y * b[0]) / den, (Y * a[0] - X * a[1]) / den
        z = o[2] + u * a[2] + v * b[2]
        ok = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1) & (z > zb[y0:y1 + 1, x0:x1 + 1] + 1e-6)
        U = np.clip(u0 + u * (u1 - u0), min(u0, u1), max(u0, u1) - .01).astype(int)
        V = np.clip(v0 + v * (v1 - v0), min(v0, v1), max(v0, v1) - .01).astype(int)
        col = tex[V, U].copy()
        ok &= col[..., 3] > 100
        col[..., :3] *= shade
        img[y0:y1 + 1, x0:x1 + 1][ok] = col[ok]
        zb[y0:y1 + 1, x0:x1 + 1][ok] = z[ok]
    return Image.fromarray(np.clip(img, 0, 255).astype("uint8"), "RGBA")


def load(name):
    return json.loads((PACK / f"models/xmas/{name}.json").read_text())["elements"]


def placed_tree():
    """The tree as it stands in the world: both halves and the star, in model units at full size."""
    from xmas_models import TREE_SCALE, move
    lower, upper = load("tree_lower"), load("tree_upper")
    k = TREE_SCALE
    out = [move(e, -8 * k, 16 * k, -8 * k, k) for e in lower] + [move(e, -8 * k, 16 * k + 48, -8 * k, k) for e in upper]
    return out + [move(e, -8 * 1.3, 102 - 8 * 1.3, -8 * 1.3, 1.3) for e in load("star_gold")]


def main(out):
    names = sorted(p.stem for p in (PACK / "models/xmas").glob("*.json") if not p.stem.startswith("tree_") and p.stem not in ("lights_hook", "sleigh_harness"))
    n, cols = 300, 6
    rows = -(-len(names) // cols)
    sheet = Image.new("RGB", (n * cols + 900, max(n * rows, 900)), (150, 176, 205))
    for i, name in enumerate(names):
        els = load(name) if "elements" in json.loads((PACK / f"models/xmas/{name}.json").read_text()) else []
        if els:
            im = render(els, (22, -28, 0), n)
            sheet.paste(im, (i % cols * n, i // cols * n), im)
        ImageDraw.Draw(sheet).text((i % cols * n + 6, i // cols * n + 4), name, fill=(0, 0, 0))
    im = render(placed_tree(), (12, 20, 0), 900)
    sheet.paste(im, (n * cols, 0), im)
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
