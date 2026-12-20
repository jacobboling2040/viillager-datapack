# Unbreakable Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A crafted Unbreakable Upgrade item that makes any item with durability unbreakable in a smithing table.

**Architecture:** One shaped crafting recipe makes the upgrade (a `debug_stick` with custom components).
84 generated `smithing_transform` recipes take it as the template and copy the base item's components,
adding `minecraft:unbreakable`. The resource pack gains one sprite.

**Tech Stack:** Minecraft Java 26.3 datapack (format 121.0) and resource pack (97.1); Python generators run with `uv`.

**Spec:** `docs/superpowers/specs/2026-12-19-unbreakable-upgrade-design.md`

## Global Constraints
- Namespace `mobnet`; files follow the existing layout under `data/mobnet/` and `resourcepack/assets/mobnet/`.
- Upgrade recipe: `N E N / N E N / N E N`, N = `minecraft:netherite_ingot`, E = `minecraft:emerald_block`.
- Upgrade item: `minecraft:debug_stick`, item_name "Unbreakable Upgrade", item_model `mobnet:unbreakable_upgrade`,
  custom_data `{mobnet:{upgrade:true}}`, glint, rarity epic, stacks to 64.
- Smithing: template = `minecraft:debug_stick`, base = one of the 84 `max_damage` items, result = same id
  with `minecraft:unbreakable: {}`. Addition: none if 26.3 allows it, else `minecraft:emerald`.
- Testing is on the headless 26.3 server in the scratchpad (`sync.sh`, `run.sh`, commands via `in.fifo`).

## Review Focus
- Enchanted/named/dyed/trimmed base item: must keep everything (relies on vanilla component copy; cannot run a smithing GUI headless, so confirm by reading the result recipe format matches vanilla netherite upgrade).
- A plain debug stick from creative also works as the upgrade: acceptable, creative-only.
- Already-unbreakable item or Mob Net: accepted, upgrade wasted; the item's lore warns.
- Damaged item: wear kept (vanilla copies `damage`).
- Future items with durability: rerun the generator.

---

### Task 1: Upgrade item
**Files:** Create `data/mobnet/recipe/unbreakable_upgrade.json`, `data/mobnet/loot_table/unbreakable_upgrade.json`,
`data/mobnet/function/give_upgrade.mcfunction`; modify `data/mobnet/advancement/unlock_recipe.json` (unlock on netherite ingot too).
- [ ] Write the recipe and loot table with the components above.
- [ ] Test: server loads with no errors; a crafter filled with the pattern and powered outputs an item whose
  components include `item_name "Unbreakable Upgrade"` and `custom_data {mobnet:{upgrade:1b}}`.
- [ ] Commit.

### Task 2: Smithing recipes
**Files:** Create `tools/build_upgrade_recipes.py`, `data/mobnet/recipe/unbreakable/<item>.json` (84).
- [ ] Probe on the server whether `smithing_transform` loads without `addition`.
- [ ] Generator reads the item list from the server's generated reports (path argument) and writes one recipe per item.
- [ ] Test: server loads with no errors and 84 recipes in `data/mobnet/recipe/unbreakable/`.
- [ ] Commit.

### Task 3: Sprite
**Files:** Modify `tools/build_resourcepack.py`; generated `resourcepack/assets/mobnet/{items,models/item,textures/item}/unbreakable_upgrade.*`.
- [ ] Draw a 16x16 template-style plate (netherite tones) with an emerald centre; view it at 16x.
- [ ] Commit.

### Task 4: Docs and release
**Files:** Modify `README.md`.
- [ ] README section for the upgrade; package; merge to master; release v1.1.0 with both zips; update the SHA-1 in README.
