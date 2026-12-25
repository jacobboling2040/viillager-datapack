"""End-to-end checks for the Storage Heart, with real (bot) players on a real Paper server.

fake-floodgate/ stands in for Floodgate (see test_menu.py): players whose name starts with a dot are Bedrock players.

    python3 storage-plugin/build.py && python3 shop-plugin/build.py && python3 tests/test_storage.py [-k name,name] [--plugins DIR]

DIR holds the Floodgate, EssentialsX and LuckPerms jars, and GriefPrevention, which the claim test needs (tests/.cache/plugins
unless you give another). TEST_PORT_OFFSET=1 (2, 3, ...) lets several runs go side by side.
"""
import argparse
import random
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import PLAYER_ACTION, Bot, block_pos, varint, wait_for  # noqa: E402
from run_tests import EYE, Failed, look_rotation, recipe_item  # noqa: E402
from server import PORT, ROOT, Server  # noqa: E402
from test_menu import fake_floodgate  # noqa: E402
from test_shop import ShopCtx, restart  # noqa: E402

Y = -60
HEART = "brown_mushroom_block[down=false,east=false,north=false,south=false,up=false,west=false]"
SEARCH, SORT, CRAFT, STORE, PREVIOUS, NEXT = 46, 47, 49, 50, 45, 53
MAIN, HOTBAR = 54, 81  # where the player's own slots start in the window
SHIFT, DOUBLE = 1, 6  # kinds of click
NETHER = "minecraft:the_nether"
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class Viewer(Bot):
    """A bot that remembers the packets with texts it was sent lately."""

    def __init__(self, name):
        self.seen = []
        super().__init__(name, port=PORT)

    def _play(self, pid, d):
        if len(d) < 200_000 and (b"Stored" in d or b"storage" in d or b"torage" in d or b"inventory" in d or b"chests" in d or b"away" in d
                                 or b"found" in d or b"Page" in d or b"enough" in d or b"remote" in d or b"Uses" in d):
            self.seen.append(d)
        super()._play(pid, d)


class Stores(ShopCtx):
    def at(self, bot, x, z=0, dim="minecraft:overworld"):
        bot.close_screen()
        yaw, pitch = look_rotation((x + .5, Y + EYE, z - 1.5), (x + .5, Y + .5, z + .5))
        self.r(f"execute in {dim} run {self.tp} {bot.name} {x + .5} {Y} {z - 1.5} {yaw} {pitch}")
        time.sleep(.4)

    def heart(self, x, *blocks, z=0, bot=None):
        """A Heart at x z put down by the bot, and blocks beside it: (dx, dy, block)."""
        bot = bot or self.ann
        self.r(f"fill {x - 2} {Y} {z} {x + 6} {Y + 3} {z} air")
        self.at(bot, x, z)
        self.r(f"clear {bot.name}")
        self.srv.rcon(f"storage:storage give {bot.name}")
        bot.hold(0)
        time.sleep(.2)
        bot.place(x, Y - 1, z, "up")
        self.expect("the heart stands", f"execute if block {x} {Y} {z} {HEART}")
        for dx, dy, block in blocks:
            self.r(f"setblock {x + dx} {Y + dy} {z} {block}")
        self.r(f"clear {bot.name}")

    def fill(self, x, slot, item, dy=0, z=0):
        out = self.r(f"item replace block {x} {Y + dy} {z} container.{slot} with {item}")
        self.check(f"put {item[:40]} in", "Replaced" in out, out)

    def use(self, bot, x, z=0):
        self.at(bot, x, z)
        bot.screen = None
        bot.seen.clear()
        bot.place(x, Y, z, "north")

    def open(self, bot, x, z=0):
        self.use(bot, x, z)
        self.check("the window opens", wait_for(lambda: bot.screen, 4), bot.seen[-2:])
        time.sleep(.3)

    def saw(self, what, text, bot=None, timeout=4):
        bot = bot or self.ann
        self.check(what, wait_for(lambda: any(text.encode() in d for d in list(bot.seen)), timeout), bot.seen[-2:])

    def unseen(self, what, text, bot=None):
        bot = bot or self.ann
        self.check(what, not any(text.encode() in d for d in list(bot.seen)), text)

    def tap(self, slot, button=0, mode=0, bot=None):
        self.click(bot or self.ann, slot, button, mode)

    def has(self, item, n, bot=None):
        bot = bot or self.ann
        got = self.count(bot, item)
        self.check(f"{bot.name} has {n} {item[:40]}", got == n, got)

    def held_in(self, item, *spots, z=0):
        """How many of an item these (x, dy) blocks hold."""
        n = 0
        for x, dy in spots:
            m = re.search(r"count: (\d+)", self.r(f"execute if items block {x} {Y + dy} {z} container.* {item}"), re.I)
            n += int(m[1]) if m else 0
        return n

    def search(self, text, bot=None):
        bot = bot or self.ann
        bot.dialog = None
        self.tap(SEARCH, bot=bot)
        self.check("asked what to search", wait_for(lambda: bot.dialog, 3))
        bot.screen = None
        bot.seen.clear()
        self.say(f"storage search {text}", bot)
        self.check("the window is back", wait_for(lambda: bot.screen, 4), bot.seen[-2:])
        time.sleep(.3)


