<img src="assets/icon.svg" width="64" height="64" alt="">

# Mob Net (Java Edition 26.3 datapack)

Catch a mob with a net, carry it in your inventory, and let it out somewhere else.
Villagers keep their profession, level, trades and XP. Pets keep their owner.
Mobs keep their armor, held items, names, variants and health.

## Install

1. **Datapack:** copy `pack.mcmeta` and `data/` into `<world>/datapacks/mobnet/`
   (or zip those two), then run `/reload`.
2. **Resource pack (sprites):** zip the *contents* of `resourcepack/` and put the zip in
   `.minecraft/resourcepacks/`, then enable it under Options → Resource Packs.
   Without it the net shows the missing-texture cube.

Ready-made zips of both packs are on the [Releases page](https://github.com/jacobboling2040/viillager-datapack/releases).

## Server setup

Players get the sprites automatically when the server points at the public resource pack.
In `server.properties`:

```properties
resource-pack=https://github.com/jacobboling2040/viillager-datapack/releases/download/v1.0.0/mobnet-resourcepack.zip
resource-pack-sha1=4497fb95061bfbedd94e4e3a8f5b7a987ca55334
require-resource-pack=true
resource-pack-prompt=Mob Net textures
```

Put `mobnet-datapack.zip` in the world's `datapacks/` folder and restart the server.
`require-resource-pack=true` kicks players who decline the pack; set it to `false` to make it optional.

Targets Minecraft Java Edition **26.3** (data pack format 121.0, resource pack format 97.1).

## Use

- **Craft a net:** 3 string and 1 stick, placed anywhere in the crafting grid.
  Or `/function mobnet:give` gives you one.
- **Catch:** hold the empty net and right-click a mob within reach.
  The net glows, is named after the mob, e.g. *Mob Net (Villager)*, and its sprite
  shows that mob's face through the mesh: every vanilla mob has its own.
- **Release:** right-click with the full net. The mob appears where you are looking
  (up to 5 blocks away) and drops to the floor.

The net holds one mob. It works from either hand; the main hand goes first.

## Cannot be caught

Players, armor stands, mannequins, the Ender Dragon, the Wither, the Warden,
Elder Guardians, Giants and Creakings. Edit
`data/mobnet/tags/entity_type/uncatchable.json` to change the list.
Only living entities can be caught: no boats, minecarts or item frames.

## How it works

- The net is a `carrot_on_a_stick` with the cobweb model. Right-clicks are seen through
  the `minecraft.used:minecraft.carrot_on_a_stick` stat, and through the
  `player_interacted_with_entity` advancement for mobs that react to a click,
  like a villager opening its trade screen.
- The target is the entity the player is looking at (the player predicate `looking_at`).
- The mob's data is saved in the net's `custom_data`, without UUID, position or motion,
  and the mob is removed. Release summons it again with that data.
- The full net stores the mob id (e.g. `minecraft:pig`) as `custom_model_data` string 0;
  the resource pack's `items/net_full.json` picks the sprite from it, with a generic
  critter as fallback.
- Leads attached to a caught mob are lost.

## Editing the sprites

The sprites are drawn by code. Faces live in `tools/mob_faces.py` (a 6×6 template per
mob type, plus colours). After changing them, rebuild the resource pack:

```sh
uv run --with pillow python tools/build_resourcepack.py
python3 tools/package.py   # zips both packs into dist/ and prints the SHA-1s
```

A changed resource pack needs a new release and a new `resource-pack-sha1`.
