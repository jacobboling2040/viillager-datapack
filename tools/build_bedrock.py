"""Makes the files Bedrock players need, for the server's Geyser plugin: flat icons, sounds and names
for the guns, nets, Trade Ledger, Unbreakable Upgrade, backpack and Storage Remote, and the 3D gravestone. Geyser cannot show Java 3D models, so the
guns' icons are drawn from them; the other items use their Java sprites.

Run after tools/build_guns.py, tools/build_xmas.py, tools/build_makeover.py, tools/draw_waystone.py and tools/draw_storage.py: uv run --with pillow --with numpy python3 tools/build_bedrock.py
Writes dist/mobnet-bedrock.mcpack (for Geyser's packs folder) and
dist/mobnet-geyser-mappings.json and dist/mobnet-geyser-blocks.json (both for its custom_mappings folder).
"""
import io
import json
import uuid
import zipfile
from pathlib import Path

from PIL import Image

import makeover_bedrock
import waystone_bedrock
import xmas_bedrock
from preview_guns import draw

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
PACK = ROOT / "resourcepack/assets/mobnet"
SOUNDS = PACK / "sounds/gun"
VERSION = [1, 5, 0]  # raise this when the pack changes, or Bedrock players keep the old one
SIZE = 64


def icon(name, gun):
    """Guns point up and to the right, like a sword's icon, because Bedrock holds them the same way."""
    turn = [0, -90, 0] if gun else [20, 120, 0]
    img = draw(name, "gui", size=(1024, 1024), pose={"rotation": turn, "translation": [0, 0, 0], "scale": [.55] * 3})
    if gun:
        img = img.rotate(45, Image.Resampling.BICUBIC, expand=True)
    img = img.crop(img.getbbox())
    k = (SIZE - 4) / max(img.size)
    # average premultiplied colours, so edges do not go dark
    img = img.convert("RGBa").resize([max(1, round(n * k)) for n in img.size], Image.Resampling.BOX).convert("RGBA")
    img.putalpha(img.getchannel("A").point(lambda a: 255 if a > 90 else 0))
    out = Image.new("RGBA", (SIZE, SIZE))
    out.paste(img, ((SIZE - img.width) // 2, (SIZE - img.height) // 2))
    return out


def sprites(files, textures, items):
    """The items that already have a flat Java sprite. Full nets show the mob inside, which Java reads
    from the first custom model data string, so Geyser does too."""
    def add(name, sprite, recipe, model, label, components, predicate=None):
        key = f"mobnet.{name}"
        textures[key] = {"textures": f"textures/items/mobnet/{name}"}
        files[f"textures/items/mobnet/{name}.png"] = (PACK / f"textures/item/{sprite}.png").read_bytes()
        base = json.loads((ROOT / f"data/mobnet/recipe/{recipe}.json").read_text())["result"]["id"]
        items.setdefault(base, []).append({
            "type": "definition", "model": f"mobnet:{model}", "bedrock_identifier": f"mobnet:{name}", "display_name": label,
            **({"predicate": predicate} if predicate else {}),
            "bedrock_options": {"icon": key, "display_handheld": base.endswith("stick"), "creative_category": "items"},
            "components": components})

    net = {"!minecraft:max_damage": {}, "minecraft:max_stack_size": 1}
    full = {**net, "minecraft:enchantment_glint_override": True}
    add("net", "net", "mob_net", "net", "Mob Net", net)
    add("net_full", "net_full", "mob_net", "net_full", "Mob Net", full)
    for case in json.loads((PACK / "items/net_full.json").read_text())["model"]["cases"]:
        mob = case["when"].split(":")[1]
        sprite = case["model"]["model"].split("item/")[1]
        add(f"net_{mob}", sprite, "mob_net", "net_full", "Mob Net", full,
            {"type": "match", "property": "custom_model_data", "index": 0, "value": case["when"]})
    ledger = json.loads((ROOT / "data/mobnet/recipe/trade_ledger.json").read_text())["result"]["components"]
    add("trade_ledger", "trade_ledger", "trade_ledger", "trade_ledger", "Trade Ledger",
        {k: ledger[k] for k in ("minecraft:max_stack_size", "minecraft:max_damage")})
    add("unbreakable_upgrade", "unbreakable_upgrade", "unbreakable_upgrade", "unbreakable_upgrade", "Unbreakable Upgrade",
        {"minecraft:max_stack_size": 64, "minecraft:enchantment_glint_override": True})


def key_item(files, textures, items, name, title):
    """The backpack or the Storage Remote, which plugins make, so there is no recipe file to read."""
    textures[f"mobnet.{name}"] = {"textures": f"textures/items/mobnet/{name}"}
    files[f"textures/items/mobnet/{name}.png"] = (PACK / f"textures/item/{name}.png").read_bytes()
    items.setdefault("minecraft:trial_key", []).append({
        "type": "definition", "model": f"mobnet:{name}", "bedrock_identifier": f"mobnet:{name}", "display_name": title,
        "bedrock_options": {"icon": f"mobnet.{name}", "creative_category": "items"},
        "components": {"minecraft:max_stack_size": 1}})


def gravestone(files, textures, items):
    """The gravestone, as something an armor stand wears (see data/mobnet/function/grave/bedrock.mcfunction).
    Same method as the custom player heads in Geyser's own pack: an attachable whose geometry is bound to
    the head bone, in the coordinates of the whole armor stand, so y 0 is the ground."""
    model = json.loads((PACK / "models/item/gravestone.json").read_text())
    sheets = ["front", "stone", "base"]
    atlas = Image.new("RGBA", (16 * len(sheets), 16))
    for i, name in enumerate(sheets):
        atlas.paste(Image.open(PACK / f"textures/block/gravestone/{name}.png").convert("RGBA"), (16 * i, 0))
    buf = io.BytesIO()
    atlas.save(buf, "PNG")
    files["textures/entity/mobnet/gravestone.png"] = buf.getvalue()
    # Bedrock models face north and Java's gravestone faces south, so turn it around
    turned = {"south": "north", "north": "south", "east": "west", "west": "east", "up": "up", "down": "down"}
    cubes = []
    for e in model["elements"]:
        (x1, y1, z1), (x2, y2, z2) = e["from"], e["to"]
        # Java's default UVs, which this model uses
        uvs = {"south": (x1, 16 - y2, x2, 16 - y1), "north": (16 - x2, 16 - y2, 16 - x1, 16 - y1),
               "west": (z1, 16 - y2, z2, 16 - y1), "east": (16 - z2, 16 - y2, 16 - z1, 16 - y1),
               "up": (x1, z1, x2, z2), "down": (x1, 16 - z2, x2, 16 - z1)}
        faces = {}
        for side, face in e["faces"].items():
            u1, v1, u2, v2 = uvs[side]
            u0 = 16 * sheets.index(face["texture"].removeprefix("#"))
            faces[turned[side]] = {"uv": [u0 + u1, v1], "uv_size": [u2 - u1, v2 - v1]}
        cubes.append({"origin": [8 - x2, y1, 8 - z2], "size": [x2 - x1, y2 - y1, z2 - z1], "uv": faces})
    files["models/entity/mobnet_gravestone.geo.json"] = {"format_version": "1.16.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.mobnet.gravestone", "texture_width": atlas.width, "texture_height": 16,
                        "visible_bounds_width": 2, "visible_bounds_height": 3, "visible_bounds_offset": [0, 1, 0]},
        "bones": [{"name": "gravestone", "pivot": [0, 0, 0], "cubes": cubes,
                   "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)"}]}]}
    files["attachables/mobnet_gravestone.json"] = {"format_version": "1.10.0", "minecraft:attachable": {"description": {
        "identifier": "mobnet:gravestone",
        "materials": {"default": "entity_alphatest", "enchanted": "entity_alphatest"},
        "textures": {"default": "textures/entity/mobnet/gravestone", "enchanted": "textures/misc/enchanted_item_glint"},
        "geometry": {"default": "geometry.mobnet.gravestone"},
        "render_controllers": ["controller.render.item_default"]}}}
    files["textures/items/mobnet/gravestone.png"] = (PACK / "textures/block/gravestone/front.png").read_bytes()
    textures["mobnet.gravestone"] = {"textures": "textures/items/mobnet/gravestone"}
    items.setdefault("minecraft:paper", []).append({
        "type": "definition", "model": "minecraft:air", "bedrock_identifier": "mobnet:gravestone",
        "display_name": "Gravestone", "bedrock_options": {"icon": "mobnet.gravestone"},
        "components": {"minecraft:max_stack_size": 1, "minecraft:equippable": {"slot": "head"}}})


