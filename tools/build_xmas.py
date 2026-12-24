"""Writes every generated file for the Christmas items: recipes, loot tables, 3D models, textures, and the
functions that place each decoration. The rest of the behaviour is hand-written in function/xmas/.

Run: uv run --with pillow python3 tools/build_xmas.py
(then tools/build_bedrock.py for Bedrock players, and tools/preview_xmas.py to look at the models)
"""
import json
import math
import shutil
from pathlib import Path

import xmas_models as M

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/mobnet"
PACK = ROOT / "resourcepack/assets/mobnet"
STICK, KEY, SLAB = "minecraft:carrot_on_a_stick", "minecraft:trial_key", "minecraft:petrified_oak_slab"
# An invisible block marks what stands in a spot. Java draws nothing for it; Geyser shows Bedrock players a
# 3D block instead, chosen by this light level (see tools/build_bedrock.py). Wall pieces use 4: one per side.
LEVEL = {"stocking": 0, "wreath": 4, "trunk": 8, "candy_cane_post": 9, "snow_globe": 10, "nutcracker": 11, "lights": 12,
         "star": 13, "leaves": 14, "leaves_lit": 15}
PRESENT_BLOCK = "minecraft:structure_void"

# decorations: name, lore, click box (width, height), recipe pattern, makes
DECOR = {
    "tree": ("Christmas Tree", ["Needs 7 blocks of height and 5 of width", "Click it with a star to change the top", "Take it down with shears"], None, [" N ", "SSS", "RLR"], 1),
    "wreath": ("Christmas Wreath", ["Hangs on a wall"], (.9, .95), [" V ", "VDV", " V "], 1),
    "stocking": ("Christmas Stocking", ["Hangs on a wall"], (.7, .95), ["W ", "K ", "KK"], 1),
    "candy_cane_post": ("Candy Cane Post", ["Gives light"], (.8, 1.6), ["UD", "U ", "T "], 2),
    "snow_globe": ("Snow Globe", ["Right-click to shake it"], (.8, .95), [" G ", "GBG", "PPP"], 1),
    "nutcracker": ("Nutcracker", ["Right-click to crack a nut"], (.8, 1.85), [" D ", "PTP", "P P"], 1),
    "present": ("Present", ["Right-click it with items to put them in", "Sneak + right-click: choose who it is for", "Only they can open it"], (.8, .75), ["QYQ", "QDQ"], 2),
    "lights": ("String Lights", ["Right-click two spots", "up to 16 blocks apart"], None, ["YYY", "FRF"], 2),
}
STAR_DYE = {"gold": None, "silver": "white_dye", "red": "red_dye", "blue": "blue_dye", "pink": "pink_dye"}
RECIPE_KEY = {"N": "gold_ingot", "S": "spruce_sapling", "R": "redstone", "L": "spruce_log", "V": "#leaves", "D": "red_dye", "W": "white_wool",
              "K": "red_wool", "U": "sugar", "T": "torch", "G": "glass", "B": "snow_block", "P": "#planks", "Q": "paper", "Y": "string",
              "F": "glowstone_dust", "n": "gold_nugget", "C": "cocoa_beans", "H": "wheat", "I": "stick", "E": "leather", "J": "red_harness"}
WALL = ("wreath", "stocking")
# food: name, lore, hunger, saturation, seconds, drink?, effects (id, seconds, level - 1), ingredients, makes
FOOD = {
    "hot_cocoa": ("Hot Cocoa", ["Warms you up: Speed and a little healing"], 5, 6, 1.6, True, [("speed", 60, 0), ("regeneration", 6, 0)],
                  ["milk_bucket", "cocoa_beans", "cocoa_beans", "sugar"], 2),
    "eggnog": ("Eggnog", ["Two extra hearts for two minutes"], 5, 6, 1.6, True, [("absorption", 120, 0)], ["milk_bucket", "#eggs", "sugar"], 2),
    "gingerbread_man": ("Gingerbread Man", ["Run, run, as fast as you can"], 5, 5, 1.2, False, [("speed", 10, 1)], ["wheat", "wheat", "sugar", "cocoa_beans"], 4),
    "candy_cane": ("Candy Cane", ["A quick snack"], 2, 1, .6, False, [], ["sugar", "sugar", "red_dye"], 3),
}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2) + "\n")


