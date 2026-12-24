"""Makes the files Bedrock players need, for the server's Geyser plugin: flat icons, sounds and names
for the guns, nets, Trade Ledger and Unbreakable Upgrade. Geyser cannot show Java 3D models, so the
guns' icons are drawn from them; the other items use their Java sprites.

Run after tools/build_guns.py: uv run --with pillow --with numpy python3 tools/build_bedrock.py
Writes dist/mobnet-bedrock.mcpack (for Geyser's packs folder) and
dist/mobnet-geyser-mappings.json (for its custom_mappings folder).
"""
import io
import json
import uuid
import zipfile
from pathlib import Path

from PIL import Image

from preview_guns import draw

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
PACK = ROOT / "resourcepack/assets/mobnet"
SOUNDS = PACK / "sounds/gun"
VERSION = [1, 0, 0]  # raise this when the pack changes, or Bedrock players keep the old one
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
    print(f"wrote {sum(map(len, items.values()))} items and {len(sounds)} sounds")


if __name__ == "__main__":
    main()
