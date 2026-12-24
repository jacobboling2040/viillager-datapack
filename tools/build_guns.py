"""Writes every generated file for the guns: recipes, stats, item models, 3D models and textures.

Change GUNS below to rebalance, then run: uv run --with pillow python3 tools/build_guns.py
(Sounds come from tools/build_gun_sounds.py. The shooting logic is hand-written in function/gun/.)
"""
import json
import random
import shutil
from pathlib import Path

from gun_models import ATTACHMENTS_AT, MODELS, SIGHT, TEXTURE, attachment

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/mobnet"
PACK = ROOT / "resourcepack/assets/mobnet"

# damage and head (x damage) in half-hearts; every, reload in ticks (20 = 1 second); auto = hold to
# keep firing; hip and aim = spread in hundredths of a degree; kick = recoil in hundredths of a degree;
# reach in blocks; pellets per shot; mag = shots per magazine
GUNS = {
    "kestrel": dict(name="Kestrel", kind="Pistol", damage=5, head=2.0, every=8, auto=0, hip=180, aim=40,
                    kick=130, reach=40, pellets=1, mag=12, reload=30, ammo="rounds",
                    sound="pistol", pattern=["II", "LP"]),
    "hornet": dict(name="Hornet", kind="Submachine gun", damage=3.5, head=1.6, every=5, auto=1, hip=260, aim=110,
                   kick=70, reach=32, pellets=1, mag=28, reload=42, ammo="rounds",
                   sound="smg", pattern=["III", "RIL", " P "]),
    "vanguard": dict(name="Vanguard", kind="Assault rifle", damage=5.5, head=1.8, every=7, auto=1, hip=320, aim=60,
                     kick=110, reach=64, pellets=1, mag=24, reload=48, ammo="rounds",
                     sound="rifle", pattern=["III", "RBL", "P I"]),
    "badger": dict(name="Badger", kind="Shotgun", damage=2.5, head=1.3, every=26, auto=0, hip=520, aim=380,
                   kick=420, reach=16, pellets=7, mag=6, reload=56, ammo="shells",
                   sound="shotgun", pattern=["IBI", "PLP"]),
    "longreach": dict(name="Longreach", kind="Marksman rifle", damage=12, head=2.2, every=28, auto=0, hip=600, aim=8,
                      kick=350, reach=96, pellets=1, mag=8, reload=60, ammo="rounds",
                      sound="marksman", pattern=["IBI", "RDL", "P I"]),
    "mammoth": dict(name="Mammoth", kind="Light machine gun", damage=5.5, head=1.5, every=8, auto=1, hip=420, aim=130,
                    kick=140, reach=64, pellets=1, mag=60, reload=110, ammo="rounds",
                    sound="lmg", pattern=["BII", "RBL", "PIC"]),
    # shoots real snowballs (gun/snow.mcfunction), so it hurts nobody
    "blizzard": dict(name="Blizzard", kind="Snowball launcher", damage=0, head=1, every=5, auto=1, hip=0, aim=0,
                     kick=60, reach=0, pellets=0, mag=32, reload=36, ammo="snowballs", snow=1,
                     sound="snow", pattern=["ISI", "PLP"]),
}
KEY = {"I": "minecraft:iron_ingot", "B": "minecraft:iron_block", "R": "minecraft:redstone", "L": "minecraft:lever",
       "P": "#minecraft:planks", "D": "minecraft:diamond", "C": "minecraft:chest", "S": "minecraft:snow_block"}
ATTACHMENTS = {
    "reddot": ("Red Dot Sight", "Shots land closer together when aiming.", ["glass_pane", "redstone", "iron_ingot"]),
    "scope": ("Scope", "Zooms in further when aiming.", ["spyglass", "iron_ingot"]),
    "supp": ("Suppressor", "Much quieter, 15% less damage.", ["iron_ingot", "iron_ingot", "#wool"]),
    "grip": ("Foregrip", "40% less recoil.", ["iron_ingot", "leather", "stick"]),
}
NO_FIT = {"kestrel": ("scope", "grip"), "blizzard": tuple(ATTACHMENTS)}  # too big for a pistol
AMMO = {
    "rounds": ("Rounds", ["iron_ingot"] + ["iron_nugget"] * 3, 24),  # iron alone is the nugget recipe
    "shells": ("Shells", ["iron_ingot", "paper"], 10),
    "snowballs": ("Packed Snowballs", ["snow_block", "snow_block"], 32),
}
BASE = "minecraft:trial_key"  # no recipe or animal wants it, and it is not a tool or food
OLD_BASE = "minecraft:poisonous_potato"  # up to v1.9.0; Bedrock players could eat their guns


