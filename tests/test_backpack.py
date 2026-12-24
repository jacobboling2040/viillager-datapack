"""End-to-end checks for the backpack plugin, with real (bot) players on a real Paper server.

    python3 backpack-plugin/build.py && python3 tests/test_backpack.py [-k name,name] [--plugins DIR]

DIR may hold other plugins to test with: EssentialsX, LuckPerms and GriefPrevention are used if there (tests/.cache/plugins
unless you give another). Set TEST_PORT_OFFSET to run several parts side by side, each with other -k names.
"""
import argparse
import re
import struct
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import Bot, block_pos, varint, wait_for  # noqa: E402
from run_tests import EYE, Failed, gun_item, look_rotation, recipe_item  # noqa: E402
from server import PORT, ROOT, Server  # noqa: E402
from test_shop import ShopCtx, restart  # noqa: E402

Y = -60
SHIFT, SWAP, THROW, DRAG = 1, 2, 4, 5  # kinds of click; 0 is a plain one
OFFHAND = 40  # as the button of a SWAP click
HOTBAR = 54  # where the hotbar starts in a 27-slot window; the rest of the inventory is 27-53
CONTAINER = 'components."minecraft:container"'
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class PackCtx(ShopCtx):
    def fresh(self, *items, pos=(.5, Y, .5), rot=(0, 90)):
        """An empty-handed bot looking at the ground, then with these items in its hotbar ("backpack" is one)."""
        self.bot.close_screen()
        self.r("kill @e[type=item]")
        self.reset_player(pos=pos, rot=rot)
        self.bot.hold(0)
        for i, item in enumerate(items):
            if item == "backpack":
                self.srv.rcon("backpack:backpack give Tester")
            elif item:
                self.r(f"item replace entity Tester container.{i} with {item}")
        time.sleep(.2)

    def use(self):
        self.bot.screen = None
        self.bot.use_item()

    def open(self):
        self.use()
        self.check("the backpack opens", wait_for(lambda: self.bot.screen, 3), self.r("data get entity Tester SelectedItem"))

    def close(self):
        self.bot.close_screen()
        time.sleep(.3)

    def tap(self, slot, button=0, mode=0):
        self.click(self.bot, slot, button, mode)

    def drag(self, *slots):
        for slot, button in [(-999, 0), *((s, 1) for s in slots), (-999, 2)]:
            self.bot._send(18, varint(self.bot.screen) + varint(0) + struct.pack(">hb", slot, button) + varint(DRAG) + varint(0) + b"\0")
        time.sleep(.3)

    # `data get` cuts long data off, so read only single values, and compare whole items inside the server
    def value(self, path, of="entity Tester"):
        """A single value; None if there is none."""
        out = self.r(f"data get {of} {path}")
        return out.split("data: ", 1)[-1].split("contents: ", 1)[-1].strip('"') if "has the following" in out else None

    def has(self, path, of="entity Tester"):
        return self.passes(f"execute if data {of} {path}")

    def inside(self, item="SelectedItem", of="entity Tester"):
        """What a backpack holds: {slot: (item, count)}."""
        found = {}
        while (slot := self.value(f'{item}.{CONTAINER}[{len(found)}].slot', of)) is not None:
            at = f'{item}.{CONTAINER}[{len(found)}].item'
            found[int(slot)] = (self.value(at + ".id", of).removeprefix("minecraft:"), int(self.value(at + ".count", of) or 1))
        return found

    def total(self, item):
        """How many the player has, backpacks included."""
        n = self.count(self.bot, item)
        for where in [f"Inventory[{{Slot:{i}b}}]" for i in range(36) if self.passes(f"execute if items entity Tester container.{i} trial_key")] + ["equipment.offhand"]:
            n += sum(count for name, count in self.inside(where).values() if name == item)
        return n

    def is_open(self):
        return any(self.has(f'{i}."minecraft:custom_data".PublicBukkitValues."backpack:open"') for i in ("Inventory[].components", "equipment.offhand.components"))

    def tidy(self, name):
        """The game writes a slot only in an inventory, and leaves out a count of 1 elsewhere."""
        self.r(f"data remove storage test:items {name}.Slot")
        self.r(f"execute unless data storage test:items {name}.count run data modify storage test:items {name}.count set value 1")

    def remember(self, name, path):
        self.r(f"data modify storage test:items {name} set from entity Tester {path}")
        self.tidy(name)
        self.check(f"{name} is there", self.passes(f"execute if data storage test:items {name}.id"), path)

    def same(self, name, path):
        """Whether the item there now is exactly the remembered one, all of its data included."""
        self.r("data remove storage test:items now")
        self.r(f"data modify storage test:items now set from entity Tester {path}")
        self.tidy("now")
        # copying data onto equal data is refused
        return self.passes("execute if data storage test:items now.id") and self.passes(f"execute if data storage test:items {name}.id") \
            and "Nothing changed" in self.r(f"data modify storage test:items now set from storage test:items {name}")

    def die_and_collect(self):
        """Dies, and gets everything back from the grave."""
        for command in ("kill @e[tag=mobnet.grave]", "data modify storage mobnet:graves list set value []",
                        "data modify storage mobnet:backup graves set value []", "kill Tester"):
            self.r(command)
        self.expect("a grave is made", "execute if entity @e[type=marker,tag=mobnet.grave_data]")
        self.check("the bot respawned", wait_for(lambda: self.bot.alive, 5))
        self.expect_not("the player has no backpack", "execute if items entity Tester container.* trial_key", .5)
        self.expect_not("nothing dropped", "execute if entity @e[type=item]", 0)
        x, y, z = (float(self.r(f"data get entity @e[type=marker,tag=mobnet.grave_data,limit=1] Pos[{i}]").split()[-1][:-1]) for i in range(3))
        self.r(f"{self.tp} Tester {x + 2} {y} {z} 90 30")
        self.bot.screen = None
        self.r("clear Tester")
        eid = wait_for(lambda: self.bot.find("interaction", (x, y, z)), 5)
        self.check("the grave is seen", eid)
        self.bot.attack(eid)
        self.expect("the grave is collected", "execute unless entity @e[tag=mobnet.grave]")
        time.sleep(.3)


