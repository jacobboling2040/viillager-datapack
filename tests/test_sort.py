"""End-to-end checks for chest sorting, with real (bot) players on a real Paper server.

    python3 sort-plugin/build.py && python3 shop-plugin/build.py && python3 tests/test_sort.py [-k name,name] [--plugins DIR]

DIR holds the plugins to run beside it: EssentialsX and LuckPerms, and GriefPrevention, which the claim test needs
(tests/.cache/plugins unless you give another). TEST_PORT_OFFSET=1 (2, 3, ...) lets several runs go side by side.
"""
import argparse
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import DIRECTIONS, PLAYER_ACTION, Bot, block_pos, varint, wait_for  # noqa: E402
from run_tests import Failed, recipe_item  # noqa: E402
from server import PORT, ROOT, Server  # noqa: E402
from test_shop import Y, ShopCtx  # noqa: E402

SET_ACTION_BAR_TEXT = 89
START, ABORT, STOP = 0, 2, 3  # of breaking a block
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class Puncher(Bot):
    """A bot that also remembers the texts above its hotbar."""

    def __init__(self, name):
        self.bar = []
        super().__init__(name, port=PORT)

    def _play(self, pid, d):
        if pid == SET_ACTION_BAR_TEXT:
            self.bar.append(d)
        super()._play(pid, d)

    def dig(self, action, x, z=0):
        self.seq += 1
        self._send(PLAYER_ACTION, varint(action) + block_pos(x, Y, z) + bytes([DIRECTIONS["north"]]) + varint(self.seq))


class SortCtx(ShopCtx):
    def fill(self, x, items, z=0):
        """items: {slot: "id[components] count"}"""
        for slot, item in items.items():
            out = self.r(f"item replace block {x} {Y} {z} container.{slot} with {item}")
            self.check(f"put {item[:40]} in the chest", "Replaced" in out, out)

    def double(self, x):
        """A double chest at x and x + 1 that faces north; x + 1 holds the first 27 slots."""
        for at in (x, x + 1):
            self.r(f"setblock {at} {Y} 0 air")
        for at, half in ((x, "left"), (x + 1, "right")):
            self.r(f"setblock {at} {Y} 0 chest[facing=north,type={half}]")
        for at, half in ((x, "left"), (x + 1, "right")):
            self.check("it is a double chest", self.passes(f"execute if block {at} {Y} 0 chest[type={half}]"))

    def slots(self, x, z=0):
        """[(slot, id, count)] of one block."""
        out = []
        for i in range(27):
            line = self.r(f"data get block {x} {Y} {z} Items[{i}]")
            if "following block data" not in line:
                break
            out.append((int(re.search(r"Slot: (\d+)b", line)[1]), re.search(r'\bid: "minecraft:(\w+)"', line)[1],
                        int(re.search(r"\bcount: (\d+)", line)[1])))
        return sorted(out)

    def total(self, *xs):
        n = Counter()
        for x in xs:
            for _, item, count in self.slots(x):
                n[item] += count
        return n

    def remember(self, x):
        self.r(f"data modify storage sort:test before set from block {x} {Y} 0 Items")

    def same_data(self, x, was, now):
        """Whether all of the components in one slot are what they were in another slot before."""
        self.r("data modify storage sort:test one set value {}")  # what an item without components is compared as
        self.r(f"data modify storage sort:test one set from storage sort:test before[{{Slot:{was}b}}].components")
        has = self.passes(f"execute if data block {x} {Y} 0 Items[{{Slot:{now}b}}].components")
        new = f"from block {x} {Y} 0 Items[{{Slot:{now}b}}].components" if has else "value {}"
        return "Nothing changed" in self.r(f"data modify storage sort:test one set {new}")

    def punch(self, bot, x, says=None, sneak=True, z=0):
        """A tap: starts to break the block and lets go."""
        self.stand(bot, x, z)
        bot.sneak(sneak)
        time.sleep(.2)
        bot.bar.clear()
        bot.dig(START, x, z)
        time.sleep(.1)
        bot.dig(ABORT, x, z)
        bot.sneak(False)
        if says:
            self.check(f"it says {says}", wait_for(lambda: any(says.encode() in m for m in list(bot.bar)), 3), bot.bar)
        else:
            time.sleep(.5)
            self.check("it says nothing", not bot.bar, bot.bar)


