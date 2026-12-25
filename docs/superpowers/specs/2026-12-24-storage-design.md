# Storage Heart: design and plan (2026-12-24)

**Why:** find and use anything in the storage room from one window, like Terraria's Magic Storage mod, for Java and Bedrock players.

## Approaches
1. **Ordinary chests and barrels that touch the Heart (chosen).** Works with existing rooms and hoppers; items never leave the world's own
   containers, so removing the plugin or a crash loses nothing. Less compact.
2. Craftable storage units with tiers, items in plugin data. Closer to the mod, but a lost file loses items.

## Behaviour
- **Storage Heart** (craftable block): chests, trapped/copper chests and barrels connected to it, directly or through each other, join. Up to 128 blocks.
- **Window:** 45 kinds a page, equal items added together; search (name, type, enchantments), sort by name or amount.
  Click takes a stack, right-click half; shift-click in the inventory or a click with the cursor stores.
- **Store all:** main inventory only; keeps hotbar, armour, off hand, backpacks, Mob Nets and remotes.
- **Crafting page:** what the stored items can make. Click makes one, shift-click a stack. Only unmodified items are used up, so nothing
  named, enchanted or special is ever consumed. Buckets and bottles come back.
- **Storage Remote:** linked by right-clicking a Heart; opens it from anywhere, any dimension.
- **Not joined:** player shops, locked containers, unopened loot chests, and what a protection plugin says the player may not open.

## Rules that keep items safe
- The window holds copies. Every click in it is cancelled; the plugin moves real items between container and player in the same tick.
- Every action finds the containers anew; only the answers of protection plugins are kept while the window is open.
- How much fits the player is worked out before anything is taken.
- A Heart is a mushroom block with a state nobody can see normally, plus a mark in its chunk's data: no file that can disagree with the world.
- Chunks are loaded without blocking, held by a ticket while a window is open, then released. Nothing runs when no window is open.

## Plan
- [x] `storage-plugin/`: `StoragePlugin` (blocks, items, window, command), `Network` (joined containers, moving items), `Crafting` (recipes), `Screens`/`JavaDialogs`/`BedrockForms` (search)
- [x] `tools/draw_storage.py`, `tools/waystone_bedrock.py`: looks for Java and Bedrock
- [x] `tests/test_storage.py`: bots on a real Paper server with EssentialsX, LuckPerms, GriefPrevention and Shop
- [x] README