# items whose data has to come out as it went in
SPECIAL = ('diamond_sword[enchantments={sharpness:5,looting:3},custom_name="Biter",damage=17,lore=["a","b"]]',
           gun_item("vanguard", 7, scope=1), "potion[potion_contents={potion:\"minecraft:swiftness\"}]",
           'written_book[written_book_content={title:"T",author:"A",pages:["one","two"]}]', "torch 13")


def net_with_a_villager(c):
    """Catches one like a player does; the full net is in the first slot."""
    c.fresh(recipe_item("mob_net"), pos=(.5, Y, .5))
    c.r(f'summon villager 2.5 {Y} .5 {{NoAI:1b,Tags:["t_v"],VillagerData:{{profession:"minecraft:librarian",level:3,type:"minecraft:plains"}},'
        'Offers:{Recipes:[{buy:{id:"minecraft:emerald",count:5},sell:{id:"minecraft:enchanted_book",components:{"minecraft:stored_enchantments":{"minecraft:mending":1}}},maxUses:12}]}}')
    yaw, pitch = look_rotation((.5, Y + EYE, .5), (2.5, Y + 1, .5))
    c.r(f"{c.tp} Tester .5 {Y} .5 {yaw} {pitch}")
    time.sleep(.4)
    c.bot.use_item()
    c.expect("the villager is caught", "execute unless entity @e[tag=t_v]")
    c.r(f"{c.tp} Tester .5 {Y} .5 0 90")
    time.sleep(.3)