def item_id(name):
    return "#minecraft:" + name[1:] if name.startswith("#") else "minecraft:" + name


def components(name, model, data, text, **extra):
    return {"minecraft:item_name": name, "minecraft:item_model": f"mobnet:xmas/{model}", "minecraft:custom_data": {"mobnet": data},
            "minecraft:lore": [{"text": t, "color": "gray", "italic": False} for t in text], **extra}


ITEMS = {}  # name: (item id, components, count, recipe without its result)


def shaped(pattern):
    used = sorted(set("".join(pattern)) - {" "})
    return {"type": "minecraft:crafting_shaped", "category": "misc", "pattern": pattern, "key": {k: item_id(RECIPE_KEY[k]) for k in used}}


def shapeless(ingredients):
    return {"type": "minecraft:crafting_shapeless", "category": "misc", "ingredients": [item_id(i) for i in ingredients]}


def define_items():
    # the same base as the Mob Net, as its right-clicks can be seen; without its fishing-rod durability
    placeable = {"!minecraft:max_damage": {}, "!minecraft:damage": {}, "minecraft:max_stack_size": 64}
    for did, (name, text, _, pattern, n) in DECOR.items():
        ITEMS[did] = (STICK, components(name, did, {"xmas": {"id": did}}, text, **placeable), n, shaped(pattern))
    for colour, dye in STAR_DYE.items():
        RECIPE_KEY["d"] = dye
        ITEMS[f"star_{colour}"] = (STICK, components(f"{colour.capitalize()} Star", f"star_{colour}", {"xmas": {"id": f"star_{colour}", "star": colour}},
                                                    ["Tops a tree, or stands by itself"], **placeable), 1, shaped(["dn ", "nFn", " n "] if dye else [" n ", "nFn", " n "]))
    ITEMS["antlers"] = (STICK, components("Reindeer Antlers", "antlers", {"xmas": {"id": "antlers"}},
                                          ["Right-click your dog or cat", "Shears take them off"], **placeable), 1, shaped(["I I", "IEI"]))
    ITEMS["santa_hat"] = (KEY, components("Santa Hat", "santa_hat", {"treat": "santa_hat"}, ["Ho ho ho!"], **{
        "minecraft:max_stack_size": 1, "minecraft:equippable": {"slot": "head", "equip_sound": "minecraft:item.armor.equip_leather", "swappable": True}}),
        1, shaped(["KKK", "W W"]))
    for fid, (name, text, hunger, sat, sec, drink, effects, ingredients, n) in FOOD.items():
        eat = {"consume_seconds": sec, "animation": "drink" if drink else "eat", "has_consume_particles": not drink,
               "sound": "minecraft:entity.generic.drink" if drink else "minecraft:entity.generic.eat"}
        if effects:
            eat["on_consume_effects"] = [{"type": "minecraft:apply_effects", "effects": [
                {"id": f"minecraft:{e}", "duration": s * 20, "amplifier": a, "show_icon": True} for e, s, a in effects]}]
        ITEMS[fid] = (KEY, components(name, fid, {"treat": fid}, text, **{
            "minecraft:max_stack_size": 16, "minecraft:food": {"nutrition": hunger, "saturation": sat, "can_always_eat": True},
            "minecraft:consumable": eat}), n, shapeless(ingredients))
    ITEMS["ornament"] = ("minecraft:snowball", components("Throwable Ornament", "ornament", {"ornament": True}, ["Throw it: bursts into sparkles", "Hurts nobody"]),
                         8, shapeless(["glass_pane", "red_dye", "gold_nugget"]))
    ITEMS["gingerbread"] = (SLAB, components("Gingerbread Block", "gingerbread", {"treat": "gingerbread"}, ["Mine it with a pickaxe"],
                                             **{"minecraft:block_state": {"type": "double"}}), 8, shaped(["CHC", "HUH", "CHC"]))
    ITEMS["gingerbread_slab"] = (SLAB, components("Gingerbread Slab", "gingerbread_slab", {"treat": "gingerbread_slab"}, ["Mine it with a pickaxe"]),
                                 8, shaped(["HUH", "CHC"]))
    harness = components("Sleigh Harness", "sleigh_harness", {"sleigh": True}, ["For a happy ghast, red nose included", "Jingles as it flies"])
    harness["minecraft:rarity"] = "uncommon"
    harness["minecraft:equippable"] = {"slot": "body", "allowed_entities": "#minecraft:can_equip_harness", "asset_id": "mobnet:xmas/sleigh",
                                       "equip_on_interact": True, "can_be_sheared": True, "equip_sound": "minecraft:entity.happy_ghast.equip",
                                       "shearing_sound": "minecraft:entity.happy_ghast.unequip"}
    ITEMS["sleigh_harness"] = ("minecraft:red_harness", harness, 1, shaped([" N ", "NJN", " N "]))