MIXED = {3: "oak_log 40", 5: "iron_ingot 10", 9: "diamond_sword", 12: "oak_log 40", 17: "ender_pearl 10", 20: "birch_log 5",
         21: "ender_pearl 10", 26: "gold_ingot 64"}
SORTED = [(0, "gold_ingot", 64), (1, "iron_ingot", 10), (2, "birch_log", 5), (3, "oak_log", 64), (4, "oak_log", 16),
          (5, "ender_pearl", 16), (6, "ender_pearl", 4), (7, "diamond_sword", 1)]


@test
def sorts_and_merges(c):
    for x, block in ((2, "chest"), (3, "trapped_chest"), (4, "barrel"), (5, "waxed_copper_chest")):
        c.chest(x, block=block)
        c.fill(x, MIXED)
        c.punch(c.owner, x, "Sorted")
        c.check(f"{block}: in order, stacks filled", c.slots(x) == SORTED, c.slots(x))
        c.punch(c.owner, x, "Already sorted")
        c.check("a second time changes nothing", c.slots(x) == SORTED, c.slots(x))


@test
def only_a_sneaking_punch(c):
    c.chest(8)
    c.fill(8, MIXED)
    before = c.slots(8)
    c.punch(c.owner, 8, sneak=False)
    c.check("a plain punch does not sort", c.slots(8) == before, c.slots(8))
    c.stand(c.owner, 8)
    c.owner.sneak(True)
    time.sleep(.2)
    c.owner.place(8, Y, 0, "north")
    time.sleep(.5)
    c.owner.sneak(False)
    c.owner.close_screen()
    c.check("nor does sneaking and opening it", c.slots(8) == before, c.slots(8))
    for block in ("furnace", "shulker_box", "ender_chest", "stone"):
        c.chest(9, block=block)
        c.punch(c.owner, 9)
    c.r("gamemode adventure Owner")
    c.punch(c.owner, 8)
    c.r("gamemode survival Owner")
    c.check("nor a punch in adventure mode", c.slots(8) == before, c.slots(8))