@test
def craft(c):
    c.r("kill @e[type=item]")
    for when in ("at first", "after /reload"):
        c.r(f"setblock 8 {Y} 8 crafter[orientation=up_north]")
        for i in range(9):
            c.r(f"item replace block 8 {Y} 8 container.{i} with {'string' if i == 1 else 'chest' if i == 4 else 'leather'}")
        c.r(f"setblock 9 {Y} 8 redstone_block")
        c.expect(f"a crafter makes one {when}", 'execute if entity @e[type=item,nbt={Item:{id:"minecraft:trial_key",components:{"minecraft:item_model":"mobnet:backpack"}}}]')
        c.r(f"fill 8 {Y} 8 9 {Y} 8 air")
        c.r("kill @e[type=item]")
        c.r("minecraft:reload")
        time.sleep(3)
    c.fresh()
    c.say("backpack:backpack give Tester", c.bot)
    time.sleep(.5)
    c.check("players can't give themselves one", c.count(c.bot, "trial_key") == 0)
    c.told("they are told how to get one", "7 leather", c.bot)


def slot(i):
    return f"Inventory[{{Slot:{i}b}}]"


@test
def items_come_out_unchanged(c):
    net_with_a_villager(c)
    for i, item in enumerate(SPECIAL):
        c.r(f"item replace entity Tester container.{10 + i} with {item}")
    c.srv.rcon("backpack:backpack give Tester")  # lands in slot 1
    items = (0, *range(10, 10 + len(SPECIAL)))
    c.check("the net is full", c.value(slot(0) + '.components."minecraft:custom_data".mobnet.mob.VillagerData.profession') == "minecraft:librarian")
    for i in items:
        c.remember(f"i{i}", slot(i))
    c.check("the comparison can tell items apart", c.same("i0", slot(0)) and not c.same("i0", slot(10)))
    c.bot.hold(1)
    c.open()
    # with gaps between them, so the slots are checked too
    where = {i: 26 - 3 * k for k, i in enumerate(items)}
    for i, to in where.items():
        c.tap(HOTBAR if i == 0 else 18 + i)
        c.tap(to)
    c.check("written while still open", c.same("i0", f"SelectedItem.{CONTAINER}[{{slot:26}}].item"), c.inside())
    c.close()
    for i, at in where.items():
        c.check(f"slot {at} holds the same", c.same(f"i{i}", f"SelectedItem.{CONTAINER}[{{slot:{at}}}].item"), c.inside())
        c.check("and it left the inventory", not c.has(slot(i)))
    c.check("no trace of having been open", not c.is_open())
    c.open()
    for i, at in where.items():
        c.tap(at)
        c.tap(HOTBAR if i == 0 else 18 + i)
    c.close()
    for i in where:
        c.check(f"slot {i} is as before", c.same(f"i{i}", slot(i)))
    c.check("the backpack is empty", c.inside() == {}, c.inside())


@test
def moving_things_with_every_click(c):
    c.fresh("backpack", "dirt 64", "torch 40", "stone 10")
    c.r("item replace entity Tester weapon.offhand with apple 5")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.tap(5, 2, SWAP)
    c.tap(6, OFFHAND, SWAP)
    c.tap(HOTBAR + 3)
    c.drag(10, 11)
    c.check("each is in", c.inside() == {0: ("dirt", 64), 5: ("torch", 40), 6: ("apple", 5), 10: ("stone", 5), 11: ("stone", 5)}, c.inside())
    c.tap(0, 1)  # half of it
    c.tap(27)
    c.close()
    for item, n in (("dirt", 64), ("torch", 40), ("apple", 5), ("stone", 10)):
        c.check(f"{n} {item} in all", c.total(item) == n, c.total(item))
    c.check("half the dirt is out", c.count(c.bot, "dirt") == 32)