def recipes():
    for d in ("recipe/xmas", "loot_table/xmas"):
        shutil.rmtree(DATA / d, ignore_errors=True)
    give = ["# Generated by tools/build_xmas.py: one of every Christmas item, for operators"]
    for name, (base, comps, count, recipe) in ITEMS.items():
        write(DATA / f"recipe/xmas/{name}.json", {**recipe, "result": {"id": base, "count": count, "components": comps}})
        write(DATA / f"loot_table/xmas/{name}.json", {"type": "minecraft:generic", "pools": [{"rolls": 1, "entries": [drop(name)]}]})
        give.append(f"loot give @s loot mobnet:xmas/{name}")
    write(DATA / "function/xmas/give_all.mcfunction", "\n".join(give) + "\n")
    write(DATA / "advancement/unlock_xmas.json", {"criteria": {"now": {"trigger": "minecraft:tick"}},
                                                  "rewards": {"recipes": [f"mobnet:xmas/{n}" for n in ITEMS]}})
    # gingerbread is really the petrified oak slab, which nobody can get in survival
    whole = {"type": "minecraft:match_block", "blocks": SLAB, "state": {"type": "double"}}
    write(ROOT / "data/minecraft/loot_table/blocks/petrified_oak_slab.json", {"type": "minecraft:block", "pools": [
        {"rolls": 1, "entries": [{"type": "minecraft:alternatives", "children": [{**drop("gingerbread"), "condition": whole}, drop("gingerbread_slab")]}]}]})


def drop(name):
    base, comps, _, _ = ITEMS[name]
    return {"type": "minecraft:item", "name": base, "modifier": [{"type": "minecraft:set_components", "components": comps}]}


# ------------------------------------------------------------------ placing
def display(model, y, extra="", tags=(), scale=1.0, up=0.0):
    t = ",".join(f'"{x}"' for x in ("mobnet.xmas", "mobnet.xnew", *tags))
    return (f'summon item_display ~ ~{y:g} ~ {{Tags:[{t}],item:{{id:"{KEY}",components:{{"minecraft:item_model":"mobnet:xmas/{model}"}}}},'
            f"transformation:{{translation:[0f,{up:g}f,0f],left_rotation:[0f,0f,0f,1f],scale:[{scale:g}f,{scale:g}f,{scale:g}f],right_rotation:[0f,0f,0f,1f]}}{extra}}}")


