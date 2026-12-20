"""End-to-end checks for the datapack, with real (bot) players on a real 26.3 server.

    python3 tests/run_tests.py                  # vanilla server
    python3 tests/run_tests.py --server paper   # Paper (keeps game rules per dimension)
    python3 tests/run_tests.py --server both
    python3 tests/run_tests.py -k grave         # only tests whose name contains "grave"
    python3 tests/run_tests.py --server paper --plugins ~/plugins   # with your plugin jars

Needs Java 25 and internet the first time (the server jar is cached in tests/.cache).
The bots are minimal clients (tests/mcbot.py): they click, place, sneak and die like a
player, so every check goes through the same path as in game. Exit code 1 if any check fails.
"""
import argparse
import json
import math
import re
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import Bot, wait_for  # noqa: E402
from server import ROOT, Server  # noqa: E402

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class Failed(Exception):
    pass


class Ctx:
    def __init__(self, srv, bot, other):
        self.srv, self.r, self.bot, self.other = srv, srv.rcon, bot, other
        # after `execute ... run`, plugins on Paper can catch a bare `tp` (EssentialsX's ignores the dimension)
        self.tp = "minecraft:tp" if srv.kind == "paper" else "tp"
        self.checks = []

    def check(self, what, ok, detail=""):
        self.checks.append((what, bool(ok), detail))
        if not ok:
            raise Failed(f"{what}: {detail}")

    def passes(self, command):
        """True if an `execute if/unless ...` command passes."""
        return self.r(command).startswith("Test passed")

    def expect(self, what, command, timeout=3.0):
        ok = wait_for(lambda: self.passes(command), timeout)
        self.check(what, ok, f"`{command}` -> {self.r(command)!r}")

    def expect_not(self, what, command, wait=1.0):
        time.sleep(wait)
        self.check(what, not self.passes(command), f"`{command}` passed but should not")

    def number(self, command):
        out = self.r(command)
        m = re.search(r"(-?\d+(?:\.\d+)?)[fdbsL]?\s*$", out) or re.search(r"(-?\d+)", out)
        if not m:
            raise Failed(f"no number in `{command}` -> {out!r}")
        return float(m.group(1))

    def reset_player(self, name="Tester", dim="minecraft:overworld", pos=(0.5, -60, 0.5), rot=(0, 0)):
        for c in (f"gamemode survival {name}", f"clear {name}", f"xp set {name} 0 levels",
                  f"xp set {name} 0 points", f"effect clear {name}", f"scoreboard players set {name} mobnet.xpcd 0",
                  f"execute in {dim} run {self.tp} {name} {pos[0]} {pos[1]} {pos[2]} {rot[0]} {rot[1]}"):
            self.r(c)
        time.sleep(0.3)


def look_rotation(eye, target):
    dx, dy, dz = (t - e for t, e in zip(target, eye))
    yaw = -math.degrees(math.atan2(dx, dz))
    pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    return yaw, pitch


def ray_box(origin, direction, lo, hi):
    """Distance along the ray to an axis-aligned box, or None."""
    tmin, tmax = 0.0, math.inf
    for o, d, a, b in zip(origin, direction, lo, hi):
        if abs(d) < 1e-12:
            if o < a or o > b:
                return None
            continue
        t1, t2 = (a - o) / d, (b - o) / d
        tmin, tmax = max(tmin, min(t1, t2)), min(tmax, max(t1, t2))
    return tmin if tmin <= tmax else None


def look_vector(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return (-math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p))


def recipe_item(name):
    """A /give argument for a recipe's result, so tests use exactly what players craft."""
    result = json.loads((ROOT / f"data/mobnet/recipe/{name}.json").read_text())["result"]
    comps = ",".join(f"{k}={json.dumps(v)}" for k, v in result.get("components", {}).items())
    return f"{result['id']}[{comps}]"


EYE = 1.62
SILK = 'minecraft:diamond_pickaxe[enchantments={"minecraft:silk_touch":1}]'


# ---------------------------------------------------------------- loading