@test
def two_backpacks_stay_apart(c):
    c.fresh("backpack", "backpack", "dirt 5", "stone 6")
    c.check("they don't stack", c.has(slot(0)) and c.has(slot(1)))
    c.open()
    c.tap(HOTBAR + 2, 0, SHIFT)
    c.close()
    c.bot.hold(1)
    time.sleep(.2)
    c.check("the second is still empty", c.inside() == {}, c.inside())
    c.open()
    c.tap(HOTBAR + 3)
    c.tap(1)
    # the window belongs to the second, wherever the hand goes
    c.bot.hold(0)
    time.sleep(.2)
    c.tap(1)
    c.tap(2)
    c.close()
    c.check("the first holds the dirt only", c.inside(slot(0)) == {0: ("dirt", 5)}, c.inside(slot(0)))
    c.check("the second the stone only", c.inside(slot(1)) == {2: ("stone", 6)}, c.inside(slot(1)))
    # even two exact copies, as a creative player can make, are written one at a time
    c.fresh("backpack", "dirt 5")
    c.r("item replace entity Tester container.3 from entity Tester container.0")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.close()
    c.check("only the opened one has it", (c.inside(slot(0)), c.inside(slot(3))) == ({0: ("dirt", 5)}, {}), c.inside(slot(3)))


@test
def no_storage_inside(c):
    donkey = 'carrot_on_a_stick[custom_data={mobnet:{full:true,mob:{id:"minecraft:donkey",ChestedHorse:1b,Items:[{Slot:0b,id:"minecraft:trial_key",count:1,components:{%s}}]}}}]'
    full = '"minecraft:container":[{slot:0,item:{id:"minecraft:dirt",count:1}}]'
    empty = '"minecraft:custom_data":{PublicBukkitValues:{"backpack:backpack":1b}}'
    for name, item in {"a backpack": "backpack", "a shulker box": "shulker_box", "a dyed one": "red_shulker_box", "a bundle": "bundle",
                       "a full bundle": 'bundle[bundle_contents=[{id:"minecraft:dirt",count:1}]]',
                       "a net with a donkey with a full backpack": donkey % full, "or with an empty one": donkey % empty}.items():
        c.fresh("backpack", item)
        c.remember("it", slot(1))
        c.open()
        c.tap(HOTBAR + 1, 0, SHIFT)
        c.tap(3, 1, SWAP)
        c.tap(HOTBAR + 1)
        c.tap(3)
        c.tap(3, 1)
        c.drag(4, 5)
        c.tap(HOTBAR + 1)
        c.r("item replace entity Tester weapon.offhand from entity Tester container.1")
        c.r("item replace entity Tester container.1 with air")
        c.tap(3, OFFHAND, SWAP)
        c.close()
        c.check(f"{name} doesn't go in", c.inside() == {}, c.inside())
        c.check(f"{name} is still there", c.same("it", "equipment.offhand"))
    c.fresh("backpack", donkey % "", "paper", "paper")
    c.r('data modify storage test:items big set value ["0123456789012345678901234567890123456789"]')
    for i in range(12):  # doubles it each time, to 4096 of them
        c.r("data modify storage test:items big append from storage test:items big[]")
        if i in (8, 11):
            c.r(f'summon item_display 0 {Y} 0 {{Tags:["t_big"],item:{{id:"minecraft:paper"}}}}')
            c.r('data modify entity @e[tag=t_big,limit=1] item.components."minecraft:custom_data".x set from storage test:items big')
            c.r(f"item replace entity Tester container.{2 if i == 8 else 3} from entity @e[tag=t_big,limit=1] contents")
            c.r("kill @e[tag=t_big]")
    c.check("the big items are ready", c.has(slot(3) + '.components."minecraft:custom_data".x[4000]') and c.has(slot(2) + '.components."minecraft:custom_data".x[500]'))
    c.open()
    for i in (1, 2, 3):
        c.tap(HOTBAR + i, 0, SHIFT)
    c.close()
    c.check("other nets and big items go in", [i[0] for i in c.inside().values()] == ["carrot_on_a_stick", "paper"], c.inside())
    c.check("but not enormous ones", c.has(slot(3)))


