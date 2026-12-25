"""Writes the armoured happy ghast harnesses: recipes, item models, worn look and plating textures.

Run: uv run --with pillow python3 tools/build_harness_armor.py
Protection matches the horse armour of the same material. The plating is a layer drawn over the
game's own harness, so each harness keeps its colour.
"""
import json
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data/mobnet"
PACK = ROOT / "resourcepack/assets/mobnet"
COLOURS = ("white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black").split()
# armour points, toughness, knockback resistance, recipe, plate and stud colours
TIERS = {
    "iron": ("Iron", 5, 0, 0, [" I ", "IHI", " I "], (198, 202, 206), (128, 134, 142)),
    "diamond": ("Diamond", 11, 2, 0, [" D ", "DHD", " D "], (74, 206, 206), (214, 255, 250)),
    "netherite": ("Netherite", 19, 3, 0.1, [" D ", "DHD", " N "], (72, 64, 70), (222, 170, 72)),
}
KEY = {"I": "minecraft:iron_ingot", "D": "minecraft:diamond", "N": "minecraft:netherite_ingot"}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n")


def plate(img, x0, y0, x1, y1, base, stud):
    """One riveted plate: light top-left edge, dark bottom-right edge, studs in the corners."""
    for x in range(x0, x1):
        for y in range(y0, y1):
            k = 1.22 if y == y0 or x == x0 else 0.62 if y == y1 - 1 or x == x1 - 1 else 1.0 + 0.06 * ((x + y) % 3 - 1)
            img.putpixel((x, y), tuple(min(255, round(c * k)) for c in base) + (255,))
    if x1 - x0 >= 5 and y1 - y0 >= 4:
        for x in (x0 + 1, x1 - 2):
            for y in (y0 + 1, y1 - 2):
                img.putpixel((x, y), stud + (255,))


def worn(base, stud):
    """The harness is a cube with 32-pixel faces: sides at x 0 and 64, face at 32, back at 96 (all
    y 32-64), top at 32, 0. The plates leave the coloured cloth and its hem showing."""
    img = Image.new("RGBA", (128, 128))
    for left in (0, 64, 96):
        plate(img, left + 2, 39, left + 15, 48, base, stud)
        plate(img, left + 17, 39, left + 30, 48, base, stud)
        plate(img, left + 5, 54, left + 27, 60, base, stud)
    plate(img, 35, 24, 61, 32, base, stud)  # brow, folded over the front edge
    plate(img, 35, 32, 61, 37, base, stud)
    plate(img, 42, 3, 54, 12, base, stud)  # ridge on top
    plate(img, 42, 13, 54, 22, base, stud)
    return img


def icon(base, stud):
    """A small shield in the corner of the harness icon."""
    img = Image.new("RGBA", (16, 16))
    for y, row in enumerate(("#######", "#+++++#", "#+*+-+#", "#+++--#", "##+--##", " ##-## ", "  ###  ")):
        for x, ch in enumerate(row):
            k = {"#": 0.45, "+": 1.12, "-": 0.82}.get(ch)
            if ch != " ":
                img.putpixel((9 + x, 9 + y), (stud if ch == "*" else tuple(min(255, round(c * k)) for c in base)) + (255,))
    return img


def main():
    for d in (DATA / "recipe/harness", PACK / "items/harness", PACK / "models/harness"):
        shutil.rmtree(d, ignore_errors=True)
    for f in (PACK / "equipment").glob("*.json"):  # the folders in there belong to build_xmas.py and build_makeover.py
        f.unlink()
    names = []
    for tier, (label, armor, tough, knock, pattern, base, stud) in TIERS.items():
        for path, img in ((f"entity/equipment/happy_ghast_body/{tier}_plating", worn(base, stud)), (f"item/{tier}_plating", icon(base, stud))):
            f = PACK / f"textures/{path}.png"
            f.parent.mkdir(parents=True, exist_ok=True)
            img.save(f)
        mods = [{"type": f"minecraft:{t}", "id": f"mobnet:harness_{t}", "amount": v, "operation": "add_value", "slot": "body"}
                for t, v in (("armor", armor), ("armor_toughness", tough), ("knockback_resistance", knock)) if v]
        for colour in COLOURS:
            name, item = f"{tier}_{colour}", f"minecraft:{colour}_harness"
            names.append(name)
            write(DATA / f"recipe/harness/{name}.json", {
                "type": "minecraft:crafting_shaped", "category": "equipment", "group": f"mobnet_{tier}_harness",
                "pattern": pattern, "key": {k: v for k, v in {**KEY, "H": item}.items() if k in "".join(pattern)},
                "result": {"id": item, "components": {
                    "minecraft:item_name": [{"text": f"{label}-Plated "}, {"translate": f"item.minecraft.{colour}_harness"}],
                    "minecraft:item_model": f"mobnet:harness/{name}",
                    "minecraft:attribute_modifiers": mods,
                    "minecraft:rarity": "uncommon",
                    "minecraft:lore": [{"text": "Dyeing it removes the plating: dye first.", "color": "gray", "italic": False}],
                    "minecraft:equippable": {
                        "slot": "body", "allowed_entities": "#minecraft:can_equip_harness", "asset_id": f"mobnet:{name}",
                        "equip_on_interact": True, "can_be_sheared": True,
                        "equip_sound": "minecraft:entity.happy_ghast.equip",
                        "shearing_sound": "minecraft:entity.happy_ghast.unequip"}}}})
            write(PACK / f"equipment/{name}.json", {"layers": {"happy_ghast_body": [
                {"texture": f"minecraft:{colour}_harness"}, {"texture": f"mobnet:{tier}_plating"}]}})
            write(PACK / f"models/harness/{name}.json", {"parent": "minecraft:item/generated", "textures": {
                "layer0": f"minecraft:item/{colour}_harness", "layer1": f"mobnet:item/{tier}_plating"}})
            write(PACK / f"items/harness/{name}.json", {"model": {"type": "minecraft:model", "model": f"mobnet:harness/{name}"}})
    write(DATA / "advancement/unlock_harnesses.json", {
        "criteria": {"has_harness": {"trigger": "minecraft:inventory_changed",
                                     "conditions": {"items": [{"items": "#minecraft:harnesses"}]}}},
        "rewards": {"recipes": [f"mobnet:harness/{n}" for n in names]}})
    print(f"wrote {len(names)} harnesses")


if __name__ == "__main__":
    main()