@test
def pack_loads(c):
    c.check("no datapack errors in the server log", not c.srv.errors(), "\n".join(c.srv.errors()))
    c.check("datapack enabled", "file/mobnet" in c.r("datapack list enabled"), c.r("datapack list enabled"))
    for name in ("mob_net", "unbreakable_upgrade", "trade_ledger", "unbreakable/diamond_pickaxe"):
        c.r(f"recipe take Tester mobnet:{name}")
        out = c.r(f"recipe give Tester mobnet:{name}")
        c.check(f"recipe mobnet:{name} exists", "Unlocked 1" in out, out)


@test
def keep_inventory_in_every_dimension(c):
    for dim in ("overworld", "the_nether", "the_end"):
        out = c.r(f"execute in minecraft:{dim} run gamerule keep_inventory")
        c.check(f"keep_inventory on in {dim}", out.endswith("true"), out)


# ---------------------------------------------------------------- gravestones


def count(c, item):
    out = c.r(f"clear Tester {item} 0")
    m = re.search(r"Found (\d+)", out)
    return int(m.group(1)) if m else 0


bottles = count



def grave_roundtrip(c, dim, pos):
    x, y, z = pos
    if dim != "minecraft:overworld":
        c.r(f"execute in {dim} run forceload add {x - 16} {z - 16} {x + 16} {z + 16}")
        c.r(f"execute in {dim} run fill {x - 4} {y - 1} {z - 4} {x + 4} {y - 1} {z + 4} minecraft:obsidian")
        c.r(f"execute in {dim} run fill {x - 4} {y} {z - 4} {x + 4} {y + 3} {z + 4} minecraft:air")
    c.r("kill @e[tag=mobnet.grave]")
    c.r("data modify storage mobnet:graves list set value []")
    c.r("data modify storage mobnet:backup graves set value []")
    c.reset_player(dim=dim, pos=(x + 0.5, y, z + 0.5))
    for cmd in ("give Tester minecraft:diamond_sword", "give Tester minecraft:dirt 64",
                "item replace entity Tester container.20 with minecraft:torch 12",
                "item replace entity Tester armor.head with minecraft:iron_helmet",
                "item replace entity Tester weapon.offhand with minecraft:shield",
                "xp set Tester 5 levels"):
        c.r(cmd)
    c.r("kill Tester")
    grave = "@e[type=marker,tag=mobnet.grave_data,limit=1]"
    c.expect("a grave is made", f"execute if entity {grave}")
    time.sleep(0.3)
    n = c.r("execute if entity @e[type=marker,tag=mobnet.grave_data]")
    c.check("exactly one grave", n.endswith("Count: 1"), n)
    c.expect("the grave holds the inventory", f"execute if data entity {grave} data.inv[{{id:\"minecraft:diamond_sword\"}}]")
    c.expect("the grave holds slot 20", f"execute if data entity {grave} data.inv[{{Slot:20b,id:\"minecraft:torch\"}}]")
    c.expect("the grave holds armour", f"execute if data entity {grave} data.eq.head{{id:\"minecraft:iron_helmet\"}}")
    c.expect("the grave holds the offhand", f"execute if data entity {grave} data.eq.offhand{{id:\"minecraft:shield\"}}")
    c.check("the grave holds the XP", c.number(f"data get entity {grave} data.levels") == 5)
    c.check("the bot respawned", wait_for(lambda: c.bot.alive, 5))
    c.expect("the player gets a Grave Compass",
             "execute if items entity Tester container.* minecraft:compass[minecraft:custom_data~{mobnet:{}}]")
    c.expect_not("the player's items are not duplicated", "execute if items entity Tester container.* minecraft:diamond_sword", 0.2)

    c.r("scoreboard players set Tester mobnet.graves 1")
    c.check("/trigger mobnet.graves runs and resets",
            wait_for(lambda: c.number("scoreboard players get Tester mobnet.graves") == 0, 3))

    # someone else punches it: nothing happens
    c.reset_player("Other", dim=dim, pos=(x + 2.5, y, z + 0.5), rot=(90, 30))
    eid = wait_for(lambda: c.other.find("interaction", (x + 0.5, y, z + 0.5)), 5)
    c.check("the other player sees the grave", eid, f"tracked: {c.other.entities}")
    c.other.attack(eid)
    c.expect_not("another player cannot open it", "execute unless entity @e[type=marker,tag=mobnet.grave_data]")
    c.expect_not("another player gets nothing", "execute if items entity Other container.* minecraft:diamond_sword", 0)

    # the Mob Net leaves a string in mobnet:tmp slot; the grave used to read the same key and
    # silently lost every inventory item (the v1.6.1 bug). Recreate that state first.
    c.r('data modify storage mobnet:tmp slot set value "weapon.mainhand"')
    c.check("the grave is backed up", c.passes(f"execute if data storage mobnet:backup graves[0].inv[0]"))

    # the owner punches it
    c.r(f"execute in {dim} run {c.tp} Tester {x + 2.5} {y} {z + 0.5} 90 30")
    time.sleep(0.5)
    eid = wait_for(lambda: c.bot.find("interaction", (x + 0.5, y, z + 0.5)), 5)
    c.check("the owner sees the grave", eid)
    c.bot.attack(eid)
    c.expect("the grave is removed", "execute unless entity @e[tag=mobnet.grave]")
    c.expect("inventory is back", "execute if items entity Tester container.* minecraft:diamond_sword")
    c.check("stack sizes are kept", count(c, "minecraft:dirt") == 64)
    c.expect("slot 20 is back", "execute if items entity Tester container.20 minecraft:torch")
    c.expect("armour is back", "execute if items entity Tester armor.head minecraft:iron_helmet")
    c.expect("offhand is back", "execute if items entity Tester weapon.offhand minecraft:shield")
    c.check("XP is back", c.number("xp query Tester levels") == 5)
    c.expect("the Grave Compass is taken back",
             "execute unless items entity Tester container.* minecraft:compass[minecraft:custom_data~{mobnet:{}}]")
    c.check("the grave list is empty", "[]" in c.r("data get storage mobnet:graves list"))
    c.check("the backup is removed after pickup", "[]" in c.r("data get storage mobnet:backup graves"))