@test
def special_items_stay_whole(c):
    # a real net with a real villager in it
    c.r("clear Owner")
    c.r(f"{c.tp} Owner 12.5 {Y} -6.5 0 20")
    c.r(f'summon villager 12.5 {Y} -4.5 {{NoAI:1b,Tags:["t_v"],VillagerData:{{profession:"librarian",level:3,type:"plains"}},'
        'Offers:{Recipes:[{buy:{id:"paper",count:24},sell:{id:"emerald",count:1},maxUses:16}]}}')
    c.r("function mobnet:give {}") if "Unknown" in c.r("execute as Owner run function mobnet:give") else None
    c.owner.hold(0)
    time.sleep(1)
    c.owner.use_item()
    c.expect("the villager is caught", "execute unless entity @e[tag=t_v]")
    c.chest(12)
    c.r(f"item replace block 12 {Y} 0 container.20 from entity Owner weapon.mainhand")
    c.check("the net is in the chest", c.passes(f"execute if items block 12 {Y} 0 container.20 *[custom_data~{{}}]"), c.slots(12))
    c.fill(12, {
        1: recipe_item("gun/mammoth"),
        2: 'diamond_sword[enchantments={"sharpness":5,"looting":3},damage=100,custom_name="Biter",unbreakable={}]',
        3: 'diamond[custom_data={a:1}] 10', 4: 'diamond[custom_data={a:2}] 10', 5: 'diamond[custom_data={a:1}] 10', 6: 'diamond 10',
        7: 'diamond[custom_name="Shiny"] 10', 8: 'shulker_box[container=[{slot:3,item:{id:"cake"}}]]', 9: "shulker_box",
        10: 'potion[potion_contents="strong_healing"]', 11: 'potion[potion_contents="healing"]', 12: 'potion[potion_contents="healing"]',
        13: "diamond_sword[damage=50]", 14: "diamond_sword[damage=3]", 15: 'bundle[bundle_contents=[{id:"egg",count:3}]]',
        16: "diamond[max_stack_size=99] 70", 17: "diamond[max_stack_size=99] 20",
        18: 'enchanted_book[stored_enchantments={"mending":1}]', 19: 'enchanted_book[stored_enchantments={"silk_touch":1}]'})
    before, was = c.total(12), c.slots(12)
    c.remember(12)
    c.punch(c.owner, 12, "Sorted")
    now = c.slots(12)
    c.check("nothing lost or made", c.total(12) == before, (before, now))
    # two diamonds {a:1} and two max_stack_size=99 stacks became one each; everything else is as many stacks as before
    c.check("only identical stacks merged", len(now) == len(was) - 2, now)
    c.check("a 99-stack is filled past 64", ("diamond", 90) in [n[1:] for n in now], now)
    left = [n[0] for n in now]
    for slot, item, _ in was:
        if slot in (5, 17):  # merged into 3 and 16
            continue
        match = next((n for n in left if (n, item) in [m[:2] for m in now] and c.same_data(12, slot, n)), None)
        c.check(f"the {item} from slot {slot} has all of its data", match is not None, now)
        left.remove(match)
    c.check("every stack is accounted for", not left, left)
    c.punch(c.owner, 12, "Already sorted")
    # and the net still works
    net = next(n for n in now if c.same_data(12, 20, n[0]))
    c.r(f"item replace entity Owner weapon.mainhand from block 12 {Y} 0 container.{net[0]}")
    c.r(f"{c.tp} Owner 12.5 {Y} -6.5 180 30")
    time.sleep(1)
    c.owner.use_item()
    c.expect("the villager comes out as it was", f'execute if entity @e[type=villager,x=12,y={Y},z=-8,distance=..12,nbt={{VillagerData:{{profession:"minecraft:librarian",level:3}}}}]')
    c.r("kill @e[type=villager]")
    c.r("clear Owner")


@test
def too_big_stacks_are_left_alone(c):
    c.chest(14)
    c.r(f'data merge block 14 {Y} 0 {{Items:[{{Slot:4b,id:"ender_pearl",count:64}},{{Slot:9b,id:"dirt",count:1}}]}}')
    before = c.slots(14)
    c.check("it holds a stack above the limit", (4, "ender_pearl", 64) in before, before)
    c.punch(c.owner, 14, "too big to move")
    c.check("nothing moved", c.slots(14) == before, c.slots(14))


