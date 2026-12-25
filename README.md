<img src="assets/icon.svg" width="64" height="64" alt="">

# Mob Net, Gravestones and less-grind tweaks (Java Edition 26.3 datapack)

Catch a mob with a net, carry it in your inventory, and let it out somewhere else.
Villagers keep their profession, level, trades and XP. Pets keep their owner.
Mobs keep their armor, held items, names, variants and health.

## Install

1. **Datapack:** copy `pack.mcmeta` and `data/` into `<world>/datapacks/mobnet/`
   (or zip those two), then restart the world or server (`/reload` misses new enchantments).
2. **Resource pack (sprites):** zip the *contents* of `resourcepack/` and put the zip in
   `.minecraft/resourcepacks/`, then enable it under Options → Resource Packs.
   Without it the net shows the missing-texture cube.

Ready-made zips of both packs are on the [Releases page](https://github.com/jacobboling2040/viillager-datapack/releases).

## Server setup

Players get the sprites automatically when the server points at the public resource pack.
In `server.properties`:

```properties
resource-pack=https://github.com/jacobboling2040/viillager-datapack/releases/download/v1.15.0/mobnet-resourcepack.zip
resource-pack-sha1=058fcb2847171a75553ac6ffe6e050e1f304f03c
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

### Catching players

Right-click another player with an empty net to catch them too. They become a spectator who
sees through your eyes and goes wherever you go, other dimensions included. Right-click to put
them down in front of you: they get their old game mode back and keep their items.

A caught player also gets out by themselves, right where you are, when the net leaves your
inventory: you drop it, put it in a chest, die or log off. The same happens after 5 minutes in the net, the
longest a player can be held (time they spend logged off does not count). If that spot is lava or the void,
they go back to where they last stood safely. A net they got out of still looks full; right-click
once to empty it.

## Unbreakable Upgrade

Makes any item with durability unbreakable: tools, swords, spears, armor, elytra, shields,
bows, tridents, maces, wolf armor and the rest (all 84 in 26.3).

1. **Craft the upgrade:** 1 netherite ingot in the middle, surrounded by 4 emerald blocks
   (above, below, left and right).

   ```
     E
   E N E      N = netherite ingot, E = block of emerald
     E
   ```

   Or `/function mobnet:give_upgrade`.
2. **Smithing table:** the upgrade in the template slot, your item in the next slot.
   The item comes out unbreakable and keeps its enchantments, name, dye and trims.
   The upgrade is used up.

Wear is frozen where it is, not repaired. The smithing table can't tell an item that is
already unbreakable (or a Mob Net) apart, so don't waste an upgrade on one.

To cover items added by a future update, rerun `tools/build_upgrade_recipes.py`
(instructions are at the top of the file).

## Gravestones

When you die, nothing drops. Your whole inventory, your armor, your offhand item and all
of your XP go into a gravestone where you died, with your name over it. The gravestone is
a 3D model from the resource pack: a mossy base and a headstone with a carved cross,
turned to face the way you were looking.

![Gravestone model and its three textures](docs/gravestone.png)

- You respawn holding a **Grave Compass** that points to the grave, and chat tells you its
  coordinates. Type `/trigger mobnet.graves` any time to list where all your graves are.
- **Punch the grave** to get everything back. Items return to the same slots and your armor
  goes back on. If a slot is already taken, that item drops at your feet. The compass
  disappears when you collect the grave.
- Only the player who died can open their grave. Graves never despawn, and explosions,
  lava and mobs can't destroy them.
- Items with Curse of Vanishing are destroyed, as in vanilla.
- If you die in lava, the grave goes to the closest spot within 8 blocks where you can
  reach it: an open block on solid ground, out of lava and water. If there is none (a big
  lava lake), it goes back to where you last stood safely.
- If you fall into the void, the grave goes back to where you last stood safely (the pack
  remembers that once a second). Failing that, it goes on top of that column, or, over
  empty void, at y 64 on a cobblestone block placed for it.
- Every grave is also backed up until its owner collects it. If a grave is ever lost, an
  operator can list the backups with `/data get storage mobnet:backup graves` and give one
  back with `/execute as <player> at @s run function mobnet:grave/recover {id:<id>}`.

The pack turns on the `keep_inventory` game rule so vanilla doesn't drop your items first.
It sets it in the overworld, the Nether and the End, because Paper servers keep a separate
copy of each game rule per dimension. If you remove the pack, run `/gamerule keep_inventory false`
in each dimension (e.g. `/execute in minecraft:the_nether run gamerule keep_inventory false`).

## Farming and other time savers

- **Right-click harvest.** Hold any hoe and right-click a fully grown crop: it drops its
  harvest and replants itself, using one seed from the drop. Works on wheat, carrots,
  potatoes, beetroot, nether wart and cocoa. Fortune on the hoe adds to the drop. Each
  harvest costs the hoe 1 durability (Unbreaking and the Unbreakable Upgrade count).
- **Silk Touch spawners.** Mine a spawner with Silk Touch to get a "Zombie Spawner" (or
  whichever mob it had). Place it and it spawns that mob again. Mining it gives no XP.
- **Silk Touch budding amethyst.** It drops itself, so amethyst farms can be moved.
- **XP bottles.** Hold empty glass bottles and sneak next to (or on top of) an enchanting
  table. They fill one by one with Bottles o' Enchanting, each costing 8 XP points. A
  thrown bottle gives back 3–11 XP (7 on average), so a little is lost.
- **Villagers restock every 5 minutes**, wherever they are, instead of twice a day at their
  job site. Restocking this way doesn't raise prices.
- **Trade Ledger.** Craft 1 emerald, 1 bread and 1 paper (shapeless) into a Trade Ledger.
  Right-click a villager or wandering trader with it to restock all its trades on the spot.
  The trade screen opens as usual: close it and open it again to see the restocked trades.
  A ledger has 16 uses and only loses one when something was actually restocked.

## Creepers and endermen

Mob griefing stays on, so villagers still harvest and plant crops. But:

- **Creeper explosions don't break blocks.** They still hurt you as normal: walls,
  armor and Blast Protection work as in vanilla. While any creeper is within 16 blocks
  of a player, the pack turns `mob_griefing` off, and turns it back on when none are.
  A creeper only explodes near a player, so its blast never breaks blocks. While it's
  off, other mobs can't grief either: villagers briefly stop farming and zombies can't
  break doors.
- **Endermen can't pick up blocks** (grass, dirt, sand, flowers, pumpkins and the rest).
  The pack empties the `minecraft:enderman_holdable` block tag.

The pack controls the `mob_griefing` game rule, so don't set it by hand while it's
installed.

## Happy ghasts

A happy ghast with a player on its back flies twice as fast as vanilla (`mobnet:fast`, +100% on
`flying_speed` and `movement_speed`, tag `mobnet.ridden`). A ghast with nobody on it stands still
(`mobnet:still`, -100% on both speeds, tag `mobnet.still`). The pack swaps the two as soon as a
rider gets on or off. To change the ridden speed, edit the `1` in
`data/mobnet/function/ghast/ride_on.mcfunction` (3 = 4x, 1 = 2x, 0.5 = 1.5x).

Happy ghasts can't suffocate inside blocks; everything else still hurts them. Each one wears a hidden
feather with the `mobnet:no_suffocation` enchantment in its boots slot, which is never drawn or
dropped. Enchantments only load when the world starts, so this needs a **restart**, not `/reload`.

## Guns

Six original guns with their own 3D models and sounds. Needs the resource pack, and a **restart** after
installing (new damage type).

![The six guns from the side, fitted with attachments, and in first person](docs/guns.png)

- **Shoot:** right-click; hold it for automatic guns. **Aim:** sneak (steadier, zooms in, slower walking).
- **Reload:** the swap-hands key (F), or pull the trigger on an empty gun. Switching to another slot cancels it.
- **Attachments:** hold the gun with an attachment in the other hand and press the swap-hands key.
  With shears in the other hand, the same key takes them all off. A pistol takes no scope or foregrip.
- **Headshots** do extra damage. Bullets go through wood, wool and glass at 60% strength per wall, and
  through plants, fences and leaves freely. They never break blocks.
- **Never hurt:** villagers, wandering traders, happy ghasts, allays and tamed pets (a pet still stops the bullet).
- **Other players** are safe unless an operator runs `/function mobnet:gun/pvp_on` (`pvp_off` to undo).
  Bullets then ignore teams.

| Gun | Type | Damage | Head | Shots/s | Trigger | Magazine | Reload | Reach |
|---|---|---|---|---|---|---|---|---|
| Kestrel | Pistol | 5 | x2 | 2.5 | click | 12 rounds | 1.5 s | 40 blocks |
| Hornet | Submachine gun | 3.5 | x1.6 | 4.0 | hold | 28 rounds | 2.1 s | 32 blocks |
| Vanguard | Assault rifle | 5.5 | x1.8 | 2.9 | hold | 24 rounds | 2.4 s | 64 blocks |
| Badger | Shotgun | 2.5 x 7 | x1.3 | 0.8 | click | 6 shells | 2.8 s | 16 blocks |
| Longreach | Marksman rifle | 12 | x2.2 | 0.7 | click | 8 rounds | 3.0 s | 96 blocks |
| Mammoth | Light machine gun | 5.5 | x1.5 | 2.5 | hold | 60 rounds | 5.5 s | 64 blocks |

Damage is in half-hearts. Recipes (top row / next row; I iron ingot, B iron block, L lever, P planks,
R redstone, D diamond, C chest):

| Gun | Crafting grid |
|---|---|
| Kestrel | `I I / L P` |
| Hornet | `I I I / R I L / . P .` |
| Vanguard | `I I I / R B L / P . I` |
| Badger | `I B I / P L P` |
| Longreach | `I B I / R D L / P . I` |
| Mammoth | `B I I / R B L / P I C` |

Shapeless: **24 Rounds** iron ingot + 3 iron nuggets (a 2x2 square, any arrangement); **10 Shells** iron ingot + paper;
**Red Dot Sight** glass pane + redstone + iron ingot; **Scope** spyglass + iron ingot;
**Suppressor** 2 iron ingots + any wool; **Foregrip** iron ingot + leather + stick.

To change damage, fire rate or anything else in the table, edit `GUNS` in `tools/build_guns.py` and run
`uv run --with pillow python3 tools/build_guns.py`. Guns players already own get the new stats.
The shapes are in `tools/gun_models.py` and the sounds in `tools/build_gun_sounds.py`;
`tools/preview_guns.py` draws them all to a PNG.

### Bedrock players (Geyser)

Geyser doesn't use the Java resource pack, so Bedrock players need their own files: flat pictures of the guns,
attachments, ammo, nets, Trade Ledger, Unbreakable Upgrade, backpack and Storage Remote, plus the gun sounds and the 3D gravestone.
On the server, copy three files from the release and restart:

- `mobnet-bedrock.mcpack` into `plugins/Geyser-Spigot/packs/`
- `mobnet-geyser-mappings.json` and `mobnet-geyser-blocks.json` into `plugins/Geyser-Spigot/custom_mappings/`

Bedrock has no swap-hands key: pull the trigger on an empty gun to reload. To fit an attachment, hold it and
move the gun into the off-hand slot in the inventory screen. All three files come from `tools/build_bedrock.py`.

## Christmas

Craftable decorations, treats and toys. Needs the resource pack. Every recipe is in the recipe book from the start;
operators can run `/function mobnet:xmas/give_all`.

![The Christmas items and the decorated tree](docs/christmas.png)

**Decorations** go where you right-click. Punch one to take it back. You can walk through them, they give light (except
presents), and one that just stands there runs no commands.

| Item | Recipe (top row / next row) | Notes |
|---|---|---|
| Christmas Tree | `. gold ingot .` / 3 spruce saplings / `redstone, spruce log, redstone` | 7 blocks tall, needs a 5-block-wide space. Take it down with shears |
| Star (gold, silver, red, blue, pink) | gold nuggets around glowstone dust; white, red, blue or pink dye in the top left corner for the others | Right-click a tree with one to change its top, or stand it anywhere |
| String Lights (2) | 3 string / `glowstone dust, redstone, glowstone dust` | Right-click two spots up to 16 blocks apart; punch either end |
| Wreath | leaves on four sides of red dye | On a wall |
| Stocking | `white wool` / `red wool` / 2 red wool | On a wall |
| Candy Cane Post (2) | `sugar, red dye` / `sugar` / `torch` | |
| Snow Globe | `. glass .` / `glass, snow block, glass` / 3 planks | Right-click to shake it |
| Nutcracker | `. red dye .` / `planks, torch, planks` / `planks . planks` | Right-click to crack a nut |
| Present (2) | `paper, string, paper` / `paper, red dye, paper` | See below |
| Gingerbread Block (8) | cocoa beans in the corners, wheat on the sides, sugar in the middle | A solid building block; mine it with a pickaxe |
| Gingerbread Slab (8) | `wheat, sugar, wheat` / `cocoa, wheat, cocoa` | |

**Presents:** put one down and right-click it with items to fill it (9 stacks). Sneak + right-click goes through the
players who are online, then "everyone". Only that player can open it, by right-clicking. You can punch it to get
everything back; nobody else can.

**Treats** (shapeless): Hot Cocoa (2) milk bucket + 2 cocoa beans + sugar, Speed for a minute; Eggnog (2) milk bucket + egg + sugar,
two extra hearts for 2 minutes; Gingerbread Man (4) 2 wheat + sugar + cocoa beans; Candy Cane (3) 2 sugar + red dye.

**To wear and play with:**
- **Santa Hat:** 3 red wool / `white wool . white wool`. Goes on your head.
- **Reindeer Antlers:** `stick . stick` / `stick, leather, stick`. Right-click your tamed, grown wolf or cat; shears take them off.
- **Sleigh Harness:** red harness with a gold ingot on all four sides. Gives a happy ghast a red nose and bells that jingle as it flies.
- **Throwable Ornament (8):** glass pane + red dye + gold nugget. Bursts into sparkles, hurts nobody.
- **Blizzard:** a snowball launcher that works like the other guns: `iron, snow block, iron` / `planks, lever, planks`.
  Its Packed Snowballs (32) are 2 snow blocks. They hurt nobody (blazes excepted) and slow monsters for 3 seconds.

**Bedrock players** see the decorations as 3D blocks, the Santa Hat as a 3D hat, and flat icons for the items. Differences: the tree is
made of decorated leaf blocks, string lights are separate clusters of bulbs, all stars are gold and all presents red once placed,
nutcrackers always face south, pets show a green collar instead of antlers, and the sleigh harness is a plain red harness.

How it works: a decoration is an item display with a click box, on top of an invisible `light` block. The light level
(0 to 15) says which decoration it is, and `mobnet-geyser-blocks.json` tells Geyser which 3D block to show for it. So
don't place `light` or `structure_void` blocks by hand: Bedrock players would see decorations there. Gingerbread is the
petrified oak slab with a new look. Models are in `tools/xmas_models.py`; after a change run `tools/build_xmas.py`,
`tools/build_bedrock.py` and `tools/preview_xmas.py` (the commands are at the top of each file).

## Femboy Kit

Turns a friend into a femboy: cat ears, a cozy pink hoodie, a skirt and striped thigh highs. Needs the resource pack.

![The outfit from the front and back, and the item icons](docs/femboy_kit.png)

- **Craft:** `string, pink dye, string` / 3 pink wool / `pink wool, black wool, pink wool`. It is in the recipe book from the start.
- **Use:** right-click another player to dress them, or sneak + right-click with nobody in front of you to dress yourself. Uses up the kit.
- **Armor is safe.** Whatever they wore moves into their inventory, and boots stay on. A piece stays on if their inventory
  is full or it has Curse of Binding.
- **Taking it off:** like any armor. The pieces are ordinary clothes with no protection, so they can be kept and worn again.

Bedrock players see the outfit too. Everything is generated by `tools/build_makeover.py`; run `tools/build_bedrock.py` after it.

## Happy ghast armour

Put any colour of harness in the middle of the crafting grid with plating around it. It goes on and comes
off like a normal harness, keeps its colour, never wears out, and protects like horse armour.

| Tier | Around the harness | Armour |
|---|---|---|
| Iron | iron ingot on all four sides | 5 |
| Diamond | diamond on all four sides | 11 |
| Netherite | netherite ingot below, diamonds on the other three | 19 |

A plated harness can be upgraded with the same recipes (the old plating is lost). Dyeing a plated harness
removes the plating, so dye it first. Generated by `tools/build_harness_armor.py`.

## Happy ghast ships

**Switched off since v1.10.0.** Ship blocks already placed stay where they are, but nothing follows a ghast. To turn
ships back on, remove the `#` before `function mobnet:ship/tick` in `data/mobnet/function/tick.mcfunction` and restart.
The rest of this section describes them when they are on.

Build on a happy ghast and the build flies with it. You can walk around on it while it flies.

- **First block:** hold a block, sneak, and look at the space beside an adult happy ghast. Sparkles
  mark the spot; right-click to place the block there. From then on, build onto it like normal.
- **What counts as the ship:** blocks a player places touching the ship join it. Blocks that were
  already there (the ground, a tree) never do, so landing on a hill and taking off again is fine.
  Doors, beds and tall plants join with both halves. Break a block and it leaves the ship.
- **The gap:** the ghast needs room to fly, so no ship blocks go within about a block of it
  (3 blocks either side of its centre and from 1 below it to 6 above). Riders sit in that space.
- **Size:** up to 256 blocks, within 12 blocks of the ghast sideways, 12 below and 14 above.
- **Flying:** the ship moves one block at a time as the ghast does. Chests keep their contents, and
  torches and levers stay on. Players, mobs and items standing on it are carried along.
- **Blocked:** if any block's next spot isn't empty (air, grass, flowers, snow), the ship stays put
  and the pilot sees "Your ship is blocked". It can't fly into water or lava.

How it works: each ship is a list of block offsets from its ghast's block position, in
`storage mobnet:ships`. When the ghast moves into another block, every listed block is moved
into a hangar (an always-loaded empty space at x,z 29999012, y 292 in the Overworld). Then each
one's new spot is checked, and the blocks are moved there with `clone ... strict` (or put back).
Ships need ghasts that hover in place when nobody rides them (see "Happy ghasts" above).

## The priest (optional plugin, Paper only)

One player is the server's priest. Only the names in `plugins/Priest/config.yml` can see or use these commands;
operators can't. Copy `Priest.jar` into the server's `plugins/` folder and restart.

| Command | What it does |
|---|---|
| `/bless <player>` | Regeneration II for 30 seconds |
| `/protection <player>` | Resistance II for 3 minutes |
| `/absolution <player>` | Removes negative potion effects |
| `/sanctify <player>` | Fire Resistance and Resistance for 5 minutes |
| `/divinefavor <player>` * | Luck and Haste for 10 minutes |
| `/holystrength <player>` * | Strength II for 2 minutes |
| `/pilgrimage <player>` | Speed II for 5 minutes, Saturation for 10 seconds |
| `/anoint <player>` | 4 extra absorption hearts for 2 minutes |
| `/exorcise <player>` | Removes negative effects and pushes undead mobs away for 10 seconds |
| `/miracle <player>` * | Fully restores health and hunger |
| `/benediction` | `/bless` for everyone within 15 blocks |
| `/consecrate` | No hostile mobs spawn within 32 blocks of the priest for 5 minutes |
| `/last rites <player>` * | One extra life, like a Totem of Undying, for 10 minutes |
| `/purgatory <player> [add\|remove\|set <points>]` | Shows or changes purgatory points |
| `/indulgence <player> minor\|greater\|plenary\|papal` | Sells an indulgence |
| `/church set <radius>`, `/church clear` | Marks the church grounds around the priest |

**Purgatory points** only change when the priest changes them.

| Points | Consequence |
|---|---|
| 0–24 | None |
| 25–49 | Can't receive the blessings marked * |
| 50–74 | Also Weakness for 2 minutes after respawning |
| 75–99 | Also kept off the church grounds |
| 100+ | Also sent to purgatory on death, until the points drop below 100 |

**Indulgences** are paid from the priest's inventory, so the player hands the price over first: Minor, 5 emeralds,
−5 points; Greater, 2 diamonds, −15; Plenary, 10 diamonds, −50; Papal Pardon, 2 netherite ingots, back to 0.

Build it with `python3 priest-plugin/build.py`; test it with `python3 tests/test_priest.py`.

## Bedrock menu (optional plugin, Paper only)

Bedrock players type `/menu`, or use the Menu book from `/menu item`, and tap instead of typing commands. It needs
Floodgate, and EssentialsX for homes and teleporting. Copy `BedrockMenu.jar` into `plugins/` and restart.

| Who | What they see |
|---|---|
| Everyone | Homes (go, set, delete), Teleport (ask to go to a player or bring one), teleport requests to accept or deny, Shops (with `Shop.jar`), Waystones (with `Waystones.jar`), Find my graves, Report a bug or idea (with `Feedback.jar`) |
| The priest | Also every priest command |
| Operators | Also teleport now, reports from players (with `Feedback.jar`), kick, ban, clear inventory, the net, upgrade and gun PvP functions, and a searchable list of all commands |

A button only shows if the player may use the command, and the command runs as if they had typed it. So regular players
need the EssentialsX permissions first. In the server console:

```
lp group default permission set essentials.home true
lp group default permission set essentials.sethome true
lp group default permission set essentials.delhome true
lp group default permission set essentials.tpa true
lp group default permission set essentials.tpahere true
lp group default permission set essentials.tpaccept true
lp group default permission set essentials.tpdeny true
```

This also lets Java players use those commands. Add `essentials.sethome.multiple` for more than one home each. LuckPerms
doesn't accept a Bedrock name such as `.Steve` in its commands: use a group, or the player's UUID.
Operator buttons go by the permission `bedrockmenu.admin`, which operators have.

Build it with `python3 menu-plugin/build.py`; test it with `python3 tests/test_menu.py`.

## Player shops (optional plugin, Paper only)

Players sell items to each other from a chest, for items. It works while the seller is offline. Copy `Shop.jar` into the
server's `plugins/` folder and restart. It needs no other plugin; with Floodgate, Bedrock players get their own forms.

- **Make a shop:** put down a single empty chest, hold what you're selling, look at the chest and type
  `/shop create <amount> <price> [currency]`. `/shop create 16 5 diamond` sells 16 for 5 diamonds; without a currency
  the price is in emeralds. Then right-click the chest to stock it.
- **Buy:** right-click someone's shop and click the green block. If you can't pay or have no room, nothing is taken.
- **Get paid:** the payment lands in the chest. If you were offline, you're told what sold when you next join.
- **Change it:** use `/shop create` on your own shop again. **Close it:** `/shop remove`, or break the chest.
- **Find shops:** `/shop list`, `/shop list 2` for the next page, or `/shop list bread` to search.
- **With GriefPrevention:** anyone can buy at a shop inside a claim, without any trust. Making a shop there needs the
  same trust as breaking the chest.
- **Learn how:** `/shop help` opens a step-by-step guide in a window, for Java and Bedrock. Each player gets one chat
  message pointing to it, the first time they join. On Java, `/shop` alone opens it too.
- **Bedrock:** `/shop` opens a menu to make a shop and browse what's for sale. Tapping a shop opens a form to buy, or to
  stock, change or close your own.

Only the owner can open or break a shop. Explosions, hoppers and copper golems leave it alone, and a chest on a ghast ship
can't be one. Operators (permission `shop.admin`) can remove any shop. A shop sells only items identical to the one it was
made with, so a worn or renamed sword doesn't count as stock for a new one. Only plain items count as payment.

Shops are listed in `plugins/Shop/shops.yml`; the goods and payments are in the chests. Build it with
`python3 shop-plugin/build.py`; test it with `python3 tests/test_shop.py`.

## Chest sorting (optional plugin, Paper only)

**Sneak and punch a chest to sort it.** One tap is enough, with anything in your hand. It works on single and double chests,
trapped chests, copper chests and barrels, for Java and Bedrock. Copy `ChestSort.jar` into the server's `plugins/` folder
and restart. It needs no other plugin.

- **Order:** the same kind of thing goes together (all logs, all ingots, all swords), then by name, then the least worn first.
- **Stacks:** only identical items are put together, up to their normal stack limit. Full Mob Nets, guns, and enchanted or
  named items keep everything they hold.
- **Breaking:** keep punching and the chest breaks as always. In creative mode, or with a tool that breaks it at once, it
  isn't sorted first.
- **Left alone:** a chest someone else has open, player shops (yours too), locked chests, and chests whose loot hasn't been
  generated yet. The text above your hotbar says why.
- **With GriefPrevention:** you can sort what you could open, so in someone's claim you need `/containertrust`.
- To stop someone from sorting, take away the permission `chestsort.use`, which everyone has by default.

It only runs when a block is punched, never every tick. Build it with `python3 sort-plugin/build.py`; test it with
`python3 tests/test_sort.py`.

## Backpacks (optional plugin, Paper only)

A backpack holds 27 stacks and stays in your inventory. Copy `Backpack.jar` into the server's `plugins/` folder and
restart. The icon needs the resource pack (and, for Bedrock, the new files for Geyser).

```
L S L
L C L      L = leather, S = string, C = chest
L L L
```

- **Open:** hold it and right-click, or type `/backpack` to open one from anywhere in your inventory. On chests, doors and
  other blocks you can use, sneak and right-click. In the off hand it opens when the main hand is empty.
- **When you die** it goes into your gravestone with everything in it, and comes back the same.
- **On the ground** fire, lava and explosions don't hurt it, and a full one never despawns. The void still takes it.
- **What doesn't fit:** backpacks, shulker boxes and bundles, or a Mob Net whose mob carries one. A backpack doesn't go in
  a shulker box or bundle either. Without this, one item could hold endless data. Items with an enormous amount of data
  (over 64,000 characters, such as a book with every page full) are refused too.
- Rename it in an anvil to tell several apart. They don't stack, and you can't move one while it is open.
- Operators: `/backpack give [player]` (permission `backpack.give`).

How it works: the contents are in the item itself, like a shulker box's, so chests, graves and restarts carry them along
and there is no file to keep or back up. Every change is written to the item within a tick, while the window is still open.
If you remove the plugin, backpacks keep their contents but can't be opened until it is back.

Build it with `python3 backpack-plugin/build.py`; test it with `python3 tests/test_backpack.py`.

## Waystones (optional plugin, Paper only)

Craftable travel points. Copy `Waystones.jar` into the server's `plugins/` folder and restart. It needs the resource pack, and for
Bedrock players Floodgate and the three Geyser files (see "Bedrock players" above), all from the same release as the jar.

![A waystone](docs/waystone.png)

- **Craft one:** `. amethyst shard .` / `stone bricks, ender pearl, stone bricks` / 3 stone bricks. It is in the recipe book.
- **Put it down** and give it a name. Everyone can then travel to it. To name it beforehand, rename the item in an anvil.
- **Travel:** type `/waystone`, tap Waystones in `/menu` on Bedrock, or right-click any waystone, and choose where to go.
  `/waystone go <name>` works too. Stand still for 3 seconds. It is free and works from anywhere, to any dimension.
- **Change yours:** right-click it to rename it or make it private. A private one is listed only for you, and only you can go there.
- **Take it back:** break it. The item keeps its name. Only its owner and operators can break one; explosions, pistons and mobs can't.
- **No travelling** while riding, inside a Mob Net or as a spectator, or within 10 seconds of a fight with a player or monster.
  Moving or getting hurt while you wait cancels the trip. Someone carrying a player in a Mob Net takes them along.
- **Safe arrival:** you arrive on solid ground right beside the waystone, never in a block, a liquid, fire or a trap, or over a drop.
  If there is no such spot, you stay where you are and are told why.
- **With GriefPrevention:** placing or breaking a waystone in a claim needs the same trust as any block. Travelling to one does not.

Each player can have 10. That, the 3 seconds and the 10 seconds are in `plugins/Waystones/config.yml`. Operators (permission
`waystones.admin`) have no limit, can change and break any waystone, and can use `/waystone give [player]`. No other permissions are needed.

A placed waystone is a mushroom stem with pores on all six sides, a block players have no use for, which the resource pack and Geyser draw
as a waystone. The list is in `plugins/Waystones/waystones.yml`. The model is in `tools/draw_waystone.py`; after a change run that,
`tools/build_bedrock.py` and `tools/package.py`. Build the plugin with `python3 waystone-plugin/build.py`; test it with
`python3 tests/test_waystones.py`.

## Storage Heart (optional plugin, Paper only)

One searchable window for your whole storage room, with crafting, like Terraria's Magic Storage mod. Copy `Storage.jar` into the
server's `plugins/` folder and restart. It needs the resource pack, and for Bedrock players Floodgate and the three Geyser files (see
"Bedrock players" above), all from the same release as the jar.