@test
def join_and_take(c):
    # a barrel on the heart, a chest on that, a copper chest beside; a double chest; an ender chest leads nowhere
    c.heart(0, (0, 1, "barrel"), (0, 2, "chest"), (1, 2, "copper_chest"), (1, 0, "chest[facing=north,type=right]"),
            (2, 0, "chest[facing=north,type=left]"), (-1, 0, "ender_chest"), (-2, 0, "chest"))
    for x, dy in ((0, 1), (0, 2), (1, 2), (1, 0), (2, 0), (-2, 0)):
        c.fill(x, 5, "cobblestone 64", dy)
    c.fill(2, 6, "ender_pearl 16")
    c.open(c.ann, 0)
    c.saw("one pile of what five blocks hold", "Stored: 320")
    c.saw("how much is joined", "5 chests and barrels joined")
    c.tap(0)
    c.has("cobblestone", 64)
    c.tap(0, 1)
    c.has("cobblestone", 96)
    c.tap(1)
    c.has("ender_pearl", 16)
    c.check("it came out of the chests", c.held_in("cobblestone", (0, 1), (0, 2), (1, 2), (1, 0), (2, 0)) == 224)
    c.check("the chest that isn't joined is untouched", c.held_in("cobblestone", (-2, 0)) == 64)
    c.tap(1)
    c.tap(30)
    c.tap(0, 0, DOUBLE)
    c.has("*", 112)
    c.r("give Ann dirt 2304")
    c.tap(0)  # half a stack of room is left
    c.check("only what fits", c.count(c.ann, "cobblestone") == 128, c.count(c.ann, "cobblestone"))
    c.tap(0)
    c.saw("a full inventory is told", "Your inventory is full")
    c.check("and nothing is lost", c.held_in("cobblestone", (0, 1), (0, 2), (1, 2), (1, 0), (2, 0)) + c.count(c.ann, "cobblestone") == 320)
    c.r("kill @e[type=item]")


