"""Writes one smithing recipe per item with durability: Unbreakable Upgrade + item -> unbreakable item.

The item list comes from the game's own data. Generate the reports from a server jar, then run:
    java -DbundlerMainClass=net.minecraft.data.Main -jar server.jar --reports --server --output gen
    python3 tools/build_upgrade_recipes.py gen/reports/minecraft/components/item
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/mobnet/recipe/unbreakable"


def items_with_durability(report_dir: Path) -> list[str]:
    return sorted(
        f.stem for f in report_dir.glob("*.json")
        if '"minecraft:max_damage"' in f.read_text()
    )


def recipe(item: str) -> dict:
    # Vanilla smithing copies the base item's components (enchantments, name, dye, trims, damage)
    # onto the result, then applies these.
    return {
        "type": "minecraft:smithing_transform",
        "template": "minecraft:debug_stick",
        "base": f"minecraft:{item}",
        "result": {"id": f"minecraft:{item}", "components": {"minecraft:unbreakable": {}}},
    }


def main():
    items = items_with_durability(Path(sys.argv[1]))
    if not items:
        sys.exit("no items with durability found: pass gen/reports/minecraft/components/item")
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    for item in items:
        (OUT / f"{item}.json").write_text(json.dumps(recipe(item), indent=2) + "\n")
    print(f"wrote {len(items)} recipes to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