![The Storage Heart and the Storage Remote](docs/storage.png)

```
I C I                       . E .
C D C   Storage Heart       S C S   Storage Remote
I C I                       . B .
I = iron ingot, C = chest,  E = eye of ender, S = echo shard,
D = diamond                 C = compass, B = diamond block
```

- **Set it up:** put the Heart down and chests or barrels against it. Everything that touches those joins too, up to 128 (each half of
  a double chest counts; `max-containers` in `plugins/Storage/config.yml`). Ender chests and shulker boxes don't join.
- **Open it:** right-click the Heart. Equal items are added together. Click to take a stack, right-click for half.
- **Store:** shift-click your items, or use the hopper button to store everything except your hotbar, armour, backpacks and Mob Nets.
- **Find:** the spyglass searches names and enchantments; right-click it to see everything again. The comparator sorts by name or amount.
- **Craft:** the crafting table button shows what the stored items can make. Click to make it once, shift-click for a stack. Named,
  enchanted, damaged and other special items are never used up. Smelting, dyeing shulker boxes and the like are not in it.
- **Storage Remote:** right-click a Heart with it to link it, then right-click anywhere, in any dimension, or type `/storage`.
- **Who can use it:** anyone who can reach it, like a chest. Player shops, locked chests, loot chests nobody has opened, and chests in a
  claim you have no access to are left out.
