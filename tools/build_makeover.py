"""Writes the Femboy Kit: its recipe, the functions that put the outfit on, and the outfit's model and textures.
Finding who to dress is hand-written in function/makeover/use.mcfunction.

Run: uv run --with pillow --with numpy python3 tools/build_makeover.py [preview.png]
(then tools/build_bedrock.py for Bedrock players). With a file name it also draws the outfit on a player.
"""
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/mobnet"
PACK = ROOT / "resourcepack/assets/mobnet"
KEY = "minecraft:trial_key"
PALETTE = {"p": (247, 168, 200), "P": (226, 124, 168), "d": (178, 78, 126), "w": (252, 246, 249), "W": (222, 208, 219),
           "k": (62, 50, 66), "K": (42, 34, 48), "r": (240, 92, 140), "y": (250, 208, 96)}
# worn pieces: slot, name, lore
PIECES = {"cat_ears": ("head", "Cat Ears", "Nya~"), "hoodie": ("chest", "Cozy Pink Hoodie", "Two sizes too big"),
          "skirt": ("legs", "Skirt and Thigh Highs", "Goes spinny")}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(obj if isinstance(obj, str) else json.dumps(obj, indent=2) + "\n")


def components(name, label, lore, data, **extra):
    return {"minecraft:item_name": label, "minecraft:item_model": f"mobnet:makeover/{name}", "minecraft:custom_data": {"mobnet": data},
            "minecraft:lore": [{"text": t, "color": "gray", "italic": False} for t in lore],
            **{f"minecraft:{k}": v for k, v in extra.items()}}


def piece(name):
    """The components of one piece of the outfit."""
    slot, label, lore = PIECES[name]
    worn = {"slot": slot, "equip_sound": "minecraft:item.armor.equip_leather", "swappable": True}
    if slot != "head":  # what is on the head is drawn from its item model instead
        worn["asset_id"] = "mobnet:makeover/femboy"
    return components(name, label, [lore], {"femboy": True}, max_stack_size=1, equippable=worn)


# ------------------------------------------------------------------ textures
def picture(rows):
    img = Image.new("RGBA", (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        assert len(row) == len(rows[0]), (y, row)
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), PALETTE[ch] + (255,))
    return img


def fill(img, x, y, w, rows):
    """Rows of colours, each repeated across a width of w pixels."""
    for j, row in enumerate(rows):
        for i in range(w):
            ch = row[i % len(row)]
            if ch != ".":
                img.putpixel((x + i, y + j), PALETTE[ch] + (255,))


def hoodie():
    """Worn on the body and arms. Player texture layout: body sides start at 16,20 and arms at 40,20."""
    img = Image.new("RGBA", (64, 32))
    fill(img, 20, 16, 8, ["PPPPPPPP", "PPddddPP", "PPddddPP", "PPPPPPPP"])
    sides = ["p"] * 8 + ["P", "w"]
    fill(img, 16, 20, 24, sides)
    front = ["PPdddPPP", "pPwPPwPp", "ppwppwpp", "pprpprpp", "prrrrrrp", "pprrrrpp", "ppprrppp", "pppppppp"]
    img.paste(picture(front), (20, 20))
    hood = ["PPPPPPPP", "PddddddP", "PddddddP", "pPddddPp", "ppPPPPpp"]
    img.paste(picture(hood), (32, 20))
    fill(img, 44, 16, 4, ["PppP"] * 4)
    fill(img, 48, 16, 4, ["PPPP"] * 4)
    # long sleeves with two white stripes and a cuff
    fill(img, 40, 20, 16, ["p", "p", "p", "w", "p", "w", "p", "p", "p", "p", "P", "w"])
    return img


def skirt():
    """Worn on the hips and legs: body sides at 16,20 and legs at 0,20. Pleats, then a gap, then striped socks."""
    img = Image.new("RGBA", (64, 32))
    fill(img, 16, 27, 24, ["K", "kkkK", "kkkK", "kkkK", "kkkK"])
    fill(img, 4, 16, 4, ["kkkk"] * 4)
    fill(img, 0, 20, 16, ["kkkK", "kkkK", "kkkK", "w", "."])
    fill(img, 0, 25, 16, ["P", "w", "p", "w", "p", "w", "W"])
    fill(img, 8, 16, 4, ["WWWW"] * 4)
    return img


ICONS = {
    "kit": ["................", "................", "....rr...rr.....", "...rrrr.rrrr....", "....rrrdrrr.....", ".....rrdrr......",
            "..PPPPPrPPPPPP..", "..PppppwppppPP..", "..PppppwppppPP..", "..dddddWdddddd..", "..PpprrwrrppPP..", "..PpprrrrrppPP..",
            "..PppprrrpppPP..", "..PppppwppppPP..", "..PPPPPWPPPPPP..", "................"],
    "hoodie": ["................", ".....PPPPPP.....", "....PddddddP....", "...PPPddddPPP...", "..ppppwPPwpppp..", ".pppppwppwppppp.",
               ".wwwpprpprppwww.", ".pppprrrrrrpppp.", ".wwwpprrrrppwww.", ".ppP.pprrpp.Ppp.", ".ppP.pppppp.Ppp.", ".ppP.pppppp.Ppp.",
               ".PPP.pppppp.PPP.", ".www.PPPPPP.www.", ".....wwwwww.....", "................"],
    "skirt": ["................", "....KKKKKKKK....", "....kkKkkKkk....", "...kkkKkkKkkk...", "...kkKkkkkKkk...", "..kkkKkkkkKkkk..",
              "..wwwwwwwwwwww..", "................", "...PPPP..PPPP...", "...wwww..wwww...", "...pppp..pppp...", "...wwww..wwww...",
              "...pppp..pppp...", "...wwww..wwww...", "...WWWW..WWWW...", "................"],
}


