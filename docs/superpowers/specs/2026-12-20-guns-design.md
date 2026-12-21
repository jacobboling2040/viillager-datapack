# Guns: short design

- **Why:** fun, tactical shooting for a co-op server, mostly against mobs. Original guns: own names,
  shapes and sounds, not copies of another game's.
- **First batch:** six guns, one per type (pistol, SMG, rifle, shotgun, marksman, LMG), four attachments.
- **Feel:** slow, deliberate fire (at most 5 shots a second), recoil, headshots, tighter spread when sneaking.
- **Controls:** right-click shoots, sneak aims, swap-hands key reloads, or fits the attachment in the other hand.
- **Safety:** players can't be hurt unless `gun/pvp_on` is run; villagers, happy ghasts and pets never are;
  blocks are never broken.
- **Approach:** instant-hit rays stepped in functions, ammo stored on the item, everything generated from one
  table in `tools/build_guns.py`. Rejected: real projectiles (arrows are slow, visible and lag more) and a
  plugin or mod (the pack is vanilla-only).