- Operators: `/storage give [player] [heart|remote]` (permission `storage.give`).

The items stay in the chests: hoppers and opening a chest yourself work as always, and breaking the Heart or removing the plugin loses
nothing. Explosions, pistons and mobs can't break a Heart, but they can still break the chests. It does no work while nobody has it open.

A placed Heart is a brown mushroom block with pores on all six sides, drawn by the resource pack and Geyser. The models are in
`tools/draw_storage.py`; after a change run that, `tools/build_bedrock.py` and `tools/package.py`. Build the plugin with
`python3 storage-plugin/build.py`; test it with `python3 tests/test_storage.py`.

## Bug reports and ideas (optional plugin, Paper only)

Players report bugs and ask for features in the game, and each report becomes a GitHub issue. Copy `Feedback.jar` into the
server's `plugins/` folder and restart.

- **Send one:** type `/report`, or tap Report a bug or idea in `/menu` on Bedrock. `/report bug <text>` and `/report idea <text>`
  work too. The player gets a number, and a message in the game when it is closed.
- **Read them:** as issues, labelled `bug` or `enhancement`. In the game, operators (permission `feedback.admin`) type `/reports` to see
  the open ones, go to where one was made, or close it. Closing works both ways: the issue closes with it, and closing the
  issue on GitHub closes the report within 10 minutes. Close an issue as "not planned" and the player isn't told it was done.
