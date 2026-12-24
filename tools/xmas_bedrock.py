"""The Christmas items for Bedrock players, used by tools/build_bedrock.py.

Items get flat icons drawn from their Java models. Decorations are 3D blocks: on the server each one stands on
an invisible marker block (see LEVEL in tools/build_xmas.py), and Geyser swaps that for the block defined here.
Bedrock has no per-item display models, so all present and star colours look the same once placed.
"""
import io
import json
from pathlib import Path

from PIL import Image

import xmas_models as M
from build_xmas import DECOR, LEVEL, STAR_DYE
from preview_xmas import corners, render

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "resourcepack/assets/mobnet"
TEX = 128


def png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def java(name):
    return json.loads((PACK / f"models/xmas/{name}.json").read_text())["elements"]


def icon(name, size=64):
    img = render(java(name), (22, -28, 0), size * 6)
    img = img.convert("RGBa").resize((size, size), Image.Resampling.BOX).convert("RGBA")
    img.putalpha(img.getchannel("A").point(lambda a: 255 if a > 90 else 0))
    return img


def cubes(elements, k=1.0, lift=0.0):
    """Java model elements as Bedrock cubes: x is mirrored and 0 is the middle of the block. k and lift
    scale them around the middle of the block and then raise that middle to height `lift`."""
    out = []
    for e in elements:
        (x0, y0, z0), (x1, y1, z1) = [[(v - 8) * k for v in p] for p in (e["from"], e["to"])]
        uv = {}
        for side, face in e["faces"].items():
            u0, v0, u1, v1 = [v * TEX / 16 for v in face["uv"]]
            uv[side] = {"uv": [u1, v1], "uv_size": [u0 - u1, v0 - v1]} if side in ("up", "down") else {"uv": [u0, v0], "uv_size": [u1 - u0, v1 - v0]}
        r = lambda v: round(v, 4) + 0
        c = {"origin": [r(-x1), r(y0 + lift), r(z0)], "size": [r(x1 - x0), r(y1 - y0), r(z1 - z0)], "uv": uv}
        if "rotation" in e:
            t = e["rotation"]
            o = [(v - 8) * k for v in t["origin"]]
            c["pivot"] = [r(-o[0]), r(o[1] + lift), r(o[2])]
            c["rotation"] = [r(-t["x"]), r(-t["y"]), r(t["z"])]
        out.append(c)
    return out


def geometry(name, bones):
    return {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.mobnet.{name}", "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 3, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}


def leaves(lit):
    """An opaque 16x16 picture of decorated branches."""
    cx, cy = M.CELL["needle"]
    sheet = Image.open(PACK / "textures/item/xmas/parts.png").convert("RGBA")
    img = sheet.crop((cx * 16, cy * 16, cx * 16 + 16, cy * 16 + 16))
    spots = ((3, 3, "red"), (11, 5, "gold"), (6, 11, "blue")) if not lit else ((2, 2, "bred"), (9, 1, "byellow"), (13, 7, "bgreen"), (4, 8, "bblue"), (9, 12, "bwhite"))
    for x, y, mat in spots:
        c = M.MATS[mat][0]
        for a in range(2 if lit else 3):
            for b in range(2 if lit else 3):
                k = 1.25 if a == b == 0 else .8 if a + b > 2 else 1
                img.putpixel((x + a, y + b), tuple(min(255, round(v * k)) for v in c) + (255,))
    for x in range(16):
        for y in range(2 if x % 5 < 3 else 1):
            img.putpixel((x, y), M.SNOW + (255,))
    return img


def bounds(elements):
    pts = [q for e in elements for _, _, p in corners(e) for q in p]
    return [(min(p[i] for p in pts), max(p[i] for p in pts)) for i in range(3)]