@test
def not_in_shulker_boxes_or_bundles(c):
    box = f"block 0 {Y} 3"
    c.fresh("backpack", "bundle", "dirt 3")
    c.r(f"setblock 0 {Y} 3 shulker_box")
    c.stand_at_box = lambda: c.r(f"{c.tp} Tester .5 {Y} 1.5 0 40")
    c.stand_at_box()
    time.sleep(.4)
    c.bot.screen = None
    c.bot.place(0, Y, 3, "north")
    c.check("the shulker box opens, not the backpack", wait_for(lambda: c.bot.screen, 3) and not c.is_open())
    c.tap(HOTBAR, 0, SHIFT)
    c.tap(3, 0, SWAP)
    c.tap(HOTBAR)
    c.tap(3)
    c.drag(4, 5)
    c.tap(HOTBAR)
    c.tap(HOTBAR + 2, 0, SHIFT)
    c.close()
    c.check("no backpack went in", not c.passes(f"execute if items {box} container.* trial_key"), c.r(f"data get {box} Items"))
    c.check("but the dirt did", c.passes(f"execute if items {box} container.* dirt"))
    # by hopper and by dropper
    c.r(f"setblock 0 {Y + 1} 3 hopper")
    c.r(f"item replace block 0 {Y + 1} 3 container.0 from entity Tester container.0")
    time.sleep(1.5)
    c.check("a hopper keeps it", c.passes(f"execute if items block 0 {Y + 1} 3 container.0 trial_key"))
    c.r(f"setblock 0 {Y + 1} 3 chest")
    c.r(f"setblock 0 {Y} 3 hopper")
    c.r(f"item replace block 0 {Y + 1} 3 container.0 from entity Tester container.0")
    c.expect("but may put it in other things", f"execute if items {box} container.* trial_key")
    c.r(f"fill 0 {Y} 3 0 {Y + 1} 3 air")
    # bundles, both ways around, in the player's own inventory (window 0: the hotbar is 36-44)
    c.fresh("backpack", "bundle", "dirt 3")
    c.bot.screen = 0
    for first, then in ((36, 37), (37, 36)):
        for button in (0, 1):
            c.tap(first)
            c.tap(then, button)
            c.tap(first)
    c.bot.screen = None
    c.check("the bundle is empty", not c.has('Inventory[].components."minecraft:bundle_contents"[0]'))
    c.check("the backpack is there", c.count(c.bot, "trial_key") == 1, c.r("data get entity Tester Inventory"))


@test
def the_open_one_stays_put(c):
    c.fresh("backpack", "dirt 5", "stone 6")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    for at, button, mode in ((HOTBAR, 0, 0), (HOTBAR, 0, SHIFT), (HOTBAR, 0, THROW), (HOTBAR, 1, THROW), (HOTBAR, OFFHAND, SWAP), (30, 0, SWAP), (3, 0, SWAP)):
        c.tap(at, button, mode)
        c.check(f"click {at, button, mode} leaves it", c.value(slot(0) + ".id") == "minecraft:trial_key")
    # a modified client can swap hands and drop the held item with a window open
    c.bot.swap_hands()
    time.sleep(.3)
    c.tap(HOTBAR + 2, 0, SHIFT)
    c.check("it is written in the other hand", len(c.inside("equipment.offhand")) == 2, c.inside("equipment.offhand"))
    c.bot.swap_hands()
    time.sleep(.3)
    c.tap(0)  # the dirt is on the cursor
    c.bot.seq += 1
    c.bot._send(41, varint(4) + block_pos(0, 0, 0) + b"\0" + varint(c.bot.seq))
    time.sleep(.5)
    dropped = "entity @e[type=item,limit=1]"
    c.check("dropped with what was left in it", c.inside("Item", dropped) == {1: ("stone", 6)}, c.inside("Item", dropped))
    c.check("and closed", not c.has('Item.components."minecraft:custom_data".PublicBukkitValues."backpack:open"', dropped))
    c.tap(1, 0, SHIFT)  # the window is closed, so this does nothing
    c.check("nothing is there twice", (c.total("dirt"), c.total("stone")) == (5, 0), c.r("data get entity Tester Inventory"))
    c.bot.screen = None