- **What is public:** the text, Java or Bedrock, the dimension, the held item and this project's plugin versions. The player's name and
  coordinates stay on the server, in `plugins/Feedback/reports.json`. Players are told that what they write is public.
- **Limits:** one report every 2 minutes and 10 a day for each player. Take away `feedback.report` to stop someone.

**Token:** make a [fine-grained token](https://github.com/settings/personal-access-tokens/new) for this repository only, with read and
write access to Issues, and put it in `plugins/Feedback/token.txt`. It works without a restart. Without a token, or while GitHub can't be
reached, reports wait on the server and are sent later. The repository and the limits are in `plugins/Feedback/config.yml`.

Build it with `python3 feedback-plugin/build.py`; test it with `python3 tests/test_feedback.py`, which posts nothing.

## Villager breeding and growing up

Villagers breed again after half the vanilla wait (about 2.5 minutes instead of 5), and baby
villagers grow up in half the time (about 10 minutes instead of 20). Every second the pack moves
each villager's `Age` 20 ticks further toward 0 than vanilla does: the breeding cooldown (positive
`Age`) shrinks faster and a baby's growth (negative `Age`) advances faster. To change it, edit the
`20` in `data/mobnet/function/villager/breed_one.mcfunction` (20 = twice as fast, 40 = three times).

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
- The Trade Ledger is paper with `max_damage` 16. The same advancement sees the click; a
  short ray from the player's eyes finds the villager, and every `Offers.Recipes[].uses`
  is set to 0.