@test
def store(c):
    c.heart(10, (1, 0, "barrel"), (2, 0, "barrel"))
    c.fill(12, 3, "stone 60")
    c.open(c.ann, 10)
    c.r("item replace entity Ann container.0 with stone 10")
    c.r("item replace entity Ann container.1 with diamond_sword[enchantments={sharpness:5},custom_name=\"Biter\",damage=17]")
    c.tap(HOTBAR, 0, SHIFT)
    c.check("on top of the pile that is there", c.held_in("stone", (12, 0)) == 64 and c.held_in("stone", (11, 0)) == 6)
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.check("special items keep everything", c.held_in('diamond_sword[enchantments={sharpness:5},custom_name="Biter",damage=17]', (11, 0), (12, 0)) == 1)
    c.has("*", 0)
    c.r("item replace entity Ann container.0 with dirt 9")
    c.tap(HOTBAR)
    c.tap(20, 1)
    c.check("right-click with the cursor stores one", c.held_in("dirt", (11, 0), (12, 0)) == 1)
    c.tap(20)
    c.check("a click the rest", c.held_in("dirt", (11, 0), (12, 0)) == 9)
    c.has("*", 0)

    net = recipe_item("mob_net")
    c.srv.rcon("storage:storage give Ann remote")
    for slot, item in ((1, "gold_ingot 5"), (9, "gold_ingot 5"), (20, "gold_ingot 5"), (21, net), (22, 'trial_key[item_model="mobnet:backpack"]')):
        c.r(f"item replace entity Ann container.{slot} with {item}")
    c.r("item replace entity Ann armor.head with gold_block")
    c.r("item replace entity Ann container.23 from entity Ann container.0")
    c.tap(STORE)
    c.check("store all: the main inventory", c.held_in("gold_ingot", (11, 0), (12, 0)) == 10)
    c.saw("says how many", "Stored 10 items")
    c.has("gold_ingot", 5)
    c.has("gold_block", 1)
    c.has("carrot_on_a_stick", 1)
    c.has("trial_key", 3)

    for x in (11, 12):
        for i in range(27):
            c.r(f"item replace block {x} {Y} 0 container.{i} with dirt 64")
    c.r(f"item replace block 12 {Y} 0 container.26 with dirt 60")
    c.r("clear Ann")
    c.r("item replace entity Ann container.0 with dirt 10")
    c.r("item replace entity Ann container.1 with diamond 3")
    c.tap(HOTBAR, 0, SHIFT)
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.saw("full is told", "The storage is full")
    c.has("dirt", 6)
    c.has("diamond", 3)


@test
def search_and_sort(c):
    c.heart(20, (1, 0, "barrel"), (2, 0, "barrel"), (3, 0, "barrel"))
    c.fill(21, 0, "apple 3")
    c.fill(21, 1, "zombie_head 7")
    c.fill(21, 2, "enchanted_book[stored_enchantments={mending:1}]")
    c.fill(21, 3, "iron_ingot 5")
    c.open(c.ann, 20)
    c.search("mending")
    c.saw("finds an enchantment", "Search: mending")
    c.tap(0)
    c.has("enchanted_book", 1)
    c.search("INGOT ir")
    c.tap(0)
    c.has("iron_ingot", 5)
    c.search("nosuchthing")
    c.tap(0)
    c.has("*", 6)
    c.tap(SEARCH, 1)  # everything again
    c.tap(SORT)  # the most first
    c.tap(0)
    c.has("zombie_head", 7)
    c.tap(SEARCH)
    c.say("storage back", c.ann)
    c.check("cancelling comes back", wait_for(lambda: c.ann.screen, 3))
    c.ann.close_screen()
    # pages: 27 + 27 kinds
    c.r("clear Ann")
    for i in range(54):
        c.r(f"item replace block {22 + i // 27} {Y} 0 container.{i % 27} with paper[custom_name=\"n{i:02}\"]")
    c.r(f"data remove block 21 {Y} 0 Items")
    c.open(c.ann, 20)
    c.saw("two pages", "Page 1 of 2")
    c.tap(NEXT)
    c.tap(8)
    c.has('paper[custom_name="n53"]', 1)
    c.tap(8)
    c.has("*", 1)
    c.tap(PREVIOUS)
    c.tap(0)
    c.has('paper[custom_name="n00"]', 1)


@test
def bedrock(c):
    c.heart(20, (1, 0, "barrel"), z=10)
    c.fill(21, 0, "apple 3", z=10)
    c.fill(21, 1, "bread 4", z=10)
    c.r("clear .Bed")
    c.open(c.bed, 20, 10)
    c.tap(SEARCH, bot=c.bed)
    c.form(c.bed, "Search the storage")
    c.bed.screen = None
    c.answer(c.bed, ["bread"])
    c.check("the window is back", wait_for(lambda: c.bed.screen, 4))
    time.sleep(.3)
    c.tap(0, bot=c.bed)
    c.has("bread", 4, c.bed)