@test
def grave_overworld(c):
    grave_roundtrip(c, "minecraft:overworld", (100, -60, 0))


@test
def grave_nether(c):
    grave_roundtrip(c, "minecraft:the_nether", (0, 70, 0))


@test
def grave_end(c):
    grave_roundtrip(c, "minecraft:the_end", (100, 70, 100))


@test
def grave_recover_from_backup(c):
    c.r("kill @e[tag=mobnet.grave]")
    c.r("data modify storage mobnet:graves list set value []")
    c.r("data modify storage mobnet:backup graves set value []")
    c.reset_player(pos=(140.5, -60, 0.5))
    c.r("give Tester minecraft:golden_apple 3")
    c.r("kill Tester")
    c.expect("a grave is made", "execute if entity @e[type=marker,tag=mobnet.grave_data]")
    c.check("the bot respawned", wait_for(lambda: c.bot.alive, 5))
    gid = int(c.number("data get storage mobnet:backup graves[0].id"))
    c.r("kill @e[tag=mobnet.grave]")  # the grave is lost somehow
    c.r(f"execute as Tester at @s run function mobnet:grave/recover {{id:{gid}}}")
    # slot 0 holds the Grave Compass, so the apples are dropped at the player and picked up
    c.check("an op can give the items back from the backup",
            wait_for(lambda: count(c, "minecraft:golden_apple") == 3, 3))
    c.check("the backup is used up", "[]" in c.r("data get storage mobnet:backup graves"))


def die_at(c, dim, pos, items=("minecraft:diamond_sword",)):
    """Kill the bot at pos (feet), holding items; returns once its grave exists."""
    c.r("kill @e[tag=mobnet.grave]")
    c.r("data modify storage mobnet:graves list set value []")
    c.r("data modify storage mobnet:backup graves set value []")
    c.r(f"execute in {dim} run {c.tp} Tester {pos[0]} {pos[1]} {pos[2]}")
    time.sleep(0.2)
    for item in items:
        c.r(f"give Tester {item}")
    c.r("kill Tester")
    c.expect("a grave is made", "execute if entity @e[type=marker,tag=mobnet.grave_data]")
    time.sleep(0.3)
    n = c.r("execute if entity @e[type=marker,tag=mobnet.grave_data]")
    c.check("exactly one grave", n.endswith("Count: 1"), n)
    c.check("the grave holds the items", c.passes(
        f"execute if data entity @e[type=marker,tag=mobnet.grave_data,limit=1] data.inv[{{id:\"{items[0]}\"}}]"))
    c.check("the bot respawned", wait_for(lambda: c.bot.alive, 5))


