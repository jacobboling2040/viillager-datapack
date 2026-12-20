"""Generates the silk-touch spawner files for every mob that has a spawn egg.

Run: python3 tools/build_spawner_data.py <reports dir>
where <reports dir> comes from the server's data generator:
  java -DbundlerMainClass=net.minecraft.data.Main -jar server.jar --reports --output gen
  python3 tools/build_spawner_data.py gen/reports

Writes:
  data/minecraft/loot_table/blocks/spawner.json   silk touch drops "<Mob> Spawner", tagged with the mob
  data/mobnet/advancement/spawner/<mob>.json      fires when that spawner item is placed
  data/mobnet/function/spawner/placed/<mob>.mcfunction   sets the new spawner's mob

Survival players can't place a spawner that carries block data (26.3 limits that to operators),
so the item only carries a tag and the pack writes the mob into the spawner after it's placed.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def mobs(reports: Path):
    out = []
    for f in sorted((reports / "minecraft" / "components" / "item").glob("*_spawn_egg.json")):
        comp = json.loads(f.read_text())["components"]
        out.append(comp["minecraft:entity_data"]["id"])
    return out


def spawner_item(mob, condition):
    name = mob.split(":")[1]
    return {
        "type": "minecraft:item",
        "name": "minecraft:spawner",
        "condition": condition,
        "modifier": {"type": "minecraft:set_components", "components": {
            "minecraft:custom_data": {"mobnet": {"spawner": mob}},
            "minecraft:item_name": ["", {"translate": f"entity.minecraft.{name}"}, " Spawner"],
            "minecraft:lore": [{"text": "Place it to get a working spawner", "italic": False, "color": "gray"}],
        }},
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ids = mobs(Path(sys.argv[1]))
    entries = [spawner_item(m, {"type": "minecraft:location_check", "predicate": {"block": {
        "blocks": "minecraft:spawner", "nbt": f'{{SpawnData:{{entity:{{id:"{m}"}}}}}}'}}})
        for m in ids]
    entries.append({"type": "minecraft:item", "name": "minecraft:spawner"})  # empty spawner
    loot = {"type": "minecraft:block", "pools": [{
        "condition": "minecraft:tool/can_silk_touch", "rolls": 1,
        "entries": [{"type": "minecraft:alternatives", "children": entries}]}],
        "random_sequence": "minecraft:blocks/spawner"}
    p = ROOT / "data/minecraft/loot_table/blocks/spawner.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(loot, indent=2) + "\n")

    adv_dir = ROOT / "data/mobnet/advancement/spawner"
    fn_dir = ROOT / "data/mobnet/function/spawner/placed"
    for d in (adv_dir, fn_dir):
        d.mkdir(parents=True, exist_ok=True)
        for old in d.iterdir():
            old.unlink()
    for m in ids:
        name = m.split(":")[1]
        adv = {"criteria": {"placed": {"trigger": "minecraft:placed_block", "conditions": {"location":
            {"type": "minecraft:match_tool", "predicate": {"items": "minecraft:spawner",
                "predicates": {"minecraft:custom_data": {"mobnet": {"spawner": m}}}}}}}},
            "rewards": {"function": f"mobnet:spawner/placed/{name}"}}
        (adv_dir / f"{name}.json").write_text(json.dumps(adv, indent=2) + "\n")
        (fn_dir / f"{name}.mcfunction").write_text(
            f"advancement revoke @s only mobnet:spawner/{name}\n"
            f'function mobnet:spawner/place {{id:"{m}"}}\n')
    print(f"wrote spawner loot table, {len(ids)} advancements and functions")


if __name__ == "__main__":
    main()