def clickbox(kind, w, h):
    return f'summon interaction ~ ~ ~ {{Tags:["mobnet.xmas","mobnet.xnew"],width:{w:g}f,height:{h:g}f,response:true,data:{{xmas:"{kind}"}}}}'


def tree_cells():
    """What Bedrock players see: (x, y, z, light level), 7 blocks tall like the Java model."""
    cells = [(0, 0, 0, LEVEL["trunk"])]
    for y, r in ((1, 2.3), (2, 2.05), (3, 1.5), (4, 1.0), (5, 0)):
        for x in range(-2, 3):
            for z in range(-2, 3):
                if math.hypot(x, z) <= r:
                    cells.append((x, y, z, LEVEL["leaves_lit" if (x * 3 + z * 5 + y) % 3 == 0 else "leaves"]))
    return cells + [(0, 6, 0, LEVEL["star"])]


def placing():
    out = DATA / "function/xmas/put"
    shutil.rmtree(out, ignore_errors=True)
    head = "# Generated by tools/build_xmas.py. At the middle of the floor of the chosen block; #face is where the player looks\n"
    light = lambda n: f"setblock ~ ~ ~ minecraft:light[level={n}]"
    for did, (_, _, size, _, _) in DECOR.items():
        if did in ("tree", "lights"):
            continue
        lines = []
        if did in WALL:
            for face, (x, z) in enumerate(((0, .3), (-.3, 0), (0, -.3), (.3, 0))):
                lines.append(f"execute if score #face mobnet.xid matches {face} positioned ~{x:g} ~ ~{z:g} run " + clickbox(did, *size))
                lines.append(f"execute if score #face mobnet.xid matches {face} run " + light(LEVEL[did] + face))
        else:
            lines.append(clickbox(did, *size))
            lines.append(f"setblock ~ ~ ~ {PRESENT_BLOCK}" if did == "present" else light(LEVEL[did]))
        lines.append(display(did, .5, tags=("mobnet.xroot",)))
        if did == "present":
            lines.append("function mobnet:xmas/present/new")
        write(out / f"{did}.mcfunction", head + "\n".join(lines) + "\n")
    for colour in STAR_DYE:
        write(out / f"star_{colour}.mcfunction", head + "\n".join([clickbox(f"star_{colour}", .8, .95), light(LEVEL["star"]),
                                                                 display(f"star_{colour}", .5, tags=("mobnet.xroot",))]) + "\n")
    s = M.TREE_SCALE
    cells = tree_cells()
    write(out / "tree.mcfunction", head + "\n".join([
        "execute unless function mobnet:xmas/tree/room run return run function mobnet:xmas/tree/no_room",
        clickbox("tree", 1, 1), clickbox("tree", 3.2, 5).replace("~ ~ ~", "~ ~1 ~", 1),
        display("tree_lower", .5, tags=("mobnet.xroot", "mobnet.xtree"), scale=s, up=2),
        display("tree_upper", .5, scale=s, up=5),
        display("star_gold", .5, tags=("mobnet.xstar",), scale=1.3, up=5.875),
        *[f"setblock ~{x} ~{y} ~{z} minecraft:light[level={n}]" for x, y, z, n in cells]]) + "\n")
    write(DATA / "function/xmas/tree/room.mcfunction", "# Generated by tools/build_xmas.py: is there room for a tree here?\n" + "\n".join(
        f"execute unless block ~{x} ~{y} ~{z} #mobnet:xmas_space run return fail" for x, y, z, _ in cells) + "\nreturn 1\n")
    write(DATA / "function/xmas/tree/clear.mcfunction", "# Generated by tools/build_xmas.py: at the tree's foot\n" + "\n".join(
        f"execute if block ~{x} ~{y} ~{z} minecraft:light run setblock ~{x} ~{y} ~{z} minecraft:air" for x, y, z, _ in cells) + "\n")