def grave_at(c, dim):
    """Block position of the grave, and whether a player could stand at it."""
    g = "@e[type=marker,tag=mobnet.grave_data,limit=1]"
    pos = [math.floor(c.number(f"data get entity {g} Pos[{i}] 1000") / 1000) for i in range(3)]
    # `if function` can't end a command, so run something harmless after it
    ok = "players online" in c.r(f"execute in {dim} positioned {pos[0]} {pos[1]} {pos[2]} "
                                 "if function mobnet:grave/spot/ok run list")
    return pos, ok


@test
def grave_out_of_lava(c):
    # a 7x7 lava pool, one deep, in the grass; die in the middle of it
    x, y, z = 160, -60, 0
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r(f"fill {x - 3} {y - 1} {z - 3} {x + 3} {y - 1} {z + 3} minecraft:lava")
    die_at(c, "minecraft:overworld", (x + 0.5, y - 1, z + 0.5))
    pos, ok = grave_at(c, "minecraft:overworld")
    c.check("the grave is not in lava, and on solid ground", ok, f"grave at {pos}")
    c.check("it is on the nearest shore", math.dist(pos, (x, y - 1, z)) <= 4.5, f"grave at {pos}")
    c.r(f"fill {x - 3} {y - 1} {z - 3} {x + 3} {y - 1} {z + 3} minecraft:grass_block")


@test
def grave_out_of_a_lava_lake(c):
    # a lava lake too wide to find a shore within 8 blocks: back to where they last stood
    x, y, z = 160, -60, -200
    c.r(f"forceload add {x - 32} {z - 32} {x + 32} {z + 32}")
    c.reset_player(pos=(x - 14.5, y, z + 0.5))
    time.sleep(1.5)  # the pack remembers a safe spot once a second
    c.r(f"fill {x - 12} {y - 3} {z - 12} {x + 12} {y - 1} {z + 12} minecraft:lava")  # bedrock stays
    die_at(c, "minecraft:overworld", (x + 0.5, y - 1, z + 0.5))
    pos, ok = grave_at(c, "minecraft:overworld")
    c.check("the grave is where the player last stood", pos == [x - 15, y, z], f"grave at {pos}")
    c.check("and a player can stand there", ok)


@test
def grave_out_of_the_void(c):
    # negative coordinates on purpose: positions must round down, not toward zero
    x, y, z = -181, -60, -21
    c.r(f"forceload add {x - 16} {z - 16} {x + 16} {z + 16}")
    c.reset_player(pos=(x + 0.3, y, z + 0.7))
    time.sleep(1.5)
    die_at(c, "minecraft:overworld", (x + 0.5, -100, z + 0.5))
    pos, ok = grave_at(c, "minecraft:overworld")
    c.check("the grave is where the player last stood", pos == [x, y, z], f"grave at {pos}")
    c.check("and a player can stand there", ok)


@test
def grave_out_of_the_end_void(c):
    # nowhere safe to go back to and nothing below: a block at y 64 to stand on
    x, z = 600, 600
    c.r(f"execute in minecraft:the_end run forceload add {x - 16} {z - 16} {x + 16} {z + 16}")
    c.r("scoreboard players reset Tester mobnet.sok")
    die_at(c, "minecraft:the_end", (x + 0.5, -10, z + 0.5))
    pos, ok = grave_at(c, "minecraft:the_end")
    c.check("the grave is at y 64 above the death spot", pos == [x, 64, z], f"grave at {pos}")
    c.check("with a block under it", c.passes(f"execute in minecraft:the_end if block {x} 63 {z} minecraft:cobblestone"))
    c.check("and a player can stand there", ok)


# ---------------------------------------------------------------- right-click harvest