def main():
    files, textures, items = {}, {}, {}
    for path in sorted((ROOT / "data/mobnet/recipe/gun").glob("*.json")):
        name, comps = path.stem, json.loads(path.read_text())["result"]["components"]
        gun = "minecraft:consumable" in comps
        key = f"mobnet.{name}"
        textures[key] = {"textures": f"textures/items/mobnet/{name}"}
        buf = io.BytesIO()
        icon(name, gun).save(buf, "PNG")
        files[f"textures/items/mobnet/{name}.png"] = buf.getvalue()
        use = {"minecraft:consumable": {"consume_seconds": 100000, "animation": "none"},
               "minecraft:max_stack_size": 1} if gun else {
              "minecraft:max_stack_size": comps.get("minecraft:max_stack_size", 64)}
        items.setdefault(json.loads(path.read_text())["result"]["id"], []).append({"type": "definition", "model": comps["minecraft:item_model"], "bedrock_identifier": f"mobnet:{name}",
                      "display_name": comps["minecraft:item_name"],
                      "bedrock_options": {"icon": key, "display_handheld": gun, "creative_category": "equipment" if gun else "items"},
                      "components": use})
    sprites(files, textures, items)
    gravestone(files, textures, items)
    key_item(files, textures, items, "backpack", "Backpack")
    key_item(files, textures, items, "storage_remote", "Storage Remote")
    blocks = xmas_bedrock.add(files, textures, items)
    blocks |= waystone_bedrock.add(files, textures, items)
    blocks |= waystone_bedrock.add(files, textures, items, "storage_heart", "Storage Heart", "minecraft:brown_mushroom_block")
    makeover_bedrock.add(files, textures, items)
    files["textures/item_texture.json"] = {"resource_pack_name": "mobnet", "texture_name": "atlas.items", "texture_data": textures}
    sounds = {}
    for ogg in sorted(SOUNDS.glob("*.ogg")):
        files[f"sounds/mobnet/{ogg.name}"] = ogg.read_bytes()
        sounds[f"mobnet:gun.{ogg.stem}"] = {"category": "player", "max_distance": 64.0, "sounds": [f"sounds/mobnet/{ogg.stem}"]}
    files["sounds/sound_definitions.json"] = {"format_version": "1.14.0", "sound_definitions": sounds}
    ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, "mobnet-bedrock/" + n)) for n in ("header", "module")]
    files["manifest.json"] = {
        "format_version": 2,
        "header": {"name": "Mob Net", "description": "Icons and sounds for the server's nets, guns and tools", "uuid": ids[0],
                   "version": VERSION, "min_engine_version": [1, 21, 0]},
        "modules": [{"type": "resources", "uuid": ids[1], "version": VERSION}]}
    DIST.mkdir(exist_ok=True)
    with zipfile.ZipFile(DIST / "mobnet-bedrock.mcpack", "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data if isinstance(data, bytes) else json.dumps(data, indent=2))
    (DIST / "mobnet-geyser-mappings.json").write_text(json.dumps(
        {"format_version": 2, "items": items}, indent=2) + "\n")
    # Geyser reads items in format 2 but blocks only in format 1, so blocks need a file of their own
    (DIST / "mobnet-geyser-blocks.json").write_text(json.dumps({"format_version": 1, "blocks": blocks}, indent=2) + "\n")
    print(f"wrote {sum(map(len, items.values()))} items and {len(sounds)} sounds")


if __name__ == "__main__":
    main()