@test
def taken_away_while_open(c):
    c.fresh("backpack", "dirt 5")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.r("clear Tester trial_key")
    c.tap(0, 0, SHIFT)
    c.tap(0)
    c.close()
    c.check("its items are gone with it", c.total("dirt") == 0, c.r("data get entity Tester Inventory"))
    # moved into a chest by a command: it holds what it held, and the window gives nothing
    c.fresh("backpack", "dirt 5")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.r(f"setblock 0 {Y} 3 chest")
    c.r(f"item replace block 0 {Y} 3 container.0 from entity Tester container.0")
    c.r("item replace entity Tester container.0 with air")
    c.tap(0, 0, SHIFT)
    c.close()
    c.check("only the chest has them", c.total("dirt") == 0 and c.inside("Items[0]", f"block 0 {Y} 3") == {0: ("dirt", 5)}, c.inside("Items[0]", f"block 0 {Y} 3"))
    c.r(f"setblock 0 {Y} 3 air")


@test
def grave_round_trip(c):
    net_with_a_villager(c)
    c.r("item replace entity Tester container.20 from entity Tester container.0")
    c.r("item replace entity Tester container.0 with air")
    for i, item in enumerate(SPECIAL):
        c.r(f"item replace entity Tester container.{10 + i} with {item}")
    c.srv.rcon("backpack:backpack give Tester")
    c.srv.rcon("backpack:backpack give Tester")
    c.bot.hold(0)
    c.open()
    for i in (20, *range(10, 10 + len(SPECIAL))):
        c.tap(18 + i, 0, SHIFT)
    c.close()
    c.r("item replace entity Tester weapon.offhand from entity Tester container.0")
    c.r("item replace entity Tester container.0 with stick")
    c.check("it is full", len(c.inside("equipment.offhand")) == 6, c.inside("equipment.offhand"))
    c.remember("full", "equipment.offhand")
    c.remember("empty", slot(1))
    c.die_and_collect()
    c.check("the full one is back in the off hand, unchanged", c.same("full", "equipment.offhand"), c.inside("equipment.offhand"))
    c.check("the empty one in its slot", c.same("empty", slot(1)))
    c.r("item replace entity Tester container.0 from entity Tester weapon.offhand")
    c.r("item replace entity Tester weapon.offhand with air")
    c.bot.hold(0)
    time.sleep(.2)
    c.open()
    c.tap(0, 0, SHIFT)
    c.close()
    c.check("the net comes out", c.count(c.bot, "carrot_on_a_stick") == 1)


@test
def dying_with_it_open(c):
    c.fresh("backpack", "dirt 5", "stone 6")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.tap(HOTBAR + 2, 0, SHIFT)
    c.tap(1)  # the stone is on the cursor
    c.die_and_collect()
    c.check("dirt inside, stone beside it, nothing twice", (c.total("dirt"), c.total("stone")) == (5, 6), c.r("data get entity Tester Inventory"))
    c.check("the dirt is inside", c.inside(slot(0)) == {0: ("dirt", 5)}, c.inside(slot(0)))
    c.check("it is not marked as open", not c.is_open())
    c.open()
    c.close()
    # a click and the death right after each other
    c.fresh("backpack", "dirt 5")
    c.open()
    c.bot._send(18, varint(c.bot.screen) + varint(0) + struct.pack(">hb", HOTBAR + 1, 0) + varint(SHIFT) + varint(0) + b"\0")
    c.die_and_collect()
    c.check("still five", c.total("dirt") == 5, c.r("data get entity Tester Inventory"))
    # a world that drops items on death instead
    c.fresh("backpack", "dirt 5")
    c.r("gamerule keep_inventory false")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.r("kill Tester")
    c.check("the bot respawned", wait_for(lambda: c.bot.alive, 5))
    time.sleep(1)
    c.r("gamerule keep_inventory true")
    c.r("kill @e[type=item,nbt=!{Item:{id:\"minecraft:trial_key\"}}]")
    c.check("it drops with the dirt inside", c.inside("Item", "entity @e[type=item,limit=1]") == {0: ("dirt", 5)}, c.inside("Item", "entity @e[type=item,limit=1]"))
    c.r("kill @e[type=item]")