@test
def full_and_double_chests(c):
    c.double(16)
    for x in (16, 17):
        c.fill(x, {i: ("cobblestone 33", "dirt 33", "stone_sword")[i % 3] for i in range(27)})
    before = c.total(16, 17)
    c.punch(c.owner, 16, "Sorted")
    c.check("nothing lost or made", c.total(16, 17) == before, (before, c.total(16, 17)))
    first, second = c.slots(17), c.slots(16)
    ids = [i[1:] for i in first + second]
    n = 18 * 33
    want = [("cobblestone", 64)] * (n // 64) + [("cobblestone", n % 64)] + [("dirt", 64)] * (n // 64) + [("dirt", n % 64)] + [("stone_sword", 1)] * 18
    c.check("sorted across both halves", ids == want, ids)
    c.check("without gaps", [s[0] for s in first] == list(range(27)), first)
    c.punch(c.owner, 17, "Already sorted")  # the other half gives the same order
    c.chest(19)
    c.fill(19, {i: f'stone_sword[damage={27 - i}]' for i in range(27)})  # nothing to merge, no free slot
    c.remember(19)
    c.punch(c.owner, 19, "Sorted")
    c.check("a full chest is turned round", len(c.slots(19)) == 27 and all(c.same_data(19, i, 26 - i) for i in range(27)), c.slots(19))
    c.chest(20)
    c.punch(c.owner, 20, "Already sorted")  # an empty chest


@test
def someone_else_has_it_open(c):
    c.chest(23)
    c.double(24)
    for block, opened, punched in (("a chest", 23, 23), ("a double chest, same half", 24, 24), ("a double chest, other half", 25, 24)):
        c.fill(punched, MIXED)
        before = c.slots(punched)
        c.open(c.other, opened)
        c.punch(c.owner, punched, "Someone has this open")
        c.check(f"{block} is left alone", c.slots(punched) == before, c.slots(punched))
        c.other.close_screen()
        time.sleep(.3)
        c.punch(c.owner, punched, "Sorted")


@test
def breaking_still_works(c):
    c.chest(28)
    c.fill(28, MIXED)
    c.r("clear Owner")
    c.r("kill @e[type=item]")
    c.hold(c.owner, "stone_axe")
    c.stand(c.owner, 28)
    c.owner.sneak(True)
    time.sleep(.2)
    c.owner.dig(START, 28)
    time.sleep(1.3)  # this axe takes 0.95
    c.check("still there until the end", c.passes(f"execute if block 28 {Y} 0 chest"))
    c.owner.dig(STOP, 28)
    c.expect("the chest breaks while sneaking", f"execute if block 28 {Y} 0 air")
    c.owner.sneak(False)

    def dropped(item):
        out = c.r(f"execute as @e[type=item,x=28,y={Y},z=0,distance=..6] if items entity @s contents {item} run data get entity @s Item.count")
        on_ground = sum(int(n) for n in re.findall(r"entity data: (\d+)", out))
        return on_ground + c.count(c.owner, item)
    got = {i: dropped(i) for i in ("oak_log", "gold_ingot", "ender_pearl", "diamond_sword", "chest")}
    c.check("everything dropped", got == dict(oak_log=80, gold_ingot=64, ender_pearl=20, diamond_sword=1, chest=1), got)
    # a punch that breaks it at once, and one in creative mode
    c.r("clear Owner")
    c.r("kill @e[type=item]")
    for mode, tool in (("survival", 'netherite_axe[enchantments={"efficiency":255}]'), ("creative", "stick")):
        c.r(f"gamemode {mode} Owner")
        c.chest(29)
        c.fill(29, MIXED)
        c.stand(c.owner, 29)
        c.hold(c.owner, tool)
        c.owner.sneak(True)
        time.sleep(.2)
        c.owner.bar.clear()
        c.owner.dig(START, 29)
        c.expect(f"broken at once in {mode}", f"execute if block 29 {Y} 0 air")
        c.owner.sneak(False)
        c.check("without sorting", not c.owner.bar, c.owner.bar)
    c.r("gamemode survival Owner")
    c.r("clear Owner")


@test
def locked_and_loot(c):
    c.chest(32)
    c.fill(32, MIXED)
    before = c.slots(32)
    c.r(f'data merge block 32 {Y} 0 {{lock:{{items:"tripwire_hook"}}}}')
    c.punch(c.owner, 32, "locked")
    c.check("a locked chest is left alone", c.slots(32) == before, c.slots(32))
    c.double(33)
    c.fill(33, MIXED)
    c.r(f'data merge block 34 {Y} 0 {{lock:{{items:"tripwire_hook"}}}}')
    c.punch(c.owner, 33, "locked")
    c.check("so is one whose other half is locked", c.slots(33) == before, c.slots(33))
    c.chest(36)
    c.r(f'data merge block 36 {Y} 0 {{LootTable:"minecraft:chests/simple_dungeon"}}')
    c.punch(c.owner, 36, "Open this once")
    c.check("its loot is still to come", "simple_dungeon" in c.r(f"data get block 36 {Y} 0 LootTable"))


@test
def shops_are_left_alone(c):
    c.make(40, "oak_log", "16 5 diamond", bot=c.owner)
    c.fill(40, MIXED)
    before = c.slots(40)
    for bot in (c.other, c.owner):
        c.punch(bot, 40, "Shop chests can't be sorted")
        c.check("a shop is left alone", c.slots(40) == before, c.slots(40))
        c.check("and no screen opens", bot.screen is None)
    c.stand(c.owner, 40)
    c.say("shop remove", c.owner)
    c.told("closed", "The shop is closed", c.owner)
    c.punch(c.owner, 40, "Sorted")


@test
def permission(c):
    c.chest(43)
    c.fill(43, MIXED)
    before = c.slots(43)
    c.srv.rcon("luckperms:lp user Other permission set chestsort.use false")
    time.sleep(1)
    c.punch(c.other, 43)
    c.check("a player without the permission can't sort", c.slots(43) == before, c.slots(43))
    c.srv.rcon("luckperms:lp user Other permission unset chestsort.use")


@test
def grief_prevention(c):
    if "GriefPrevention" not in c.srv.rcon("bukkit:plugins"):
        print("  (GriefPrevention is not installed: --plugins has no jar)")
        return
    x = 56
    c.chest(x)
    c.fill(x, MIXED)
    before = c.slots(x)
    c.stand(c.owner, x)
    c.srv.rcon("griefprevention:adjustbonusclaimblocks Owner 1000")
    c.hold(c.owner, "golden_shovel")
    c.say("claim 5", c.owner)
    c.check("the land is claimed", wait_for(lambda: list((c.srv.dir / "plugins/GriefPreventionData/ClaimData").glob("[0-9]*.yml")), 5), c.owner.messages)
    c.other.messages.clear()
    c.punch(c.other, x)
    c.check("a stranger can't sort it", c.slots(x) == before, c.slots(x))
    c.told("and is told why", "Owner", c.other)
    c.stand(c.owner, x)
    c.say("containertrust Other", c.owner)
    time.sleep(1)
    c.punch(c.other, x, "Sorted")
    c.fill(x, {20: "dirt"})
    c.punch(c.owner, x, "Sorted")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of EssentialsX, LuckPerms and GriefPrevention jars")
    ap.add_argument("--jar", default=ROOT / "dist/ChestSort.jar", help="the plugin to test")
    ap.add_argument("--alone", action="store_true", help="without any other plugin, shop and claim tests left out")
    a = ap.parse_args()
    failed = 0
    plugins = [a.jar]
    if not a.alone:
        plugins += [ROOT / "dist/Shop.jar", *(p for n in ("EssentialsX", "LuckPerms", "GriefPrevention") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1])]
    srv = Server("paper", plugins)
    try:
        srv.start()
        for command in ("forceload add -16 -16 72 16", "gamerule spawn_mobs false"):
            srv.rcon(command)
        owner, other = Puncher("Owner"), Puncher("Other")
        time.sleep(5)  # EssentialsX protects players who just joined
        for fn in TESTS:
            if not any(k in fn.__name__ for k in a.k.split(",")) or a.alone and fn in (shops_are_left_alone, permission, grief_prevention):
                continue
            c = SortCtx(srv, owner, other)
            c.owner, c.other = owner, other
            err = None
            try:
                fn(c)
            except Failed as e:
                err = str(e)
            for bot in (owner, other):  # whatever a failed test left behind
                bot.sneak(False)
                bot.close_screen()
                srv.rcon(f"gamemode survival {bot.name}")
            failed += bool(err)
            print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
        log = (srv.dir / "out.log").read_text(errors="replace")
        bad = [l for l in log.splitlines() if "[ChestSort]" in l and ("ERROR" in l or "WARN" in l) or "dev.mobnet" in l]
        print("plugin errors in the log:", bad[:5] or "none")
        failed += bool(bad)
    finally:
        srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