CROPS = [  # block, ripe state, soil, an item the harvest drops
    ("minecraft:wheat", "age=7", "minecraft:farmland", "minecraft:wheat"),
    ("minecraft:carrots", "age=7", "minecraft:farmland", "minecraft:carrot"),
    ("minecraft:potatoes", "age=7", "minecraft:farmland", "minecraft:potato"),
    ("minecraft:beetroots", "age=3", "minecraft:farmland", "minecraft:beetroot"),
    ("minecraft:nether_wart", "age=3", "minecraft:soul_sand", "minecraft:nether_wart"),
]


@test
def harvest_with_hoe(c):
    x0, y, z = 200, -60, 0
    for i, (block, ripe, soil, drop) in enumerate(CROPS):
        x = x0 + i * 10
        c.r("kill @e[type=item]")
        c.r(f"setblock {x + 3} {y - 1} {z} {soil}")
        c.r(f"setblock {x + 3} {y} {z} {block}[{ripe}]")
        c.reset_player(pos=(x + 0.5, y, z + 0.5))
        c.r("item replace entity Tester weapon.mainhand with minecraft:iron_hoe")
        name = block.split(":")[1]
        for target in ((x + 3.5, y + 0.5, z + 0.5), (x + 3.5, y + 0.95, z + 0.5)):  # side, and near the top
            eye = (x + 0.5, y + EYE, z + 0.5)
            yaw, pitch = look_rotation(eye, target)
            c.r(f"tp Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
            box = "@e[type=interaction,tag=mobnet.harvest_box,limit=1]"
            c.expect(f"{name}: a click box appears on the ripe crop", f"execute if entity {box}")
            w, h = c.number(f"data get entity {box} width"), c.number(f"data get entity {box} height")
            d = look_vector(yaw, pitch)
            t_box = ray_box(eye, d, (x + 3.5 - w / 2, y, z + 0.5 - w / 2), (x + 3.5 + w / 2, y + h, z + 0.5 + w / 2))
            t_block = ray_box(eye, d, (x + 3, y, z), (x + 4, y + 1, z + 1))
            c.check(f"{name}: the client would click the box, not the crop",
                    t_box is not None and t_block is not None and t_box < t_block,
                    f"box at {t_box}, crop block at {t_block}")
        eid = wait_for(lambda: c.bot.find("interaction", (x + 3.5, y, z + 0.5)), 3)
        c.check(f"{name}: the player sees the box", eid)
        c.bot.interact(eid)
        c.expect(f"{name}: replanted at age 0", f"execute if block {x + 3} {y} {z} {block}[age=0]")
        ok = wait_for(lambda: c.passes(f"execute if items entity Tester container.* {drop}")
                      or c.passes(f"execute if entity @e[type=item,nbt={{Item:{{id:\"{drop}\"}}}}]"), 3)
        c.check(f"{name}: harvest dropped", ok)
        c.expect(f"{name}: hoe took 1 damage", "execute if items entity Tester weapon.mainhand minecraft:iron_hoe[minecraft:damage=1]")

    # no box when it is not ripe, or without a hoe
    x = x0 + 60
    c.r(f"setblock {x + 3} {y - 1} {z} minecraft:farmland")
    c.r(f"setblock {x + 3} {y} {z} minecraft:wheat[age=3]")
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r("item replace entity Tester weapon.mainhand with minecraft:iron_hoe")
    yaw, pitch = look_rotation((x + 0.5, y + EYE, z + 0.5), (x + 3.5, y + 0.5, z + 0.5))
    c.r(f"tp Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
    c.expect_not("no box on an unripe crop", "execute if entity @e[type=interaction,tag=mobnet.harvest_box]")
    c.r(f"setblock {x + 3} {y} {z} minecraft:wheat[age=7]")
    c.r("item replace entity Tester weapon.mainhand with minecraft:stick")
    c.expect_not("no box without a hoe", "execute if entity @e[type=interaction,tag=mobnet.harvest_box]")
    c.r("item replace entity Tester weapon.mainhand with minecraft:iron_hoe[minecraft:damage=249]")
    c.expect("box with a nearly broken hoe", "execute if entity @e[type=interaction,tag=mobnet.harvest_box]")
    eid = wait_for(lambda: c.bot.find("interaction", (x + 3.5, y, z + 0.5)), 3)
    c.bot.interact(eid)
    c.expect("the last durability point breaks the hoe", "execute unless items entity Tester weapon.mainhand minecraft:iron_hoe")


# ---------------------------------------------------------------- silk touch


@test
def silk_touch_spawner(c):
    x, y, z = 300, -60, 0
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    spawner = f"minecraft:spawner{{SpawnData:{{entity:{{id:\"minecraft:zombie\"}}}}}}"
    c.r(f"setblock {x + 2} {y} {z} {spawner}")
    c.r(f"loot give Tester mine {x + 2} {y} {z} minecraft:diamond_pickaxe")
    c.expect_not("no spawner without Silk Touch", "execute if items entity Tester container.* minecraft:spawner", 0.2)
    c.r(f"loot replace entity Tester weapon.mainhand mine {x + 2} {y} {z} {SILK}")
    c.expect("Silk Touch gives a spawner that remembers its mob",
             'execute if items entity Tester weapon.mainhand minecraft:spawner[minecraft:custom_data~{mobnet:{spawner:"minecraft:zombie"}}]')
    c.r(f"setblock {x + 2} {y} {z} minecraft:air")
    c.r(f"setblock {x + 4} {y} {z} minecraft:spawner")
    c.r(f"loot give Tester mine {x + 4} {y} {z} {SILK}")
    c.expect("an empty spawner drops a plain spawner",
             "execute if items entity Tester container.* minecraft:spawner[!minecraft:custom_data]")
    c.r(f"setblock {x + 4} {y} {z} minecraft:air")

    # place it, as a player looking at the spot
    yaw, pitch = look_rotation((x + 0.5, y + EYE, z + 0.5), (x + 2.5, y, z + 0.5))
    c.r(f"tp Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
    time.sleep(0.3)
    c.bot.place(x + 2, y - 1, z, "up")
    c.expect("the spawner is placed", f"execute if block {x + 2} {y} {z} minecraft:spawner")
    c.expect("the placed spawner spawns its mob",
             f'execute if data block {x + 2} {y} {z} SpawnData.entity{{id:"minecraft:zombie"}}')


@test
def silk_touch_budding_amethyst(c):
    x, y, z = 320, -60, 0
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r(f"setblock {x + 2} {y} {z} minecraft:budding_amethyst")
    c.r(f"loot give Tester mine {x + 2} {y} {z} minecraft:diamond_pickaxe")
    c.expect_not("nothing without Silk Touch", "execute if items entity Tester container.* minecraft:budding_amethyst", 0.2)
    c.r(f"loot give Tester mine {x + 2} {y} {z} {SILK}")
    c.expect("Silk Touch drops budding amethyst", "execute if items entity Tester container.* minecraft:budding_amethyst")


# ---------------------------------------------------------------- XP bottles




@test
def xp_bottles(c):
    x, y, z = 340, -60, 0
    c.r(f"setblock {x + 1} {y} {z} minecraft:enchanting_table")
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r("item replace entity Tester weapon.mainhand with minecraft:glass_bottle 4")
    c.r("xp set Tester 30 levels")
    time.sleep(0.5)
    c.check("nothing happens without sneaking", bottles(c, "minecraft:experience_bottle") == 0)
    before = c.number("xp query Tester levels")
    c.bot.sneak(True)
    ok = wait_for(lambda: bottles(c, "minecraft:experience_bottle") == 4, 4)
    c.bot.sneak(False)
    c.check("sneaking by the table fills every bottle", ok, f"{bottles(c, 'minecraft:experience_bottle')} filled")
    c.check("the empty bottles are used", bottles(c, "minecraft:glass_bottle") == 0)
    c.check("XP was paid", c.number("xp query Tester levels") < before)

    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r("item replace entity Tester weapon.mainhand with minecraft:glass_bottle 4")
    c.bot.sneak(True)
    time.sleep(1)
    c.bot.sneak(False)
    c.check("no XP, no bottles", bottles(c, "minecraft:experience_bottle") == 0)

    c.reset_player(pos=(x + 10.5, y, z + 0.5))
    c.r("item replace entity Tester weapon.mainhand with minecraft:glass_bottle 4")
    c.r("xp set Tester 30 levels")
    c.bot.sneak(True)
    time.sleep(1)
    c.bot.sneak(False)
    c.check("nothing away from a table", bottles(c, "minecraft:experience_bottle") == 0)


# ---------------------------------------------------------------- villagers

OFFERS = ('Offers:{Recipes:[{buy:{id:"minecraft:wheat",count:20},sell:{id:"minecraft:emerald",count:1},maxUses:16,uses:16},'
          '{buy:{id:"minecraft:emerald",count:1},sell:{id:"minecraft:bread",count:6},maxUses:16,uses:3}]}')
FARMER = 'VillagerData:{profession:"minecraft:farmer",level:1,type:"minecraft:plains"}'


def used_trades(c, sel):
    return c.passes(f"execute if data entity {sel} Offers.Recipes[{{uses:16}}]") or \
        c.passes(f"execute if data entity {sel} Offers.Recipes[{{uses:3}}]")


@test
def villagers_restock_every_5_minutes(c):
    x, y, z = 360, -60, 0
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r(f"summon minecraft:villager {x + 3.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_restock\"],{FARMER},{OFFERS}}}")
    sel = "@e[tag=t_restock,limit=1]"
    c.check("set up with used trades", used_trades(c, sel))
    c.r("scoreboard players set #restock mobnet.tmp 5990")
    c.check("trades restock on the timer", wait_for(lambda: not used_trades(c, sel), 3))
    c.r(f"kill {sel}")


@test
def trade_ledger(c):
    x, y, z = 380, -60, 0
    c.r("recipe take Tester mobnet:trade_ledger")
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r("give Tester minecraft:emerald")
    c.check("picking up an emerald unlocks the recipe",
            wait_for(lambda: "Took 1" in c.r("recipe take Tester mobnet:trade_ledger"), 3))
    c.r("clear Tester")

    c.r(f"summon minecraft:villager {x + 2.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_ledger\"],{FARMER},{OFFERS}}}")
    sel = "@e[tag=t_ledger,limit=1]"
    yaw, pitch = look_rotation((x + 0.5, y + EYE, z + 0.5), (x + 2.5, y + 1.2, z + 0.5))
    c.r(f"tp Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
    c.r(f"item replace entity Tester weapon.mainhand with {recipe_item('trade_ledger')}")
    eid = wait_for(lambda: c.bot.find("villager", (x + 2.5, y, z + 0.5)), 3)
    c.check("the player sees the villager", eid)

    c.bot.interact(eid)
    c.check("right-click restocks every trade", wait_for(lambda: not used_trades(c, sel), 3))
    c.expect("the ledger loses 1 durability", "execute if items entity Tester weapon.mainhand minecraft:paper[minecraft:damage=1]")
    c.bot.close_screen()
    time.sleep(0.3)
    c.bot.interact(eid)
    c.expect_not("no durability lost when nothing was used",
                 "execute if items entity Tester weapon.mainhand minecraft:paper[minecraft:damage=2]")
    c.bot.close_screen()

    c.r(f"data modify entity {sel} Offers.Recipes[0].uses set value 16")
    c.r("item modify entity Tester weapon.mainhand {type:\"minecraft:set_components\",components:{\"minecraft:damage\":15}}")
    time.sleep(0.3)
    c.bot.interact(eid)
    c.expect("the 16th restock breaks the ledger", "execute unless items entity Tester weapon.mainhand minecraft:paper")
    c.bot.close_screen()
    c.r(f"kill {sel}")


# ---------------------------------------------------------------- creepers and endermen


def griefing(c):
    return [c.r(f"execute in minecraft:{d} run gamerule mob_griefing").endswith("true")
            for d in ("overworld", "the_nether", "the_end")]


@test
def creepers_do_not_break_blocks(c):
    x, y, z = 400, -60, 0
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r("effect give Tester minecraft:resistance 30 4 true")
    c.r(f"fill {x + 4} {y - 3} {z - 3} {x + 10} {y - 1} {z + 3} minecraft:stone")
    c.r(f"fill {x + 4} {y - 3} {z + 20} {x + 10} {y - 1} {z + 26} minecraft:stone")  # reference copy
    c.check("mob griefing is on with no creeper about", wait_for(lambda: all(griefing(c)), 3))
    c.r(f"summon minecraft:creeper {x + 7.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_creeper\"]}}")
    c.check("a creeper near a player turns mob griefing off everywhere",
            wait_for(lambda: not any(griefing(c)), 3), str(griefing(c)))
    c.r("data merge entity @e[tag=t_creeper,limit=1] {Fuse:1s,ignited:1b}")
    c.expect("the creeper exploded", "execute unless entity @e[tag=t_creeper]")
    time.sleep(0.3)
    c.check("no blocks were destroyed",
            c.passes(f"execute if blocks {x + 4} {y - 3} {z - 3} {x + 10} {y - 1} {z + 3} {x + 4} {y - 3} {z + 20} all"))
    c.expect("the block under the creeper is still there", f"execute if block {x + 7} {y - 1} {z} minecraft:stone")
    c.check("mob griefing comes back on", wait_for(lambda: all(griefing(c)), 3), str(griefing(c)))


@test
def endermen_cannot_take_blocks(c):
    for b in ("minecraft:grass_block", "minecraft:dirt", "minecraft:sand"):
        c.r(f"setblock 420 -60 0 {b}")
        c.check(f"endermen can't pick up {b}", not c.passes("execute if block 420 -60 0 #minecraft:enderman_holdable"))
    c.r("setblock 420 -60 0 minecraft:air")


# ---------------------------------------------------------------- mob net


@test
def mob_net(c):
    x, y, z = 440, -60, 0
    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    c.r(f"summon minecraft:pig {x + 2.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_pig\"]}}")
    c.r(f"item replace entity Tester weapon.mainhand with {recipe_item('mob_net')}")
    yaw, pitch = look_rotation((x + 0.5, y + EYE, z + 0.5), (x + 2.5, y + 0.5, z + 0.5))
    c.r(f"tp Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
    c.bot.rot = (yaw, pitch)
    time.sleep(0.3)
    c.bot.use_item()
    c.expect("the pig is caught", "execute unless entity @e[tag=t_pig]")
    c.expect("the net holds it", "execute if items entity Tester weapon.mainhand *[minecraft:custom_data~{mobnet:{full:true}}]")
    time.sleep(0.5)
    c.bot.use_item()
    c.expect("the pig is released", "execute if entity @e[tag=t_pig]")
    c.expect("the net is empty again", "execute unless items entity Tester weapon.mainhand *[minecraft:custom_data~{mobnet:{full:true}}]")
    c.r("kill @e[tag=t_pig]")


# ---------------------------------------------------------------- runner


def run(kind, only, plugins=()):
    srv = Server(kind, plugins).start()
    results = []
    try:
        srv.rcon("forceload add -16 -32 480 32")  # every overworld test area stays loaded
        bot, other = Bot("Tester"), Bot("Other")
        time.sleep(1)
        for fn in TESTS:
            if only and only not in fn.__name__:
                continue
            c = Ctx(srv, bot, other)
            err = None
            try:
                fn(c)
            except Failed as e:
                err = str(e)
            except Exception:  # noqa: BLE001
                err = traceback.format_exc()
            results.append((fn.__name__, err, c.checks))
            print(f"[{kind}] {'PASS' if not err else 'FAIL'} {fn.__name__} ({sum(ok for _, ok, _ in c.checks)} checks)")
            if err:
                print("    " + err.replace("\n", "\n    "))
            if bot.closed or other.closed:
                print(f"    bot disconnected: {bot.closed or other.closed}")
                break
    finally:
        srv.stop()
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", choices=["vanilla", "paper", "both"], default="vanilla")
    ap.add_argument("-k", default="", help="only run tests whose name contains this")
    ap.add_argument("--plugins", default="", help="folder of plugin jars to install (Paper only)")
    a = ap.parse_args()
    failed = 0
    for kind in (["vanilla", "paper"] if a.server == "both" else [a.server]):
        plugins = sorted(Path(a.plugins).glob("*.jar")) if a.plugins and kind == "paper" else []
        failed += sum(1 for _, err, _ in run(kind, a.k, plugins) if err)
    print("all passed" if not failed else f"{failed} test(s) failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