def add(files, textures, items):
    """Puts everything into the pack being built; returns the block mappings."""
    terrain = {}
    files["textures/entity/mobnet/xmas.png"] = files["textures/blocks/mobnet/xmas.png"] = (PACK / "textures/item/xmas/parts.png").read_bytes()
    terrain["mobnet_xmas"] = {"textures": "textures/blocks/mobnet/xmas"}
    for lit in (0, 1):
        files[f"textures/blocks/mobnet/xmas_leaves{lit}.png"] = png(leaves(lit))
        terrain[f"mobnet_xmas_leaves{lit}"] = {"textures": f"textures/blocks/mobnet/xmas_leaves{lit}"}
    for side in ("top", "side", "bottom"):
        files[f"textures/blocks/mobnet/gingerbread_{side}.png"] = (PACK / f"textures/block/xmas/gingerbread_{side}.png").read_bytes()
        terrain[f"mobnet_gingerbread_{side}"] = {"textures": f"textures/blocks/mobnet/gingerbread_{side}"}
    files["textures/terrain_texture.json"] = {"resource_pack_name": "mobnet", "texture_name": "atlas.terrain", "padding": 8, "num_mip_levels": 4, "texture_data": terrain}

    # ---- items
    for path in sorted((ROOT / "data/mobnet/recipe/xmas").glob("*.json")):
        name, result = path.stem, json.loads(path.read_text())["result"]
        comps = result["components"]
        if name == "sleigh_harness":  # already looks right: Bedrock shows the red harness it is made from
            continue
        key = f"mobnet.xmas_{name}"
        if name.startswith("gingerbread") and name != "gingerbread_man":
            img = gingerbread_icon(name.endswith("slab"))
        else:
            img = icon(name)
        files[f"textures/items/mobnet/xmas_{name}.png"] = png(img)
        textures[key] = {"textures": f"textures/items/mobnet/xmas_{name}"}
        use = {k: comps[k] for k in ("minecraft:max_stack_size", "minecraft:food", "minecraft:equippable") if k in comps}
        if "minecraft:equippable" in use:
            use["minecraft:equippable"] = {"slot": "head"}
        if "minecraft:consumable" in comps:
            use["minecraft:consumable"] = {k: comps["minecraft:consumable"][k] for k in ("consume_seconds", "animation")}
        if "!minecraft:max_damage" in comps:
            use["!minecraft:max_damage"] = {}
        items.setdefault(result["id"], []).append({
            "type": "definition", "model": comps["minecraft:item_model"], "bedrock_identifier": f"mobnet:xmas_{name}", "display_name": comps["minecraft:item_name"],
            "bedrock_options": {"icon": key, "display_handheld": False, "creative_category": "items"}, "components": use})

    # the Santa hat on a Bedrock player's head: built like the game's own helmets. The head is 8 units wide with
    # its middle 28 above the ground; worn Java items are drawn at 5/8 size around the same point
    files["models/entity/mobnet_santa_hat.geo.json"] = geometry("santa_hat", [{"name": "head", "pivot": [0, 24, 0], "cubes": cubes(java("santa_hat"), .625, 28)}])
    files["attachables/mobnet_santa_hat.json"] = {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": "mobnet:xmas_santa_hat", "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": "textures/entity/mobnet/xmas", "enchanted": "textures/misc/enchanted_actor_glint"},
        "geometry": {"default": "geometry.mobnet.santa_hat"}, "scripts": {"parent_setup": "variable.helmet_layer_visible = 0.0;"},
        "render_controllers": ["controller.render.armor"]}}}

    # ---- blocks
    def block(name, elements, light, turn=0):
        for lo, hi in bounds(elements):
            assert hi - lo <= 30, (name, "Bedrock blocks stop at 30 units", lo, hi)
        files[f"models/blocks/mobnet_{name}.geo.json"] = geometry(name, [{"name": "all", "pivot": [0, 0, 0], "cubes": cubes(elements, 1, 8)}])
        return {"geometry": f"geometry.mobnet.{name}", "light_emission": light, "light_dampening": 0, "display_name": name.replace("_", " ").title(),
                "material_instances": {"*": {"texture": "mobnet_xmas", "render_method": "alpha_test", "ambient_occlusion": False}},
                **({"transformation": {"rotation": [0, turn, 0]}} if turn else {})}

    def cube(tex, light):
        return {"unit_cube": True, "light_emission": light, "light_dampening": 0,
                "material_instances": {"*": {"texture": tex, "render_method": "opaque", "ambient_occlusion": False}}}

    states = {}
    for name in ("stocking", "wreath"):  # south-facing models; by the way the player looked: south, west, north, east
        for face, turn in enumerate((180, 90, 0, 270)):
            states[LEVEL[name] + face] = block(name, java(name), LEVEL[name] + face, turn)
    for name in ("candy_cane_post", "snow_globe", "nutcracker"):
        states[LEVEL[name]] = block(name, java(name), LEVEL[name])
    states[LEVEL["star"]] = block("star", java("star_gold"), 13)
    trunk = [M.cube(8, 0, 8, 9, 16, 9, "bark"), M.cube(8, 0, 8, 6, 16, 10.5, "bark"), M.cube(8, 0, 8, 10.5, 16, 6, "bark"),
             M.cube(8, 0, 8, 26, 1, 26, "knit"), M.cube(8, 0, 8, 28, .5, 28, "fur")]
    states[LEVEL["trunk"]] = block("tree_trunk", trunk, 8)
    bulbs = java("lights_segment")
    across = [{**e, "rotation": {"x": 0, "y": 90, "z": 0, "origin": [8, 8, 8]}} for e in bulbs]
    states[LEVEL["lights"]] = block("string_lights", bulbs + across, 12)
    states[LEVEL["leaves"]] = cube("mobnet_xmas_leaves0", 14)
    states[LEVEL["leaves_lit"]] = cube("mobnet_xmas_leaves1", 15)
    assert sorted(states) == list(range(16))
    faces = {"up": {"texture": "mobnet_gingerbread_top"}, "down": {"texture": "mobnet_gingerbread_bottom"}, "*": {"texture": "mobnet_gingerbread_side"}}
    whole = {"up": {"uv": [0, 0], "uv_size": [16, 16]}, "down": {"uv": [0, 0], "uv_size": [16, 16]}}
    for half, y in (("bottom", 0), ("top", 8)):
        sides = {s: {"uv": [0, 0 if y else 8], "uv_size": [16, 8]} for s in ("north", "south", "east", "west")}
        g = geometry(f"gingerbread_{half}", [{"name": "all", "pivot": [0, 0, 0], "cubes": [{"origin": [-8, y, -8], "size": [16, 8, 16], "uv": {**whole, **sides}}]}])
        g["minecraft:geometry"][0]["description"].update(texture_width=16, texture_height=16)
        files[f"models/blocks/mobnet_gingerbread_{half}.geo.json"] = g
    ginger = {"double": {"unit_cube": True, "material_instances": faces}, "bottom": {"geometry": "geometry.mobnet.gingerbread_bottom", "material_instances": faces},
              "top": {"geometry": "geometry.mobnet.gingerbread_top", "material_instances": faces}}
    return {
        "minecraft:light": {"name": "mobnet_xmas", "only_override_states": True, "state_overrides": {
            f"level={n},waterlogged=false": s for n, s in sorted(states.items())}},
        "minecraft:structure_void": {"name": "mobnet_present", "only_override_states": True, **block("present", java("present"), 0)},
        "minecraft:petrified_oak_slab": {"name": "mobnet_gingerbread", "only_override_states": True, "state_overrides": {
            f"type={t},waterlogged={w}": s for t, s in ginger.items() for w in ("false", "true")}},
    }


def gingerbread_icon(slab, size=64):
    """A block seen from a corner, like the game's own block icons."""
    sheet = Image.new("RGBA", (128, 128))
    for i, side in enumerate(("side", "top", "bottom")):
        sheet.paste(Image.open(PACK / f"textures/block/xmas/gingerbread_{side}.png").convert("RGBA"), (i * 16, 0))
    import numpy as np
    h = 8 if slab else 16
    uv = lambda i, top=0: [i * 2, top, i * 2 + 2, 2]
    e = {"from": [0, 0, 0], "to": [16, h, 16], "faces": {**{s: {"uv": uv(0, 1 if slab else 0)} for s in ("north", "south", "east", "west")},
                                                          "up": {"uv": uv(1)}, "down": {"uv": uv(2)}}}
    return render([e], (30, 45, 0), size * 4, tex=np.asarray(sheet, float)).resize((size, size), Image.Resampling.BOX)