# ------------------------------------------------------------------ resource pack
GUI = {"rotation": [22, -28, 0], "translation": [0, 0, 0], "scale": [.62] * 3}
HELD = {
    "firstperson_righthand": {"rotation": [0, -25, 0], "translation": [0, 3, 0], "scale": [.45] * 3},
    "firstperson_lefthand": {"rotation": [0, -25, 0], "translation": [0, 3, 0], "scale": [.45] * 3},
    "thirdperson_righthand": {"rotation": [60, 0, 0], "translation": [0, 3, 1], "scale": [.42] * 3},
    "thirdperson_lefthand": {"rotation": [60, 0, 0], "translation": [0, 3, 1], "scale": [.42] * 3},
    "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [.45] * 3},
    "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [.8] * 3},
    "on_shelf": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [.8] * 3},
    "head": {"rotation": [0, 180, 0], "translation": [0, 14, 0], "scale": [.8] * 3},
}


def pose(elements):
    """Fits and centres the inventory picture, whatever the model's size."""
    import numpy as np
    from preview_xmas import corners, turn
    R = turn(GUI["rotation"][0], 0, 0) @ turn(0, GUI["rotation"][1], 0)
    p = np.concatenate([(q - 8) @ R.T for e in elements for _, _, q in corners(e)])
    lo, hi = p.min(0), p.max(0)
    k = min(1.4, 15 / max(hi[0] - lo[0], hi[1] - lo[1]))
    c = (lo + hi) / 2 * k
    small = min(1, 16 / (hi[1] - lo[1]))  # tall things are held smaller
    held = {n: {**d, "scale": [round(v * small, 3) for v in d["scale"]]} for n, d in HELD.items()}
    return {**held, "gui": {"rotation": GUI["rotation"], "translation": [round(-c[0], 3), round(-c[1], 3), 0], "scale": [round(k, 3)] * 3}}


def models():
    for d in ("items/xmas", "models/xmas", "textures/item/xmas", "textures/block/xmas", "equipment/xmas"):
        shutil.rmtree(PACK / d, ignore_errors=True)
    (PACK / "textures/item/xmas").mkdir(parents=True)
    (PACK / "textures/block/xmas").mkdir(parents=True)
    M.texture().save(PACK / "textures/item/xmas/parts.png")

    def model(name, elements, item=True, show=None):
        for e in elements:
            assert all(-16 <= v <= 32 for v in e["from"] + e["to"]), (name, e)
        write(PACK / f"models/xmas/{name}.json", {"textures": {"p": "mobnet:item/xmas/parts", "particle": "mobnet:item/xmas/parts"},
                                                   "elements": elements, **({"display": {**pose(elements), **(show or {})}} if item else {})})
        write(PACK / f"items/xmas/{name}.json", {"model": {"type": "minecraft:model", "model": f"mobnet:xmas/{name}"}})

    lower, upper = M.tree_parts()
    model("tree_lower", lower, item=False)
    model("tree_upper", upper, item=False)
    model("tree", M.tree_item())
    for name in ("wreath", "stocking", "candy_cane_post", "snow_globe", "nutcracker", "hot_cocoa", "eggnog", "gingerbread_man", "candy_cane", "ornament", "antlers"):
        model(name, getattr(M, name)())
    model("santa_hat", M.santa_hat(), show={"head": {"rotation": [0, 0, 0], "translation": [0, 0, 0], "scale": [1, 1, 1]}})
    model("present", M.present())
    model("present_green", M.present("wrapgreen", "red"), item=False)
    model("present_blue", M.present("wrapblue", "silver"), item=False)
    model("lights", M.lights_item())
    model("lights_segment", M.lights_segment(), item=False)
    model("lights_hook", M.lights_hook(), item=False)
    for colour, mat in M.STARS.items():
        model(f"star_{colour}", M.star(8, 7.6, 8, 7.6, mat, 3.2))

    # gingerbread: real blocks, so ordinary block models
    for name, img in M.gingerbread_faces().items():
        img.save(PACK / f"textures/block/xmas/{name}.png")
    tex = {k: f"mobnet:block/xmas/gingerbread_{k}" for k in ("bottom", "side", "top")}
    for name, parent in (("gingerbread", "cube_bottom_top"), ("gingerbread_slab", "slab"), ("gingerbread_slab_top", "slab_top")):
        write(PACK / f"models/block/xmas/{name}.json", {"parent": f"minecraft:block/{parent}", "textures": tex})
    write(ROOT / "resourcepack/assets/minecraft/blockstates/petrified_oak_slab.json", {"variants": {
        "type=bottom": {"model": "mobnet:block/xmas/gingerbread_slab"}, "type=top": {"model": "mobnet:block/xmas/gingerbread_slab_top"},
        "type=double": {"model": "mobnet:block/xmas/gingerbread"}}})
    for name in ("gingerbread", "gingerbread_slab"):
        write(PACK / f"items/xmas/{name}.json", {"model": {"type": "minecraft:model", "model": f"mobnet:block/xmas/{name}"}})
    sleigh()