@test
def crafting(c):
    c.heart(30, (1, 0, "barrel"))
    c.fill(31, 0, "oak_log 20")
    c.fill(31, 1, 'oak_log[custom_name="Keep"] 1')
    c.open(c.ann, 30)
    c.tap(CRAFT)
    c.search("oak planks")
    c.saw("what it uses", "1 Oak Log")
    c.tap(0)
    c.has("oak_planks", 4)
    c.tap(0, 0, SHIFT)
    c.has("oak_planks", 68)
    c.check("logs were used", c.held_in("oak_log", (31, 0)) == 4)
    for _ in range(5):
        c.tap(0)
    c.has("oak_planks", 80)  # the first 4, 64 and three logs' worth
    c.check("the named log is safe", c.held_in("oak_log", (31, 0)) == 1 and c.held_in('oak_log[custom_name="Keep"]', (31, 0)) == 1)

    c.ann.close_screen()
    c.r("clear Ann")
    c.r(f"data remove block 31 {Y} 0 Items")
    for i, item in enumerate(("milk_bucket", "milk_bucket", "milk_bucket", "sugar 2", "egg", "wheat 3")):
        c.fill(31, i, item)
    c.open(c.ann, 30)
    c.tap(CRAFT)
    c.search("cake")
    c.tap(0)
    c.has("cake", 1)
    c.check("the buckets come back", c.held_in("bucket", (31, 0)) == 3 and c.held_in("*", (31, 0)) == 3, c.r(f"data get block 31 {Y} 0 Items"))

    # its own recipes, a recipe with a choice of planks, and one with special data from the datapack
    c.ann.close_screen()
    c.r("clear Ann")
    for i, item in enumerate(("iron_ingot 4", "chest 4", "diamond", "ender_eye", "echo_shard 2", "compass", "diamond_block", "oak_planks 3", "birch_planks 5",
                              "string 3", "stick")):
        c.fill(31, i, item)
    for name, made in (("storage heart", 'brown_mushroom_block[item_model="mobnet:storage_heart"]'), ("storage remote", 'trial_key[item_model="mobnet:storage_remote"]'),
                       ("mob net", 'carrot_on_a_stick[item_model="mobnet:net"]')):
        c.open(c.ann, 30)
        c.tap(CRAFT)
        c.search(name)
        c.tap(0)
        c.has(made, 1)
    c.open(c.ann, 30)
    c.tap(CRAFT)
    c.search("barrel")  # 6 planks and slabs: not possible
    c.tap(0)
    c.has("barrel", 0)


@test
def remote(c):
    c.heart(40, (1, 0, "barrel"))
    c.fill(41, 0, "emerald 64")
    c.fill(41, 1, "emerald 64")
    c.at(c.ann, 40)
    c.srv.rcon("storage:storage give Ann remote")
    c.ann.hold(0)
    c.ann.seen.clear()
    c.ann.look(0, -60)
    time.sleep(.2)
    c.ann.use_item()
    c.saw("a new one says how to link it", "Right-click a Storage Heart with this first")
    c.at(c.ann, 40)
    c.ann.screen = None
    c.ann.place(40, Y, 0, "north")
    c.ann.use_item()  # a real client sends this too
    c.saw("it links", "Linked.")
    time.sleep(.5)
    c.check("and does not open yet", c.ann.screen is None)
    for where, dim in ((3000, "minecraft:overworld"), (0, NETHER)):
        c.r(f"execute in {dim} run forceload add {where} 0")
        time.sleep(1)
        c.r(f"execute in {dim} run fill {where - 2} 99 -2 {where + 2} 102 2 air")
        c.r(f"execute in {dim} run fill {where - 2} 99 -2 {where + 2} 99 2 stone")
        c.r(f"execute in {dim} run {c.tp} Ann {where} 100 0 0 -60")
        c.r("forceload remove all")
        for b in (c.bob, c.bed):
            c.r(f"execute in minecraft:overworld run {c.tp} {b.name} 3000 100 1")
        c.check("the storage is not loaded any more", wait_for(lambda: not c.passes(f"execute if loaded 40 {Y} 0"), 40, 1))
        c.ann.screen = None
        c.ann.use_item()
        c.check(f"it opens from {dim}", wait_for(lambda: c.ann.screen, 8), c.ann.seen[-2:])
        time.sleep(.3)
        before = c.count(c.ann, "emerald")
        c.tap(0)
        c.has("emerald", before + 64)
        c.expect("the chunk is loaded meanwhile", f"execute if loaded 40 {Y} 0")
        c.ann.close_screen()
        c.check("and let go afterwards", wait_for(lambda: not c.passes(f"execute if loaded 40 {Y} 0"), 40, 1))
    # without the remote in hand
    c.ann.use_item()
    wait_for(lambda: c.ann.screen, 8)
    c.r("item replace entity Ann container.10 with emerald 7")
    c.r("item replace entity Ann container.0 with air")
    c.ann.seen.clear()
    c.tap(MAIN + 1, 0, SHIFT)
    c.saw("no remote, no storage", "You need the remote")
    c.has("emerald", 135)
    c.r("forceload add -16 -16 128 80")
    time.sleep(1)