- The mob's data is saved in the net's `custom_data`, without UUID, position or motion,
  and the mob is removed. Release summons it again with that data.
- The full net stores the mob id (e.g. `minecraft:pig`) as `custom_model_data` string 0;
  the resource pack's `items/net_full.json` picks the sprite from it, with a generic
  critter as fallback.
- Leads attached to a caught mob are lost.
- Gravestones: a `deathCount` score spots the death on the same tick. With `keep_inventory`
  on, the dead player still holds everything, so `Inventory`, `equipment` and XP are copied
  into a marker entity and the player is cleared. The grave is an item display showing
  the `mobnet:gravestone` model (plus, for Bedrock, an invisible armor stand wearing it, because Geyser
  drops item displays; Java shows nothing for that one), and an interaction entity records the punch; `execute on attacker` finds the player.
  Items go back through a temporary item display with `item replace ... from entity`.
  Grave keys in `mobnet:tmp` all start with `g` (`g`, `gcur`, `gslot`, `gwork`): the Mob Net
  writes a string to `mobnet:tmp slot`, and in v1.6.1 and earlier the grave reused that key,
  so after anyone had used a net every main-inventory item in a grave was lost.
- Right-click harvest: crops send no click event, so while a player holds a hoe, a ray
  from their eyes finds the ripe crop they look at and puts an invisible interaction entity
  on it. The box is 1.1 blocks across: the client only clicks an entity that is strictly
  closer than the block behind it, and a full-grown crop fills its block, so an exact 1×1×1
  box lost every click to the crop (v1.6.1 and earlier).