def sleigh():
    """Gold trim, bells and a red nose, drawn over the red harness. The sheet is laid out as in
    tools/build_harness_armor.py: sides at x 0 and 64, face at 32, back at 96 (all y 32-64), top at 32, 0."""
    from PIL import Image
    img = Image.new("RGBA", (128, 128))
    gold, dark, light = (240, 190, 60, 255), (176, 122, 30, 255), (255, 236, 150, 255)
    fur, furd = (246, 246, 250, 255), (214, 218, 230, 255)
    for left in (0, 64, 96):
        for x in range(left, left + 32):
            for y in (52, 53, 54):
                img.putpixel((x, y), furd if (x * 3 + y) % 4 == 0 or y == 54 else fur)
            img.putpixel((x, 48), gold if x % 4 else light)
        for bx in range(left + 3, left + 32, 7):  # bells
            for y, row in enumerate((" ## ", "#+##", "####", "#..#", " ## ")):
                for x, ch in enumerate(row):
                    if ch != " ":
                        img.putpixel((min(left + 31, bx + x - 1), 55 + y), {"#": gold, "+": light, ".": dark}[ch])
    for y, row in enumerate(("  ####  ", " #++### ", "#+w+####", "#++#####", "########", "#######-", " ####-- ", "  ----  ")):  # the nose, between eyes and mouth
        for x, ch in enumerate(row):
            if ch != " ":
                img.putpixel((44 + x, 46 + y), {"#": (226, 30, 38, 255), "+": (255, 104, 98, 255), "w": (255, 236, 230, 255), "-": (160, 14, 28, 255)}[ch])
    path = PACK / "textures/entity/equipment/happy_ghast_body/xmas_sleigh.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    write(PACK / "equipment/xmas/sleigh.json", {"layers": {"happy_ghast_body": [{"texture": "minecraft:red_harness"}, {"texture": "mobnet:xmas_sleigh"}]}})
    badge = Image.new("RGBA", (16, 16))
    for y, row in enumerate(("  ##  ", " #++# ", " #+## ", " #### ", "######", "  --  ")):
        for x, ch in enumerate(row):
            if ch != " ":
                badge.putpixel((9 + x, 9 + y), {"#": gold, "+": light, "-": dark}[ch])
    badge.save(PACK / "textures/item/xmas/sleigh_badge.png")
    write(PACK / "models/xmas/sleigh_harness.json", {"parent": "minecraft:item/generated", "textures": {
        "layer0": "minecraft:item/red_harness", "layer1": "mobnet:item/xmas/sleigh_badge"}})
    write(PACK / "items/xmas/sleigh_harness.json", {"model": {"type": "minecraft:model", "model": "mobnet:xmas/sleigh_harness"}})


if __name__ == "__main__":
    define_items()
    recipes()
    placing()
    models()
    print(f"wrote {len(ITEMS)} Christmas items")