# ------------------------------------------------------------------ cat ears
SWATCH = {c: (i % 4 * 4, i // 4 * 4) for i, c in enumerate(PALETTE)}


def swatches():
    img = Image.new("RGBA", (16, 16))
    for ch, (x, y) in SWATCH.items():
        for i in range(4):
            for j in range(4):
                k = 1.04 if (i + j) % 3 == 0 else .97
                img.putpixel((x + i, y + j), tuple(min(255, round(v * k)) for v in PALETTE[ch]) + (255,))
    return img


def cat_ears():
    """A headband. The head fills 1.6 to 14.4 on every side, and its face is on the north side."""
    def box(x0, y0, z0, x1, y1, z1, ch, tilt=0, at=None):
        u, v = SWATCH[ch]
        e = {"from": [x0, y0, z0], "to": [x1, y1, z1],
             "faces": {s: {"uv": [u, v, u + 4, v + 4], "texture": "#p"} for s in ("north", "south", "east", "west", "up", "down")}}
        if tilt:
            e["rotation"] = {"x": 0, "y": 0, "z": tilt, "origin": at}
        return e

    out = [box(1, 14.4, 7, 15, 15.2, 9, "k"), box(.8, 7, 7.1, 1.6, 15, 8.9, "k"), box(14.4, 7, 7.1, 15.2, 15, 8.9, "k")]
    for s in (-1, 1):
        x, at = 8 + s * 4.4, [8 + s * 4.4, 14.8, 8]
        for i, half in enumerate((2.7, 2.2, 1.6, 1, .45)):
            y = 14.8 + i * 1.15
            out.append(box(x - half, y, 7.2, x + half, y + 1.15, 9, "k", -s * 12, at))
            if half > .9:
                out.append(box(x - half + .7, y, 6.9, x + half - .7, y + 1.15, 7.2, "p", -s * 12, at))
    # a bow at the foot of one ear
    out += [box(9.6, 14.2, 6, 11.4, 16.2, 6.9, "r"), box(12.4, 14.2, 6, 14.2, 16.2, 6.9, "r"), box(11.4, 14.7, 5.8, 12.4, 15.7, 6.9, "d")]
    return out


# ------------------------------------------------------------------ functions
def wear(name):
    slot = PIECES[name][0]
    comps = ",".join(f"{k}={json.dumps(v)}" for k, v in piece(name).items())
    return f"""# Generated by tools/build_makeover.py: as the player being dressed. What they wore moves into their inventory;
# with no room for it, or with Curse of Binding on it, it stays on.
execute if items entity @s armor.{slot} *[minecraft:custom_data~{{mobnet:{{femboy:true}}}}] run return fail
execute if items entity @s armor.{slot} *[minecraft:enchantments~[{{enchantments:"minecraft:binding_curse"}}]] run return fail
execute if items entity @s armor.{slot} * unless function mobnet:makeover/stash/{slot} run return fail
item replace entity @s armor.{slot} with {KEY}[{comps}]
scoreboard players add #put mobnet.tmp 1
"""


def stash(slot):
    lines = [f"execute unless items entity @s container.{n} * run return run item replace entity @s container.{n} from entity @s armor.{slot}"
             for n in (*range(9, 36), *range(9))]
    return "# Generated by tools/build_makeover.py: copies what is worn into the first free inventory slot, hotbar last\n" + "\n".join(lines) + "\nreturn fail\n"


def preview(out):
    """The outfit on the default player, front and back, without the game."""
    import io
    import zipfile

    import numpy as np

    from preview_xmas import render
    jar = zipfile.ZipFile(Path.home() / ".minecraft/versions/26.3/26.3.jar")
    atlas = Image.new("RGBA", (128, 128))
    atlas.paste(Image.open(io.BytesIO(jar.read("assets/minecraft/textures/entity/player/wide/steve.png"))).convert("RGBA"), (0, 0))
    atlas.paste(hoodie(), (64, 0))
    atlas.paste(skirt(), (64, 32))
    atlas.paste(swatches(), (0, 64))

    def limb(x, y, z, w, h, d, u, v, grow=0.0):
        """A box of the player model; x, y, z is its low corner, and the face looks north."""
        spots = {"west": (u + d + w, v + d, d, h), "north": (u + d, v + d, w, h), "east": (u, v + d, d, h), "south": (u + d * 2 + w, v + d, w, h),
                 "up": (u + d, v, w, d), "down": (u + d + w, v, w, d)}
        return {"from": [x - grow, y - grow, z - grow], "to": [x + w + grow, y + h + grow, z + d + grow],
                "faces": {s: {"uv": [a / 8, b / 8, (a + c) / 8, (b + e) / 8]} for s, (a, b, c, e) in spots.items()}}

    els = [limb(-4, 24, -4, 8, 8, 8, 0, 0), limb(-4, 12, -2, 8, 12, 4, 16, 16), limb(4, 12, -2, 4, 12, 4, 40, 16), limb(-8, 12, -2, 4, 12, 4, 40, 16),
           limb(0, 0, -2, 4, 12, 4, 0, 16), limb(-4, 0, -2, 4, 12, 4, 0, 16),
           limb(-4, 12, -2, 8, 12, 4, 80, 16, 1), limb(4, 12, -2, 4, 12, 4, 104, 16, 1), limb(-8, 12, -2, 4, 12, 4, 104, 16, 1),
           limb(-4, 12, -2, 8, 12, 4, 80, 48, .5), limb(0, 0, -2, 4, 12, 4, 64, 48, .5), limb(-4, 0, -2, 4, 12, 4, 64, 48, .5)]
    for e in cat_ears():
        put = lambda p: [(p[0] - 8) * .625, (p[1] - 8) * .625 + 28, (p[2] - 8) * .625]
        e = {**e, "from": put(e["from"]), "to": put(e["to"]),
             "faces": {s: {"uv": [f["uv"][0] / 8, 8 + f["uv"][1] / 8, f["uv"][2] / 8, 8 + f["uv"][3] / 8]} for s, f in e["faces"].items()}}
        if "rotation" in e:
            e["rotation"] = {**e["rotation"], "origin": put(e["rotation"]["origin"])}
        els.append(e)
    sheet = Image.new("RGB", (1400, 760), (150, 176, 205))
    for i, turn in enumerate((205, 25)):
        im = render(els, (12, turn, 0), 700, tex=np.asarray(atlas, float))
        sheet.paste(im, (i * 480, 30), im)
    for i, name in enumerate(ICONS):
        im = picture(ICONS[name]).resize((224, 224), Image.Resampling.NEAREST)
        sheet.paste(im, (1130, 20 + i * 244), im)
    sheet.save(out)


def main():
    kit = components("kit", "Femboy Kit", ["Right-click a friend to dress them up", "Sneak + right-click: dress yourself"], {"makeover": True})
    write(DATA / "recipe/femboy_kit.json", {
        "type": "minecraft:crafting_shaped", "category": "misc", "pattern": ["SDS", "WWW", "WBW"],
        "key": {"S": "minecraft:string", "D": "minecraft:pink_dye", "W": "minecraft:pink_wool", "B": "minecraft:black_wool"},
        "result": {"id": "minecraft:carrot_on_a_stick", "count": 1,
                   "components": {**kit, "!minecraft:max_damage": {}, "!minecraft:damage": {}, "minecraft:max_stack_size": 16}}})
    write(DATA / "advancement/unlock_makeover.json", {"criteria": {"now": {"trigger": "minecraft:tick"}}, "rewards": {"recipes": ["mobnet:femboy_kit"]}})
    for name, (slot, _, _) in PIECES.items():
        write(DATA / f"function/makeover/wear/{slot}.mcfunction", wear(name))
        write(DATA / f"function/makeover/stash/{slot}.mcfunction", stash(slot))
    for name in ("kit", *PIECES):
        write(PACK / f"items/makeover/{name}.json", {"model": {"type": "minecraft:model", "model": f"mobnet:makeover/{name}"}})
        if name in ICONS:
            write(PACK / f"models/makeover/{name}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"mobnet:item/makeover/{name}"}})
    write(PACK / "models/makeover/cat_ears.json", {
        "textures": {"p": "mobnet:item/makeover/swatches", "particle": "mobnet:item/makeover/swatches"}, "elements": cat_ears(),
        "display": {"gui": {"rotation": [15, 200, 0], "translation": [0, -3, 0], "scale": [.85, .85, .85]},
                    "ground": {"translation": [0, 2, 0], "scale": [.5, .5, .5]}, "fixed": {"rotation": [0, 0, 0], "translation": [0, -3, 0], "scale": [.8, .8, .8]},
                    **{f"{view}person_{hand}hand": {"translation": [0, 1, 0], "scale": [.4, .4, .4]} for view in ("first", "third") for hand in ("left", "right")}}})
    write(PACK / "equipment/makeover/femboy.json", {
        "layers": {k: [{"texture": "mobnet:femboy"}] for k in ("humanoid", "humanoid_leggings")}})
    images = {"item/makeover/swatches": swatches(), "entity/equipment/humanoid/femboy": hoodie(), "entity/equipment/humanoid_leggings/femboy": skirt(),
              **{f"item/makeover/{n}": picture(rows) for n, rows in ICONS.items()}}
    for path, img in images.items():
        f = PACK / f"textures/{path}.png"
        f.parent.mkdir(parents=True, exist_ok=True)
        img.save(f)
    if len(sys.argv) > 1:
        preview(sys.argv[1])


if __name__ == "__main__":
    main()