@test
def disconnecting_with_it_open(c):
    for full in (False, True):
        c.fresh("backpack", "dirt 5", "stone 6")
        c.open()
        c.tap(HOTBAR + 1, 0, SHIFT)
        c.tap(HOTBAR + 2, 0, SHIFT)
        c.tap(1)  # the stone is on the cursor
        if full:
            for i in range(1, 36):
                c.r(f"item replace entity Tester container.{i} with sand 64")
        c.bot.close()
        c.expect("gone", "execute unless entity Tester")
        c.expect_not("nothing dropped", "execute if entity @e[type=item]", .5)
        c.bot = Bot("Tester", port=PORT)
        time.sleep(1)
        c.check("nothing lost or doubled", (c.total("dirt"), c.total("stone")) == (5, 6), c.r("data get entity Tester Inventory"))
        c.check("the dirt is inside", ("dirt", 5) in c.inside(slot(0)).values(), c.inside(slot(0)))


@test
def restart_and_crash_with_it_open(c):
    def inside(n):
        return (c.total("dirt"), c.total("stone"), list(c.inside(slot(0)).values())) == (5, 6, [n])

    c.fresh("backpack", "dirt 5", "stone 6")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.restart()
    c.bot, c.other = Bot("Tester", port=PORT), Bot("Other", port=PORT)
    c.r = c.srv.rcon
    time.sleep(1)
    c.check("the dirt is inside after a restart", inside(("dirt", 5)), c.inside(slot(0)))
    c.r(f"{c.tp} Tester .5 {Y} .5 0 90")
    time.sleep(.3)
    c.bot.hold(0)
    c.open()
    c.tap(0, 0, SHIFT)
    c.tap(HOTBAR + 2, 0, SHIFT)
    c.r("save-all flush")
    time.sleep(1)
    c.srv.proc.kill()
    c.srv.proc.wait()
    c.restart()
    c.bot, c.other = Bot("Tester", port=PORT), Bot("Other", port=PORT)
    c.r = c.srv.rcon
    time.sleep(1)
    c.check("what was saved before a crash adds up", inside(("stone", 6)), c.inside(slot(0)))
    c.r(f"{c.tp} Tester .5 {Y} .5 0 90")
    time.sleep(.3)
    c.bot.hold(0)
    c.open()
    c.tap(0, 0, SHIFT)
    c.close()
    c.check("and it opens as usual", (c.total("stone"), c.inside()) == (6, {}), c.r("data get entity Tester Inventory"))


@test
def lying_on_the_ground(c):
    c.fresh("backpack", "dirt 5")
    c.open()
    c.tap(HOTBAR + 1, 0, SHIFT)
    c.close()
    c.bot.seq += 1
    c.bot._send(41, varint(4) + block_pos(0, 0, 0) + b"\0" + varint(c.bot.seq))
    item = "@e[type=item,limit=1]"
    c.expect("it is dropped", "execute if entity @e[type=item]")
    c.r(f"data modify entity {item} PickupDelay set value 32767s")
    c.check("it never despawns", "-32768s" in c.r(f"data get entity {item} Age"), c.r(f"data get entity {item} Age"))
    c.r(f"{c.tp} Tester .5 {Y} -12.5")
    c.r(f"{c.tp} {item} 4.5 {Y} 4.5")
    c.r(f"summon tnt 5.5 {Y} 4.5 {{fuse:1}}")
    time.sleep(1)
    c.check("it survives an explosion", c.passes("execute if entity @e[type=item,nbt={Item:{id:\"minecraft:trial_key\"}}]"))
    c.r("execute as @e[type=item] unless data entity @s Item.components.\"minecraft:container\" run kill @s")
    c.r(f"setblock 14 {Y - 1} 4 lava")
    c.r(f"{c.tp} {item} 14.5 {Y - 1} 4.5")
    time.sleep(3)
    c.check("and lava", c.passes("execute if entity @e[type=item,nbt={Item:{id:\"minecraft:trial_key\"}}]"))
    c.r(f"setblock 14 {Y - 1} 4 grass_block")
    c.r("kill @e[type=item]")