@test
def changes_while_open(c):
    c.heart(50, (1, 0, "barrel"), (2, 0, "barrel"))
    c.fill(51, 0, "gold_ingot 10")
    c.fill(52, 0, "gold_ingot 10")
    c.open(c.ann, 50)
    c.r(f"setblock 52 {Y} 0 air")
    c.tap(0)
    c.has("gold_ingot", 10)
    c.r(f"item replace block 51 {Y} 0 container.3 with emerald 9")
    c.saw("others' changes show up", "Stored: 9")
    c.r(f"{c.tp} Ann 50 {Y} 30")
    c.r("clear Ann")
    c.ann.seen.clear()
    c.tap(0)
    c.has("*", 0)
    c.saw("too far", "You are too far away")
    c.open(c.ann, 50)
    c.r(f"setblock 50 {Y} 0 air")
    c.tap(0)
    c.has("*", 0)
    c.saw("no heart, no window", "That Storage Heart is gone")
    # an ordinary block of the same kind is no heart
    c.r(f"setblock 54 {Y} 0 {HEART}")
    c.use(c.ann, 54)
    time.sleep(.5)
    c.check("only a real heart opens", c.ann.screen is None)


@test
def two_players_at_once(c):
    """Both click everywhere for a while. Nothing may appear or disappear."""
    c.heart(60, (1, 0, "barrel"), (2, 0, "chest"), (0, 1, "barrel"))
    c.r("clear Bob")
    c.r("kill @e[type=item]")
    kinds = {"cobblestone": 640, "diamond": 70, "ender_pearl": 40, "wooden_sword": 3}
    for i in range(10):
        c.fill(61, i, "cobblestone 64")
    c.fill(62, 0, "diamond 64")
    c.fill(62, 1, "diamond 6")
    c.fill(60, 0, "ender_pearl 16", 1)
    c.fill(60, 1, "ender_pearl 16", 1)
    c.fill(60, 2, "ender_pearl 8", 1)
    for i in range(3):
        c.fill(60, 5 + i, "wooden_sword", 1)
    c.open(c.ann, 60)
    c.open(c.bob, 60)
    pick = random.Random(7)
    for step in range(500):
        bot = pick.choice((c.ann, c.bob))
        slot = pick.choice((0, 0, 1, 2, 3, STORE, SORT, pick.randrange(54, 90), pick.randrange(54, 90), pick.randrange(9)))
        mode, button = pick.choice(((0, 0), (0, 1), (SHIFT, 0), (SHIFT, 1), (DOUBLE, 0), (2, 0), (2, 40), (3, 2)))
        bot._send(18, varint(bot.screen) + varint(0) + slot.to_bytes(2, "big") + bytes([button]) + varint(mode) + varint(0) + b"\0")
        time.sleep(.012)
    time.sleep(1)
    c.ann.close_screen()
    c.bob.close_screen()
    time.sleep(.5)
    moved = 0
    for kind, n in kinds.items():
        carried = c.count(c.ann, kind) + c.count(c.bob, kind)
        moved += carried
        got = carried + c.held_in(kind, (61, 0), (62, 0), (60, 1))
        c.check(f"still {n} {kind}", got == n, got)
    c.check("nobody has a button or a copy", c.count(c.ann, "*") + c.count(c.bob, "*") == moved, moved)
    c.expect("nothing on the ground", "execute unless entity @e[type=item]")
    c.r("clear Bob")