def write(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")


def item_id(name):
    return "#minecraft:" + name[1:] if name.startswith("#") else "minecraft:" + name


def lore(*lines):
    return [{"text": t, "color": "gray", "italic": False} for t in lines]


def components(name, model, data, text, **extra):
    return {
        "minecraft:item_name": name,
        "minecraft:item_model": f"mobnet:{model}",
        "minecraft:custom_data": {"mobnet": data},
        "minecraft:lore": lore(*text),
        **extra,
    }


def recipes():
    out = DATA / "recipe/gun"
    shutil.rmtree(out, ignore_errors=True)
    names = []
    for gid, g in GUNS.items():
        used = set("".join(g["pattern"])) - {" "}
        comps = components(
            g["name"], f"gun/{gid}",
            {"gun": {"id": gid, "ammo": 0, "reddot": 0, "scope": 0, "supp": 0, "grip": 0}},
            [g["kind"],
             ("Harmless snowballs that slow monsters" if g.get("snow") else f"Damage {g['damage']:g}") + (f" x {g['pellets']}" if g["pellets"] > 1 else "")
             + f", {g['mag']} {g['ammo']}, " + ("automatic" if g["auto"] else "one shot per click"),
             "Right-click: shoot   Sneak: aim",
             "Swap-hands key: reload, or fit the",
             "attachment in your other hand (shears remove)"],
            **{
                "minecraft:max_stack_size": 1,
                "minecraft:rarity": "uncommon",
                # never "eaten": this only makes holding right-click count as using the item
                "minecraft:consumable": {"consume_seconds": 100000, "animation": "none",
                                         "sound": "minecraft:intentionally_empty", "has_consume_particles": False},
                "minecraft:use_effects": {"can_sprint": True, "interact_vibrations": False, "speed_multiplier": 1.0},
                "minecraft:custom_model_data": {"flags": [False] * 4},
            })
        if gid == "mammoth":
            comps["minecraft:attribute_modifiers"] = [{"type": "minecraft:movement_speed", "id": "mobnet:heavy",
                                                       "amount": -0.15, "operation": "add_multiplied_base",
                                                       "slot": "mainhand"}]
        write(out / f"{gid}.json", {"type": "minecraft:crafting_shaped", "category": "equipment",
                                    "pattern": g["pattern"], "key": {k: KEY[k] for k in sorted(used)},
                                    "result": {"id": BASE, "components": comps}})
        names.append(gid)
    for aid, (name, text, ingredients) in ATTACHMENTS.items():
        write(out / f"{aid}.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
                                    "ingredients": [item_id(i) for i in ingredients],
                                    "result": {"id": BASE, "components": components(
                                        name, f"gun/{aid}", {"att": aid},
                                        ["Gun attachment", text, "Hold a gun and this in the other hand,",
                                         "then press the swap-hands key."],
                                        **{"minecraft:max_stack_size": 16})}})
        names.append(aid)
    for aid, (name, ingredients, count) in AMMO.items():
        guns = [g["name"] for g in GUNS.values() if g["ammo"] == aid]
        write(out / f"{aid}.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
                                    "ingredients": [item_id(i) for i in ingredients],
                                    "result": {"id": BASE, "count": count, "components": components(
                                        name, f"gun/{aid}", {"ammo": aid},
                                        ["Ammo: " + ("the " + guns[0] if len(guns) == 1 else "every other gun")])}})
        names.append(aid)
    write(DATA / "advancement/unlock_guns.json", {
        "criteria": {"has_iron": {"trigger": "minecraft:inventory_changed",
                                       "conditions": {"items": [{"items": "minecraft:iron_ingot"}]}}},
        "rewards": {"recipes": [f"mobnet:gun/{n}" for n in names]}})


def stats():
    lines = ["# Generated by tools/build_guns.py: what each gun does. Units are in that file."]
    for gid, g in GUNS.items():
        no = NO_FIT.get(gid, ())
        s = dict(damage=round(g["damage"] * 10), head=round(g["head"] * 100), every=g["every"], auto=g["auto"],
                 hip=g["hip"], aim=g["aim"], kick=g["kick"], steps=g["reach"] * 2, pellets=g["pellets"],
                 mag=g["mag"], reload=g["reload"], ammo=g["ammo"], sound=g["sound"], name=g["name"], snow=g.get("snow", 0),
                 fits={a: int(a not in no) for a in ATTACHMENTS})
        lines.append(f"data modify storage mobnet:guns {gid} set value {json.dumps(s)}")
    for aid in ATTACHMENTS:
        result = json.loads((DATA / f"recipe/gun/{aid}.json").read_text())["result"]
        comps = ",".join(k if k.startswith("!") else f"{k}={json.dumps(v)}" for k, v in result["components"].items())
        part = DATA / f"function/gun/part/{aid}.mcfunction"
        part.parent.mkdir(exist_ok=True)
        part.write_text("# Generated by tools/build_guns.py: hands back this attachment\n"
                        f"give @s {result['id']}[{comps}]\n")
    (DATA / "function/gun/stats_table.mcfunction").write_text("\n".join(lines) + "\n")


def convert():
    """Changes the base item of guns, attachments and ammo made before v1.9.1, slot by slot."""
    lines = ["# Generated by tools/build_guns.py. As a player carrying gun items from before v1.9.1, which were",
             "# potatoes underneath: swap the item and keep everything else."]
    for slot in [f"container.{i}" for i in range(36)] + ["weapon.offhand"]:
        lines.append(f"execute if items entity @s {slot} {OLD_BASE}[minecraft:custom_data~{{mobnet:{{}}}}] run "
                     f'item modify entity @s {slot} {{type:"minecraft:set_item",item:"{BASE}"}}')
    (DATA / "function/gun/convert.mcfunction").write_text("\n".join(lines) + "\n")