- Silk Touch spawners: 26.3 lets only operators place a spawner that carries block data, so
  the dropped item carries the mob in `custom_data`. A `placed_block` advancement for each
  mob (generated by `tools/build_spawner_data.py`) writes it into the new spawner.

## Tests

`tests/run_tests.py` starts a real 26.3 server with this datapack and connects bot players
(`tests/mcbot.py`, a minimal client) that click, place blocks, sneak and die like a player.
It checks every feature end to end: gravestones in all three dimensions (including after
someone used a Mob Net), grave backups, right-click harvest (including whether a real
client would click the box), Silk Touch spawners and budding amethyst, XP bottles, villager
restocks, the Trade Ledger, creepers, endermen, the Mob Net, guns, happy ghasts in walls, happy ghast armour and ships (a bot
builds on a ghast, flies it, and a second bot rides along on the deck).

```sh
python3 tests/run_tests.py                     # vanilla server
python3 tests/run_tests.py --server both       # vanilla and Paper
python3 tests/run_tests.py --server paper --plugins ~/my-plugins   # with your plugin jars
python3 tests/run_tests.py -k grave            # only tests whose name contains "grave"
```

Set `TEST_PORT_OFFSET=1` (2, 3, ...) to run several at once, each on its own ports.

It needs Java 25. The first run downloads the server jar into `tests/.cache/`.

## Editing the sprites

The sprites are drawn by code. Faces live in `tools/mob_faces.py` (a 6×6 template per
mob type, plus colours). After changing them, rebuild the resource pack:

```sh
uv run --with pillow python tools/build_resourcepack.py
uv run --with pillow python tools/draw_gravestone.py   # gravestone model + textures
python3 tools/package.py   # zips both packs into dist/ and prints the SHA-1s
```

A changed resource pack needs a new release and a new `resource-pack-sha1`.