@test
def left_out(c):
    # a locked chest, a loot chest, and what is behind them
    c.heart(70, (1, 0, 'barrel{lock:{items:"stick"}}'), (-1, 0, 'chest{LootTable:"minecraft:chests/simple_dungeon"}'), (0, 1, "barrel"))
    c.fill(70, 0, "bread 2", 1)
    c.open(c.ann, 70)
    c.saw("only the barrel", "1 chests and barrels joined")
    c.check("the loot is still to come", c.passes(f"execute if data block 69 {Y} 0 LootTable"))
    c.ann.close_screen()
    # a shop
    c.heart(80, (0, 1, "barrel"))
    c.r(f"setblock 81 {Y} 0 chest")
    c.r("clear Bob")
    c.stand(c.bob, 81)
    c.hold(c.bob, "oak_log")
    c.say("shop create 1 1 diamond", c.bob)
    c.told("a shop beside it", "Your shop is ready", c.bob)
    c.fill(81, 0, "oak_log 64")
    c.fill(80, 0, "bread 1", 1)
    c.open(c.ann, 80)
    c.saw("the shop is not joined", "1 chests and barrels joined")
    c.tap(1)
    c.has("*", 0)
    c.ann.close_screen()
    c.heart(90)
    c.use(c.ann, 90)
    c.saw("a heart alone says what to do", "Put chests or barrels against")


@test
def break_and_blast(c):
    c.heart(100, (1, 0, "barrel"))
    if "GriefPrevention" not in c.srv.rcon("bukkit:plugins"):
        c.r(f"{c.tp} Ann 100 {Y} 40")
        time.sleep(.5)
        c.r(f"summon tnt 100 {Y} -2 {{fuse:1}}")
        time.sleep(1)
        c.check("a blast leaves it", c.passes(f"execute if block 100 {Y} 0 {HEART}"))
    c.r(f"setblock 101 {Y} 0 air")
    c.r(f"setblock 101 {Y} 0 barrel")
    c.fill(101, 0, "bread 2")
    c.r("kill @e[type=item]")
    c.at(c.ann, 100)
    for action, wait in ((0, 1.5), (3, .5)):
        c.ann.seq += 1
        c.ann._send(PLAYER_ACTION, varint(action) + block_pos(100, Y, 0) + b"\2" + varint(c.ann.seq))
        time.sleep(wait)
    time.sleep(1)
    c.check("it breaks", c.passes(f"execute if block 100 {Y} 0 air"))
    lying = c.r('execute if entity @e[type=item,nbt={Item:{components:{"minecraft:item_model":"mobnet:storage_heart"}}}]')
    c.check("and drops itself", c.count(c.ann, 'brown_mushroom_block[item_model="mobnet:storage_heart"]') + ("passed" in lying) == 1, lying)
    c.check("and no mushrooms", c.count(c.ann, "brown_mushroom") == 0 and c.passes('execute unless entity @e[type=item,nbt={Item:{id:"minecraft:brown_mushroom"}}]'))
    c.check("the items stay in the barrel", c.held_in("bread", (101, 0)) == 2)
    c.r("kill @e[type=item]")


@test
def grief_prevention(c):
    if "GriefPrevention" not in c.srv.rcon("bukkit:plugins"):
        print("  (GriefPrevention is not installed: --plugins has no jar)")
        return
    c.srv.rcon("griefprevention:adjustbonusclaimblocks Ann 1000")
    c.heart(60, (1, 0, "barrel"), z=60)
    c.fill(61, 0, "bread 5", z=60)
    c.at(c.ann, 60, 60)
    c.r("item replace entity Ann weapon.mainhand with golden_shovel")
    c.ann.hold(0)
    time.sleep(.3)
    c.say("claim 5", c.ann)
    claims = c.srv.dir / "plugins/GriefPreventionData/ClaimData"
    c.check("the land is claimed", wait_for(lambda: list(claims.glob("[0-9]*.yml")), 5), c.ann.messages)
    c.r("clear Bob")
    c.use(c.bob, 60, 60)
    c.saw("a stranger can't look inside", "You may not open the chests here", c.bob)
    c.check("no window", c.bob.screen is None)
    c.r("clear Ann")
    c.open(c.ann, 60, 60)
    c.tap(0)
    c.has("bread", 5)