def models():
    for d in ("items/gun", "models/gun", "textures/item/gun"):
        shutil.rmtree(PACK / d, ignore_errors=True)
    (PACK / "textures/item/gun").mkdir(parents=True)
    TEXTURE(random.Random(26)).save(PACK / "textures/item/gun/parts.png")

    def model(path, elements, display=None, parent=None):
        obj = {"parent": parent} if parent else {"textures": {"p": "mobnet:item/gun/parts", "particle": "mobnet:item/gun/parts"}}
        if elements:
            obj["elements"] = elements
        if display:
            obj["display"] = display
        write(PACK / f"models/gun/{path}.json", obj)

    def ref(path):
        return {"type": "minecraft:model", "model": f"mobnet:gun/{path}"}

    def flag(i, yes, no):
        return {"type": "minecraft:condition", "property": "minecraft:custom_model_data", "index": i,
                "on_true": yes, "on_false": no}

    empty = {"type": "minecraft:empty"}
    for gid, (elements, scale) in MODELS.items():
        hold = display(scale, ATTACHMENTS_AT[gid])
        model(gid, elements, hold)
        fits = [a for a in ATTACHMENTS if a not in NO_FIT.get(gid, ())]
        for a in fits:
            model(f"{gid}_{a}", attachment(a, gid), hold)

        def parts(aim):
            """The gun with whatever is fitted, posed for the hip or (aim) down the sight."""
            suffix = {None: "", "iron": "_aim", "optic": "_aim_optic"}[aim]
            if aim:
                look = {"firstperson_righthand": aimed(scale, SIGHT[gid][0 if aim == "iron" else 1])}
                for m in [gid] + [f"{gid}_{a}" for a in fits]:
                    model(m + suffix, None, look, f"mobnet:gun/{m}")
            return {"type": "minecraft:composite", "models": [ref(gid + suffix)] + [
                flag(list(ATTACHMENTS).index(a), ref(f"{gid}_{a}{suffix}"), empty) for a in fits]}

        hip = parts(None)
        optic = parts("optic")
        aiming = flag(0, optic, flag(1, optic, parts("iron")))
        write(PACK / f"items/gun/{gid}.json", {
            "hand_animation_on_swap": False,  # the ammo count changes the item on every shot
            "model": {"type": "minecraft:select", "property": "minecraft:display_context",
                      "cases": [{"when": "firstperson_righthand",
                                 "model": {"type": "minecraft:condition", "property": "minecraft:keybind_down",
                                           "keybind": "key.sneak", "on_true": aiming, "on_false": hip}}],
                      "fallback": hip}})
    for part in list(ATTACHMENTS) + list(AMMO):
        model(part, attachment(part, None), display(1.0, None))
        write(PACK / f"items/gun/{part}.json", {"model": ref(part)})


def display(scale, _at):
    s = lambda k: [round(scale * k, 3)] * 3
    return {
        "firstperson_righthand": {"rotation": [0, 2, 0], "translation": [-1.5, 2.6, -1], "scale": s(0.8)},
        "firstperson_lefthand": {"rotation": [0, -2, 0], "translation": [-1.5, 2.6, -1], "scale": s(0.8)},
        "thirdperson_righthand": {"rotation": [75, 0, 0], "translation": [0, 1.5, 0.5], "scale": s(0.62)},
        "thirdperson_lefthand": {"rotation": [75, 0, 0], "translation": [0, 1.5, 0.5], "scale": s(0.62)},
        "gui": {"rotation": [20, 120, 0], "translation": [0, 0, 0], "scale": s(0.62)},
        "ground": {"rotation": [0, 0, 0], "translation": [0, 2, 0], "scale": s(0.45)},
        "fixed": {"rotation": [0, 90, 0], "translation": [0, 0, 0], "scale": s(0.75)},
        "on_shelf": {"rotation": [0, 90, 0], "translation": [0, 0, 0], "scale": s(0.75)},
        "head": {"rotation": [0, 0, 0], "translation": [0, 14, 0], "scale": s(0.8)},
    }


def aimed(scale, sight_y):
    """First-person pose with the sight line at the middle of the screen. The game holds a right-hand
    item at (0.56, -0.52, -0.72) blocks; this moves the sight (x 8, y sight_y) back to (0, 0)."""
    k = scale * 0.8
    return {"rotation": [0, 0, 0], "translation": [-8.96, round(8.32 - (sight_y - 8) * k, 3), 1.5],
            "scale": [round(k, 3)] * 3}


if __name__ == "__main__":
    (DATA / "function/gun").mkdir(parents=True, exist_ok=True)
    recipes()
    stats()
    convert()
    models()
    print(f"wrote {len(GUNS)} guns, {len(ATTACHMENTS)} attachments, {len(AMMO)} kinds of ammo")