@test
def what_a_right_click_does(c):
    marked = c.is_open

    def click_block(block, sneak=False):
        c.close()
        c.r(f"setblock 0 {Y} 3 {block}")
        c.bot.sneak(sneak)
        time.sleep(.3)
        c.bot.screen = None
        c.bot.place(0, Y, 3, "north")
        time.sleep(.5)

    c.fresh("backpack", "", rot=(0, 40))
    c.r(f"{c.tp} Tester .5 {Y} 1.5 0 40")
    for block, sneak, opens in (("stone", False, True), ("oak_stairs", False, True), ("oak_fence", False, True), ("chest", False, False), ("chest", True, True),
                                ("oak_door", False, False), ("lever", False, False)):
        click_block(block, sneak)
        c.check(f"on {block}{' sneaking' if sneak else ''} it {'opens' if opens else 'stays shut'}", marked() == opens, c.r("data get entity Tester Inventory"))
    click_block("air")
    c.bot.sneak(False)
    c.close()
    c.r("item replace entity Tester weapon.offhand from entity Tester container.0")
    c.r("item replace entity Tester container.0 with dirt")
    off = lambda: c.bot._send(67, varint(1) + varint(c.bot.seq) + struct.pack(">ff", 0, 0))
    c.bot.look(0, 0)
    off()
    time.sleep(.4)
    c.check("not from the off hand with something in the main hand", not marked())
    c.r("item replace entity Tester container.0 with air")
    time.sleep(.2)
    c.bot.screen = None
    off()
    c.check("but with an empty main hand", wait_for(lambda: c.bot.screen, 3) and marked())
    c.close()
    c.fresh("stick", "dirt", "backpack")
    c.bot.screen = None
    c.say("backpack", c.bot)
    c.check("/backpack opens one from any slot", wait_for(lambda: c.bot.screen, 3) and marked())
    c.close()
    c.r('item modify entity Tester container.2 {type:"minecraft:set_name",name:"Tools"}')
    c.bot.hold(2)
    time.sleep(.2)
    c.open()
    c.close()
    c.check("a renamed one keeps its name", c.value(slot(2) + '.components."minecraft:custom_name"') == "Tools", c.value(slot(2) + '.components."minecraft:custom_name"'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of other plugins to test with")
    a = ap.parse_args()
    failed = 0
    plugins = [ROOT / "dist/Backpack.jar"]
    plugins += [p for n in ("EssentialsX", "LuckPerms", "GriefPrevention") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1]]
    srv = Server("paper", plugins)
    try:
        srv.start()
        for command in ("forceload add -16 -16 32 16", "gamerule spawn_mobs false"):
            srv.rcon(command)
        settings = srv.dir / "plugins/GriefPreventionData/config.yml"
        if settings.exists():  # it makes players who left wait before they come back
            settings.write_text(re.sub(r"(LoginCooldownSeconds:) \d+", r"\1 0", settings.read_text()))
            srv.rcon("griefprevention:gpreload")
        bot, other = Bot("Tester", port=PORT), Bot("Other", port=PORT)
        time.sleep(5)  # EssentialsX protects players who just joined
        for fn in TESTS:
            if not any(k in fn.__name__ for k in a.k.split(",")):
                continue
            c = PackCtx(srv, bot, other)
            c.restart = lambda: restart(srv)
            err = None
            try:
                fn(c)
            except Failed as e:
                err = str(e)
            except Exception:  # noqa: BLE001
                err = traceback.format_exc()
            bot, other = c.bot, c.other
            failed += bool(err)
            print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
        log = "".join(f.read_text(errors="replace") for f in srv.dir.glob("out*.log"))
        bad = [l for l in log.splitlines() if "[Backpack]" in l and ("ERROR" in l or "WARN" in l) or "dev.mobnet" in l or "Could not pass event" in l]
        print("plugin errors in the log:", bad[:5] or "none")
        failed += bool(bad)
    finally:
        srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