@test
def big_storage(c):
    """128 full barrels of different things, seen from the crafting page, must not slow the server down."""
    c.heart(20, z=30)
    c.r(f"fill 21 {Y} 30 28 {Y + 3} 34 barrel")  # 160, of which 128 join
    for n in range(160):
        x, y, z = 21 + n % 8, Y + n // 8 % 4, 30 + n // 32
        items = [f'{{Slot:{i}b,id:"minecraft:{("oak_log", "iron_ingot", "stick", "string", "diamond")[(i + n) % 5]}",count:{1 + i}' +
                         (f',components:{{"minecraft:damage":{n * 27 + i},"minecraft:max_stack_size":64}}' if i % 3 == 0 else "") + "}" for i in range(27)]
        for i in range(0, 27, 9):  # RCON takes no long commands
            c.r(f"data merge storage test:items {{part:[{','.join(items[i:i + 9])}]}}")
            c.r(f"data modify block {x} {y} {z} Items append from storage test:items part[]")
    c.open(c.ann, 20, 30)
    c.saw("the limit", "128 chests and barrels joined")
    c.saw("is told", "only this many can join")
    c.tap(CRAFT)
    time.sleep(3)
    c.r("tick query")
    time.sleep(1)
    out = c.r("tick query")
    print("  with a big storage open:", re.sub(r"\s+", " ", out)[:300])
    c.check("the longest ticks are short", float(re.search(r"P99: ([\d.]+)", out)[1]) < 50, out)


@test
def after_a_restart(c):
    c.heart(110, (1, 0, "barrel"))
    c.fill(111, 0, "bread 5")
    for b in (c.ann, c.bob, c.bed):
        b.close()
    c.restart()
    c.r = c.srv.rcon
    c.ann, c.bob, c.bed = (Viewer(n) for n in ("Ann", "Bob", ".Bed"))
    time.sleep(5)
    c.r("clear Ann")
    c.open(c.ann, 110)
    c.tap(0)
    c.has("bread", 5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of plugin jars")
    ap.add_argument("--no-others", action="store_true", help="without any other plugin: the Java tests must pass on their own")
    a = ap.parse_args()
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        plugins = [ROOT / "dist/Storage.jar"]
        if not a.no_others:
            plugins += [ROOT / "dist/Shop.jar", ROOT / "dist/ChestSort.jar", ROOT / "dist/Backpack.jar", Path(tmp) / "FakeFloodgate.jar"]
            fake_floodgate(a.plugins, plugins[-1])
            plugins += [p for n in ("EssentialsX", "LuckPerms", "GriefPrevention") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1]]
        srv = Server("paper", plugins)
        try:
            srv.start()
            for command in ("forceload add -16 -16 128 80", "gamerule spawn_mobs false", "gamerule random_tick_speed 0"):
                srv.rcon(command)
            bots = {n: Viewer(b) for n, b in dict(ann="Ann", bob="Bob", bed=".Bed").items()}
            time.sleep(5)  # EssentialsX protects players who just joined
            for fn in TESTS:
                if not any(k in fn.__name__ for k in a.k.split(",")) or a.no_others and fn.__name__ in ("bedrock", "left_out"):
                    continue
                c = Stores(srv, bots["ann"], bots["bob"])
                vars(c).update(bots)
                c.restart = lambda: restart(srv)
                err = None
                try:
                    fn(c)
                except Failed as e:
                    err = str(e)
                bots = {n: getattr(c, n) for n in bots}
                failed += bool(err)
                print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err[:900]}" if err else ""), flush=True)
            log = "".join(f.read_text(errors="replace") for f in srv.dir.glob("out*.log"))
            bad = [l for l in log.splitlines() if "[Storage]" in l and ("ERROR" in l or "WARN" in l) or "dev.mobnet" in l]
            print("plugin errors in the log:", bad[:5] or "none")
            failed += bool(bad)
        finally:
            srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
