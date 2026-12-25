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
from server import PORT, ROOT, Server  # noqa: E402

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
    comps = ",".join(k if k.startswith("!") else f"{k}={json.dumps(v)}" for k, v in result.get("components", {}).items())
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
            # (the score is unset for one tick after it runs, so test it instead of reading it)
            wait_for(lambda: c.passes("execute if score Tester mobnet.graves matches 0"), 3))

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
def grave_shows_on_bedrock(c):
    """Geyser cannot show item displays, so a grave also has an armor stand wearing the gravestone."""
    die_at(c, "minecraft:overworld", (130, -60, 0))
    stand = "@e[type=armor_stand,tag=mobnet.grave_bedrock]"
    model = "@e[type=item_display,tag=mobnet.grave_model,limit=1]"
    c.expect("the grave has an armor stand", f"execute if entity {stand}")
    c.check("Java players see nothing extra", c.passes(
        f'execute if items entity {stand} armor.head minecraft:paper[item_model="minecraft:air"]'))
    turn = (c.number(f"data get entity {stand[:-1]},limit=1] Rotation[0]") - c.number(f"data get entity {model} Rotation[0]")) % 360
    c.check("it faces the same way as the Java model", turn == 180, turn)
    # graves from before this version get one too, and only one
    c.r(f"kill {stand}")
    c.r(f"tag {model} remove mobnet.has_bedrock")
    c.expect("an old grave gets its armor stand", f"execute if entity {stand}")
    time.sleep(0.3)
    n = c.r(f"execute if entity {stand}")
    c.check("only one armor stand", n.endswith("Count: 1"), n)
    c.r("execute as @e[type=marker,tag=mobnet.grave_data,limit=1] run scoreboard players operation #t mobnet.tmp = @s mobnet.grave")
    c.check("it belongs to the grave", c.passes(f"execute as {stand} if score @s mobnet.grave = #t mobnet.tmp"))
    gid = int(c.number("data get storage mobnet:backup graves[0].id"))
    c.r(f"execute as Tester at @s run function mobnet:grave/recover {{id:{gid}}}")
    c.expect("opening the grave removes it", "execute unless entity @e[tag=mobnet.grave]")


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


@test
def mob_net_players(c):
    x, y, z = 440, -60, 20
    full = "*[minecraft:custom_data~{mobnet:{full:true}}]"
    holds = f"execute if items entity Tester weapon.mainhand {full}"
    near = "execute at Tester if entity @a[name=Other,distance=..3,gamemode=%s]"
    caught = near % "spectator"
    free = "execute if entity @a[name=Other,gamemode=%s]"
    yaw, pitch = look_rotation((x + 0.5, y + EYE, z + 0.5), (x + 2.5, y + 1, z + 0.5))

    def catch(mode="survival"):
        c.r(f"item replace entity Tester weapon.mainhand with {recipe_item('mob_net')}")
        c.reset_player("Other", pos=(x + 2.5, y, z + 0.5))
        c.r(f"gamemode {mode} Other")
        c.r("give Other minecraft:diamond 3")
        c.r(f"execute in minecraft:overworld run {c.tp} Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
        time.sleep(1.2)  # long enough to remember where Other stood safely
        c.bot.use_item()
        c.expect(f"a {mode} player is caught", caught)
        c.expect("the net holds them", holds)

    c.reset_player(pos=(x + 0.5, y, z + 0.5))
    catch()
    c.expect("the net is named after them", "execute if items entity Tester weapon.mainhand "
             "*[minecraft:custom_model_data={strings:[\"minecraft:player\"]}]")
    c.r(f"{c.tp} Tester {x + 20.5} {y} {z + 0.5}")
    c.expect("they follow a walk", caught)
    c.r(f"{c.tp} Tester 100.5 {y} 0.5")
    c.expect("they follow a long teleport", caught)
    c.r(f"execute in minecraft:the_nether run {c.tp} Tester 0.5 100 0.5")
    c.expect("they follow into the Nether", caught)
    c.other.sneak(True)
    time.sleep(0.5)
    c.other.sneak(False)
    c.expect("sneaking does not get them out", caught)
    c.r("item replace entity Tester container.20 from entity Tester weapon.mainhand")
    c.r("item replace entity Tester weapon.mainhand with minecraft:air")
    c.expect_not("the net can be anywhere in the inventory", free % "survival")
    c.r("item replace entity Tester weapon.mainhand from entity Tester container.20")
    c.r("item replace entity Tester container.20 with minecraft:air")
    c.r(f"execute in minecraft:overworld run {c.tp} Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
    c.expect("and back", caught)
    time.sleep(1.5)
    c.bot.use_item()
    c.expect("they are released in front", f"execute positioned {x + 5} {y} {z + 0.5} if entity @a[name=Other,distance=..1,gamemode=survival]")
    c.expect("the net is empty again", f"execute unless items entity Tester weapon.mainhand {full}")
    c.check("they keep their items", count(c, "minecraft:diamond") == 0 and "3" in c.r("clear Other minecraft:diamond 0"))

    catch()
    c.r("scoreboard players set Other mobnet.nettime 5920")
    c.expect("they are still held just before 5 minutes", caught, 1)
    c.expect("after 5 minutes they get out next to the carrier", near % "survival", 10)
    c.expect_not("and stay out though the net is still carried", caught)
    c.expect("the net is still in hand", holds)
    c.bot.use_item()
    c.expect("a click empties it", f"execute unless items entity Tester weapon.mainhand {full}")
    catch()
    c.expect("the next catch starts a new 5 minutes", "execute if score Other mobnet.nettime matches ..1000")
    c.r("clear Tester")
    c.expect("and frees them as usual", free % "survival")

    catch("creative")
    c.r("clear Tester")
    c.expect("losing the net frees them in their old game mode", free % "creative")

    catch("adventure")
    c.r("item replace entity Tester container.20 from entity Tester weapon.mainhand")
    c.r("item replace entity Tester weapon.mainhand with minecraft:air")
    c.r(f"setblock {x} {y} {z + 3} minecraft:chest")
    c.r(f"item replace block {x} {y} {z + 3} container.0 from entity Tester container.20")
    c.r("item replace entity Tester container.20 with minecraft:air")
    c.expect("a chest does not hold them", free % "adventure")
    c.r(f"item replace entity Tester weapon.mainhand from block {x} {y} {z + 3} container.0")
    c.expect_not("a net they left does not catch them again", caught)
    c.bot.use_item()
    c.expect("it is emptied by a click", f"execute unless items entity Tester weapon.mainhand {full}")
    c.r(f"setblock {x} {y} {z + 3} air")

    catch()
    c.r("damage Tester 1000 minecraft:generic_kill")
    c.expect("the carrier dying frees them", free % "survival")
    c.expect("alive", "execute if entity @a[name=Other,nbt=!{Health:0.0f}]")
    wait_for(lambda: c.bot.alive, 5)
    time.sleep(1.5)

    catch()
    c.r(f"{c.tp} Tester {x + 0.5} -90 {z + 0.5}")
    c.expect("they follow into the void", caught)
    c.r("clear Tester")
    c.expect("out of the void they go back to solid ground",
             f"execute positioned {x + 2.5} {y} {z + 0.5} if entity @a[name=Other,distance=..2,gamemode=survival]")
    c.reset_player(pos=(x + 0.5, y, z + 0.5))

    third = Bot("Third", port=PORT)
    try:
        c.r(f"item replace entity Tester weapon.mainhand with {recipe_item('mob_net')}")
        c.reset_player("Other", pos=(x + 30.5, y, z + 0.5))
        c.reset_player("Third", pos=(x + 2.5, y, z + 0.5))
        c.r(f"{c.tp} Tester {x + 0.5} {y} {z + 0.5} {yaw:.3f} {pitch:.3f}")
        time.sleep(0.5)
        c.bot.use_item()
        c.expect("a third player is caught", (caught).replace("Other", "Third"))
        third.close()
        c.expect("they log off", "execute unless entity @a[name=Third]", 10)
        c.expect("the net still holds them", holds)
        c.r(f"{c.tp} Tester {x + 15.5} {y} {z + 0.5}")
        third = Bot("Third", port=PORT)
        c.expect("logging back in puts them back in the net", caught.replace("Other", "Third"))
        time.sleep(1.5)
        c.r("clear Tester")
        c.expect("and they still get their game mode back", (free % "survival").replace("Other", "Third"))
    finally:
        third.close()
    c.r("kill @e[type=item]")
    c.reset_player("Other")
    c.reset_player()


# ---------------------------------------------------------------- happy ghasts


@test
def happy_ghast_no_suffocation(c):
    x, y, z = 200, 0, 0
    kinds = {"plain": "", "harness": "", "baby": ",Age:-24000"}
    c.r("kill @e[type=item]")
    c.r(f"fill {x - 5} {y - 3} {z - 5} {x + 45} {y + 9} {z + 5} minecraft:stone")
    for i, (kind, nbt) in enumerate(kinds.items()):
        c.r(f"summon happy_ghast {x + i * 12 + 0.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_air\",\"t_{kind}\"]{nbt}}}")
    c.r("item replace entity @e[tag=t_harness] armor.body with minecraft:white_harness")
    c.r(f"summon cow {x + 38.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_cow\"]}}")
    time.sleep(3)
    c.check("the walls do suffocate: a cow is hurt", not c.passes("execute if entity @e[tag=t_cow,nbt={Health:10f}]"))
    for kind in kinds:
        health = c.r(f"data get entity @e[tag=t_{kind},limit=1] Health")
        c.check(f"a {kind} ghast is unhurt inside stone", health.endswith("20.0f"), health)
    c.expect("the harness stays on", "execute if items entity @e[tag=t_harness] armor.body minecraft:white_harness")
    c.r("damage @e[tag=t_plain,limit=1] 5 minecraft:arrow")
    health = c.r("data get entity @e[tag=t_plain,limit=1] Health")
    c.check("arrows still hurt", health.endswith("15.0f"), health)
    c.r(f"fill {x - 5} {y - 3} {z - 5} {x + 45} {y + 9} {z + 5} air")
    c.r("damage @e[tag=t_plain,limit=1] 1000 minecraft:arrow")
    c.expect("it can still be killed", "execute unless entity @e[tag=t_plain]")
    c.check("it drops nothing", c.passes("execute unless entity @e[type=item]"),
            c.r("execute as @e[type=item] run data get entity @s Item"))
    c.r("kill @e[tag=t_air]")
    c.r("kill @e[tag=t_cow]")
    c.r("kill @e[type=item]")


@test
def happy_ghast_armour(c):
    """Crafts one of each tier in a crafter, puts it on by hand, shoots the ghast, shears it off."""
    x, z = 560, 0
    c.r(f"forceload add {x - 16} {z - 16} {x + 16} {z + 16}")
    c.r("kill @e[type=item]")
    taken = {}
    for tier, colour in (("plain", "white"), ("iron", "white"), ("diamond", "red"), ("netherite", "light_blue")):
        item = f"minecraft:{colour}_harness"
        c.reset_player(pos=(x + 0.5, -60, z + 0.5))
        if tier != "plain":
            r = json.loads((ROOT / f"data/mobnet/recipe/harness/{tier}_{colour}.json").read_text())
            c.r(f"setblock {x + 8} -60 {z} minecraft:crafter[orientation=up_north]")
            for row, line in enumerate(r["pattern"]):
                for col, ch in enumerate(line):
                    if ch != " ":
                        c.r(f"item replace block {x + 8} -60 {z} container.{row * 3 + col} with {r['key'][ch]}")
            c.r(f"setblock {x + 9} -60 {z} minecraft:redstone_block")
            c.expect(f"{tier} is crafted", 'execute if entity @e[type=item,nbt={Item:{components:{"minecraft:item_model":"mobnet:harness/%s_%s"}}}]' % (tier, colour))
            c.r(f"item replace entity Tester weapon.mainhand from entity @e[type=item,limit=1] contents")
            c.r(f"fill {x + 8} -60 {z} {x + 9} -60 {z} air")
            c.r("kill @e[type=item]")
        else:
            c.r(f"item replace entity Tester weapon.mainhand with {item}")
        c.r(f"summon happy_ghast {x + 0.5} -58 {z + 4.5} {{NoAI:1b,Tags:[\"t_ghast\"]}}")
        eid = wait_for(lambda: c.bot.find("happy_ghast", (x + 0.5, -58, z + 4.5)), 5)
        c.bot.interact(eid)
        c.expect(f"right-click puts the {tier} harness on", f"execute if items entity @e[tag=t_ghast] armor.body {item}")
        time.sleep(0.3)  # armour counts from the next tick
        c.r("damage @e[tag=t_ghast,limit=1] 12 minecraft:arrow")
        taken[tier] = 20 - c.number("data get entity @e[tag=t_ghast,limit=1] Health")
        if tier == "netherite":
            time.sleep(1)
            c.r("item replace entity Tester weapon.mainhand with minecraft:shears")
            c.bot.interact(eid, sneaking=False)
            c.expect("shears take it off", "execute unless items entity @e[tag=t_ghast] armor.body *")
            c.expect("in one piece", 'execute if entity @e[type=item,nbt={Item:{components:{"minecraft:item_model":"mobnet:harness/netherite_light_blue"}}}]')
        c.r("kill @e[tag=t_ghast]")
        wait_for(lambda: not c.bot.find("happy_ghast", (x + 0.5, -58, z + 4.5)), 3)  # or the bot clicks the old one
        c.r("kill @e[type=item]")  # the harness it dropped
    c.check("a plain harness gives no protection", taken["plain"] == 12, taken)
    c.check("each tier protects more", taken["plain"] > taken["iron"] > taken["diamond"] > taken["netherite"], taken)
    print("    damage from 12:", taken)
    c.r("kill @e[type=item]")
    c.reset_player()


# ---------------------------------------------------------------- happy ghast ships


def ship_cells(c):
    n = int(c.number("scoreboard players get @e[tag=t_ghast,limit=1] mobnet.ship"))
    out = c.r("execute if data storage mobnet:ships list[{id:%d}].cells[]" % n)
    m = re.search(r"[Cc]ount: (\d+)", out)
    return int(m.group(1)) if m else 0


@test
def happy_ghast_ship(c):
    x, y, z = 60, -50, 20  # the ghast's block; its hollow is x,z -3..3 and y -1..6 around it
    c.r("kill @e[type=happy_ghast]")
    c.r(f"fill {x - 13} {y - 12} {z - 12} {x + 20} {y + 14} {z + 12} air")
    c.r(f"summon happy_ghast {x + 0.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_ghast\"]}}")
    c.r("item replace entity @e[tag=t_ghast] armor.body with minecraft:white_harness")
    c.r(f"setblock {x + 7} {y - 1} {z} minecraft:stone")  # the player's pillar, not part of the ship
    c.reset_player(pos=(x + 7.5, y, z + 0.5), rot=(90, 0))
    eye = (x + 7.5, y + EYE, z + 0.5)
    c.bot.rot = (90.0, 0.0)
    c.r("item replace entity Tester weapon.mainhand with minecraft:oak_planks 64")

    # the first block: sneak and right-click the space beside the ghast
    c.expect_not("no click box without sneaking", "execute if entity @e[type=interaction,tag=mobnet.ship_box]", 0.5)
    c.bot.sneak(True)
    box = (x + 4.5, y + 1, z + 0.5)
    c.expect("a click box appears beside the ghast", f"execute if entity @e[type=interaction,tag=mobnet.ship_box,x={box[0]},y={box[1]},z={box[2]},distance=..0.1]")
    eid = wait_for(lambda: c.bot.find("interaction", box), 3)
    c.check("the player sees the box", eid)
    c.bot.interact(eid)
    c.expect("the block is placed beside the ghast", f"execute if block {x + 4} {y + 1} {z} minecraft:oak_planks")
    c.check("one plank was used", count(c, "minecraft:oak_planks") == 63, count(c, "minecraft:oak_planks"))
    c.expect("the ghast is now a ship", "execute if entity @e[tag=t_ghast,tag=mobnet.ship]")
    c.bot.sneak(False)
    c.expect_not("the box goes when the player stops sneaking", "execute if entity @e[type=interaction,tag=mobnet.ship_box]", 0.5)

    # build on it like normal blocks: a plank, then a chest, each against the side facing the player
    for bx, item in ((x + 5, "minecraft:oak_planks"), (x + 6, "minecraft:chest")):
        c.r(f"item replace entity Tester weapon.mainhand with {item} 64")
        target = (bx + 0.0, y + 1.5, z + 0.5)
        c.bot.look(*look_rotation(eye, target))
        time.sleep(0.2)
        c.bot.place(bx - 1, y + 1, z, "east")
        c.expect(f"{item} placed", f"execute if block {bx} {y + 1} {z} {item}")
    c.expect("both joined the ship", "execute if data storage mobnet:ships list[].cells[2]")
    c.check("the ship has 3 blocks", ship_cells(c) == 3, c.r("data get storage mobnet:ships list"))
    c.r(f"item replace block {x + 6} {y + 1} {z} container.0 with minecraft:diamond 7")
    c.r(f"setblock {x + 6} {y} {z} minecraft:cobblestone")  # touches the chest, but was never placed by a player
    c.r(f"setblock {x + 4} {y + 2} {z} minecraft:torch")
    c.r(f"item replace entity Tester weapon.mainhand with minecraft:oak_planks 64")
    c.bot.look(*look_rotation(eye, (x + 7.5, y, z + 0.5)))
    time.sleep(0.2)
    c.bot.place(x + 7, y - 1, z, "south")  # next to the pillar, nowhere near the ship
    c.expect("a block away from the ship is placed", f"execute if block {x + 7} {y - 1} {z + 1} minecraft:oak_planks")
    c.check("but does not join it", ship_cells(c) == 3, ship_cells(c))

    # stand on the ship and fly 3 blocks east
    c.r(f"{c.tp} Tester {x + 5.5} {y + 2} {z + 0.5}")
    time.sleep(0.5)
    c.r(f"{c.tp} @e[tag=t_ghast] {x + 3.5} {y} {z + 0.5}")
    nx = x + 3
    c.expect("the ship moved with the ghast", f"execute if block {nx + 4} {y + 1} {z} minecraft:oak_planks if block {nx + 5} {y + 1} {z} minecraft:oak_planks if block {nx + 6} {y + 1} {z} minecraft:chest")
    c.expect("the chest kept its contents", f"execute if items block {nx + 6} {y + 1} {z} container.0 minecraft:diamond")
    c.check("all 7 diamonds", c.number(f"data get block {nx + 6} {y + 1} {z} Items[0].count") == 7)
    c.expect("its old place is empty", f"execute if block {x + 4} {y + 1} {z} minecraft:air if block {x + 5} {y + 1} {z} minecraft:air")
    c.expect("blocks it was never given stay behind", f"execute if block {x + 6} {y} {z} minecraft:cobblestone if block {x + 7} {y - 1} {z} minecraft:stone")
    c.expect("the player standing on it came along", f"execute if entity @a[name=Tester,x={nx + 5},y={y + 2},z={z},dx=0.99,dy=0.1,dz=0.99]")
    ok = wait_for(lambda: abs(c.bot.pos[0] - (nx + 5.5)) < 0.01 and abs(c.bot.pos[1] - (y + 2)) < 0.01, 3)
    c.check("the player's client moved too", ok, c.bot.pos)
    c.check("the torch was not part of it", c.passes(f"execute if block {x + 4} {y + 2} {z} minecraft:torch"))

    # something in the way: the ship waits, then goes when the way is clear
    c.r(f"setblock {nx + 7} {y + 1} {z} minecraft:obsidian")
    c.r(f"{c.tp} @e[tag=t_ghast] {nx + 1.5} {y} {z + 0.5}")
    c.expect_not("a blocked ship does not move", f"execute unless block {nx + 4} {y + 1} {z} minecraft:oak_planks", 0.5)
    c.check("and breaks nothing", c.passes(f"execute if block {nx + 7} {y + 1} {z} minecraft:obsidian"))
    c.r(f"setblock {nx + 7} {y + 1} {z} minecraft:air")
    nx += 1
    c.expect("it moves once the way is clear", f"execute if block {nx + 6} {y + 1} {z} minecraft:chest if block {nx + 4} {y + 1} {z} minecraft:oak_planks")

    # a broken block leaves the ship; up and west (into negative offsets) works too
    c.r(f"setblock {nx + 5} {y + 1} {z} minecraft:air")
    c.r(f"{c.tp} @e[tag=t_ghast] {nx - 1.5} {y + 2.3} {z - 0.5}")
    c.expect("the ship moves up and back", f"execute if block {nx + 2} {y + 3} {z - 1} minecraft:oak_planks if block {nx + 4} {y + 3} {z - 1} minecraft:chest")
    c.check("the broken block did not come back", c.passes(f"execute if block {nx + 3} {y + 3} {z - 1} minecraft:air"))
    c.check("the ship has 2 blocks", ship_cells(c) == 2, ship_cells(c))
    c.check("the chest still has its diamonds", c.number(f"data get block {nx + 4} {y + 3} {z - 1} Items[0].count") == 7)
    c.r("kill @e[tag=t_ghast]")


@test
def happy_ghast_ship_flight(c):
    """A player rides the ghast and flies it; a friend stands on the deck."""
    x, y, z = 100, -45, -20
    c.r("kill @e[type=happy_ghast]")
    c.r(f"fill {x - 13} {y - 12} {z - 12} {x + 25} {y + 14} {z + 12} air")
    c.r(f"summon happy_ghast {x + 0.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_ghast\"]}}")
    c.r("item replace entity @e[tag=t_ghast] armor.body with minecraft:white_harness")
    # a deck east of the ghast and a block west of it, laid out as a ship
    cells = [(4, 1, 0), (5, 1, 0), (6, 1, 0), (5, 1, 1), (-4, 0, 0)]
    c.r("scoreboard players set @e[tag=t_ghast] mobnet.ship 900")
    for k, v in zip(("ox", "oy", "oz"), (x, y, z)):
        c.r(f"scoreboard players set @e[tag=t_ghast] mobnet.{k} {v}")
    c.r("data remove storage mobnet:ships list[{id:900}]")
    c.r("data modify storage mobnet:ships list append value {id:900,cells:[%s]}" % ",".join(
        "{x:%d,y:%d,z:%d}" % cell for cell in cells))
    for dx, dy, dz in cells:
        c.r(f"setblock {x + dx} {y + dy} {z + dz} minecraft:oak_planks")
    c.r("tag @e[tag=t_ghast] add mobnet.ship")

    c.reset_player(pos=(x + 2.5, y + 4, z + 0.5))  # on the ghast's back
    c.reset_player("Other", pos=(x + 5.5, y + 2, z + 0.5))  # on the deck
    eid = wait_for(lambda: c.bot.find("happy_ghast", (x + 0.5, y, z + 0.5)), 3)
    c.check("the rider sees the ghast", eid)
    c.bot.interact(eid)
    c.expect("the player is riding the ghast", "execute as Tester on vehicle if entity @s[type=happy_ghast]")

    for name in ("Tester", "Other"):  # an earlier test may have left them hurt
        c.r(f"effect give {name} minecraft:instant_health 1 5")
        c.expect(f"{name} starts at full health", f"execute as {name} if entity @s[nbt={{Health:20f}}]")
    # fly 6 blocks east and 2 up, a quarter block a tick, like a real client
    gx, gy = x + 0.5, y
    for i in range(32):
        gx += 0.25 if i < 24 else 0
        gy += 0.25 if i >= 24 else 0
        c.bot.move_vehicle(gx, gy, z + 0.5)
        time.sleep(0.05)
    time.sleep(0.5)
    pos = [c.number(f"data get entity @e[tag=t_ghast,limit=1] Pos[{k}]") for k in range(2)]
    c.check("the server let the ghast fly the whole way", abs(pos[0] - gx) < 0.01 and abs(pos[1] - gy) < 0.01, pos)
    ox, oy = x + 6, y + 2
    c.expect("the ship flew with it", " ".join(
        f"if block {ox + dx} {oy + dy} {z + dz} minecraft:oak_planks" for dx, dy, dz in cells).join(("execute ", "")))
    c.check("nothing was left behind", all(c.passes(f"execute if block {x + dx} {y + dy} {z + dz} minecraft:air") for dx, dy, dz in cells))
    c.expect("the friend on the deck came along", f"execute if entity @a[name=Other,x={ox + 5},y={oy + 2},z={z},dx=0.99,dy=0.1,dz=0.99]")
    c.check("the rider took no damage", c.number("data get entity Tester Health") == 20, c.r("data get entity Tester Health"))
    c.check("the friend took no damage", c.number("data get entity Other Health") == 20, c.r("data get entity Other Health"))
    c.r("kill @e[tag=t_ghast]")
    c.reset_player()


@test
def happy_ghast_ship_full_in_the_nether(c):
    """A full 256-block ship in the Nether, with a door, a bed and a torch that players placed."""
    x, y, z, dim = 40, 60, 40, "minecraft:the_nether"
    at = f"execute in {dim} "
    c.r(at + f"run forceload add {x - 16} {z - 16} {x + 32} {z + 16}")
    c.expect("the area is loaded", at + f"if loaded {x + 32} {y} {z + 16} if loaded {x - 16} {y} {z - 16}", 30)
    c.r(at + f"run fill {x - 13} {y - 8} {z - 13} {x + 26} {y + 14} {z + 13} air")
    c.r("kill @e[type=happy_ghast]")
    c.r(at + f"run summon happy_ghast {x + 0.5} {y} {z + 0.5} {{NoAI:1b,Tags:[\"t_ghast\"]}}")
    c.expect("the ghast is there", "execute if entity @e[tag=t_ghast]", 10)
    deck = [(dx, -2, dz) for dx in range(-8, 8) for dz in range(-7, 8)]  # 240 blocks
    c.r(at + f"run fill {x - 8} {y - 2} {z - 7} {x + 7} {y - 2} {z + 7} minecraft:oak_planks")
    c.r("scoreboard players set @e[tag=t_ghast] mobnet.ship 901")
    for k, v in zip(("ox", "oy", "oz"), (x, y, z)):
        c.r(f"scoreboard players set @e[tag=t_ghast] mobnet.{k} {v}")
    c.r("data remove storage mobnet:ships list[{id:901}]")
    c.r("data modify storage mobnet:ships list append value {id:901,cells:[]}")
    for i in range(0, len(deck), 20):
        for cell in deck[i:i + 20]:
            c.r("data modify storage mobnet:ships list[{id:901}].cells append value {x:%d,y:%d,z:%d}" % cell)
    c.r("tag @e[tag=t_ghast] add mobnet.ship")

    # looking west (90) from the east side of the deck
    c.reset_player(dim=dim, pos=(x + 7.5, y - 1, z + 0.5), rot=(90, 0))
    time.sleep(1)
    n = 240
    for item, dz, size in (("oak_door", 0, 2), ("red_bed", 3, 2), ("torch", -3, 1)):
        c.r(f"{at}run {c.tp} Tester {x + 7.5} {y - 1} {z + dz + 0.5} 90 0")
        time.sleep(0.4)
        c.r(f"item replace entity Tester weapon.mainhand with minecraft:{item}")
        c.bot.look(*look_rotation((0, EYE, 0), (-2, 0, 0)))
        time.sleep(0.2)
        c.bot.place(x + 5, y - 2, z + dz, "up")
        c.expect(f"{item} placed", at + f"if block {x + 5} {y - 1} {z + dz} minecraft:{item}")
        n += size
        c.check(f"all of the {item} joined", ship_cells(c) == n, ship_cells(c))
    extra = [(-8, -1, dz) for dz in range(-7, 4)]  # up to 256
    for cell in extra:
        c.r(at + "run setblock %d %d %d minecraft:stone" % (x + cell[0], y + cell[1], z + cell[2]))
        c.r("data modify storage mobnet:ships list[{id:901}].cells append value {x:%d,y:%d,z:%d}" % cell)
    c.check("the ship is full", ship_cells(c) == 256, ship_cells(c))

    c.r("kill @e[type=item]")  # leftovers from other tests
    before = c.r("tick query")
    for i in range(1, 11):
        c.r(f"{at}run {c.tp} @e[tag=t_ghast] {x + i + 0.5} {y} {z + 0.5}")
        time.sleep(0.2)
    print("    before:", before, "\n    flying:", c.r("tick query"))
    nx = x + 10
    out = c.r(at + f"run fill {nx - 8} {y - 2} {z - 7} {nx + 7} {y - 2} {z + 7} minecraft:birch_planks replace minecraft:oak_planks")
    c.check("all 240 deck blocks arrived", "240" in out, out)
    c.expect("the door is whole", at + f"if block {nx + 5} {y - 1} {z} minecraft:oak_door[half=lower] if block {nx + 5} {y} {z} minecraft:oak_door[half=upper]")
    c.expect("the bed is whole", at + f"if block {nx + 5} {y - 1} {z + 3} minecraft:red_bed[part=foot] if block {nx + 4} {y - 1} {z + 3} minecraft:red_bed[part=head]")
    c.expect("the torch stayed on", at + f"if block {nx + 5} {y - 1} {z - 3} minecraft:torch")
    # only the ship's own blocks: wild mushrooms at the edge of the cleared space can pop by themselves
    for item in ("oak_planks", "oak_door", "red_bed", "torch", "stone", "cobblestone"):
        c.check(f"no {item} popped off", c.passes('execute unless entity @e[type=item,nbt={Item:{id:"minecraft:%s"}}]' % item))
    c.check("nothing left the ship", ship_cells(c) == 256, ship_cells(c))
    c.r("kill @e[tag=t_ghast]")
    c.reset_player()


# ---------------------------------------------------------------- guns


def gun_item(name, ammo=0, **parts):
    """A crafted gun with this much in its magazine and these attachments."""
    item = recipe_item(f"gun/{name}").replace('"ammo": 0', f'"ammo": {ammo}')
    for part, on in parts.items():
        item = item.replace(f'"{part}": 0', f'"{part}": {on}')
    return item


def gun_ammo(c):
    return c.number('data get entity Tester SelectedItem.components."minecraft:custom_data".mobnet.gun.ammo')


def gun_range(c, x, mob="husk", dist=6, nbt=""):
    """An empty shooting range at x: the player at z 0 looks along +z at a mob that does not move."""
    c.r("kill @e[tag=t_target]")
    c.r("kill @e[type=item]")
    c.r(f"fill {x - 3} -60 -3 {x + 3} -56 30 air")
    c.reset_player(pos=(x + 0.5, -60, 0.5))
    c.r(f"summon {mob} {x + 0.5} -60 {dist + 0.5} {{NoAI:1b,Silent:1b,PersistenceRequired:1b,Tags:[\"t_target\"]{nbt}}}")
    if mob != "minecraft:player":
        for a in ("max_health base set 1000", "armor base set 0"):
            c.r(f"attribute @e[tag=t_target,limit=1] minecraft:{a}")
        c.r("data modify entity @e[tag=t_target,limit=1] Health set value 1000f")


def crouch(c, on):
    """Sneaks or stands up, and waits until the gun is aimed or lowered."""
    c.bot.sneak(on)
    c.expect("sneaking aims" if on else "standing up stops aiming",
             f"execute {'if' if on else 'unless'} entity @a[name=Tester,tag=mobnet.aim]")


def aim_at(c, x, height, dist=6):
    """Points the player at the front of the target, `height` blocks above the floor."""
    eye = 1.27 if c.passes("execute if entity @a[name=Tester,predicate=mobnet:sneaking]") else EYE
    yaw, pitch = look_rotation((x + 0.5, -60 + eye, 0.5), (x + 0.5, -60 + height, dist + 0.2))
    c.r(f"{c.tp} Tester {x + 0.5} -60 0.5 {yaw:.3f} {pitch:.3f}")
    c.bot.rot = (yaw, pitch)
    time.sleep(0.15)


def hold_gun(c, item):
    c.r(f"item replace entity Tester weapon.mainhand with {item}")
    c.r("scoreboard players set Tester mobnet.cd 0")
    time.sleep(0.15)


def shoot(c, held=0.15):
    c.bot.use_item()
    time.sleep(held)
    c.bot.release_use()
    time.sleep(0.2)


def lost(c):
    return round(1000 - c.number("data get entity @e[tag=t_target,limit=1] Health"), 2)


@test
def gun_shooting(c):
    x = 500
    c.r(f"forceload add {x - 16} -16 {x + 16} 32")
    gun_range(c, x)
    hold_gun(c, gun_item("longreach", 8))
    crouch(c, True)  # aim, so the shot goes where it points
    aim_at(c, x, 1.0)
    before = c.bot.rot[1]
    shoot(c, 0.4)
    c.check("a body shot does its damage", lost(c) == 12, lost(c))
    c.check("one click is one shot, even held", gun_ammo(c) == 7, gun_ammo(c))
    c.check("recoil kicks the view up", c.bot.rot[1] < before - 2, f"{before} -> {c.bot.rot[1]}")
    aim_at(c, x, 1.0)
    shoot(c)
    c.check("it cannot fire again at once", gun_ammo(c) == 7, gun_ammo(c))
    time.sleep(1.4)
    aim_at(c, x, 1.72)
    shoot(c)
    c.check("a headshot does 2.2x", lost(c) == 12 + 26.4, lost(c))
    crouch(c, False)
    c.expect("standing up stops aiming", "execute unless entity @a[name=Tester,tag=mobnet.aim]")
    c.expect("and restores walking speed",
             "execute unless entity @a[name=Tester,nbt={attributes:[{modifiers:[{id:\"mobnet:aim\"}]}]}]")

    # automatic: hold to keep firing, at its own pace, and every bullet hurts
    gun_range(c, x)
    hold_gun(c, gun_item("vanguard", 24))
    aim_at(c, x, 0.9, 6)
    t0 = c.number("time query gametime")
    c.bot.use_item()
    time.sleep(2)
    c.bot.release_use()
    time.sleep(0.2)
    ticks = c.number("time query gametime") - t0
    shots = 24 - gun_ammo(c)
    c.check("a rifle fires about every 7 ticks", ticks / 7 - 2.5 <= shots <= ticks / 7 + 1, f"{shots} shots in {ticks} ticks")
    c.check("fast shots all hurt", lost(c) >= 2 * 5.5, f"{lost(c)} from {shots} shots")
    left = gun_ammo(c)
    time.sleep(0.6)
    c.check("letting go stops it", gun_ammo(c) == left)

    # empty
    hold_gun(c, gun_item("kestrel", 0))
    gun_range(c, x)
    hold_gun(c, gun_item("kestrel", 0))
    aim_at(c, x, 1.0)
    shoot(c)
    c.check("an empty gun does not shoot", lost(c) == 0 and gun_ammo(c) == 0)

    c.r(f"give Tester {recipe_item('gun/rounds')} 20")
    shoot(c)
    c.check("pulling the trigger on an empty gun reloads it", wait_for(lambda: gun_ammo(c) == 12, 3), gun_ammo(c))
    c.check("without shooting", lost(c) == 0)

    # shotgun: several pellets, all at once
    gun_range(c, x, dist=2)
    hold_gun(c, gun_item("badger", 6))
    aim_at(c, x, 0.9, 2)
    shoot(c)
    c.check("several pellets hit", 7.5 <= lost(c) <= 24, lost(c))
    c.check("for one shell", gun_ammo(c) == 5)
    c.r("kill @e[tag=t_target]")


@test
def gun_walls_and_friends(c):
    x = 500
    c.r(f"forceload add {x - 16} -16 {x + 16} 32")

    def one_shot(wall=None, mob="husk", nbt="", sneak=True, height=1.0):
        gun_range(c, x, mob, nbt=nbt)
        if wall:
            c.r(f"fill {x - 1} -60 3 {x + 1} -57 3 {wall}")
        hold_gun(c, gun_item("longreach", 8))
        crouch(c, True)
        time.sleep(0.15)
        aim_at(c, x, height)
        shoot(c)
        crouch(c, False)
        c.check(f"the gun fired ({wall or mob})", gun_ammo(c) == 7)
        if wall:
            out = c.r(f"fill {x - 1} -60 3 {x + 1} -57 3 air replace {wall}")
            c.check(f"{wall} is not broken", "12" in out, out)
        return lost(c)

    for wall, want in (("minecraft:stone", 0), ("minecraft:oak_planks", 7.2), ("minecraft:glass", 7.2),
                       ("minecraft:white_wool", 7.2), ("minecraft:cobweb", 12), ("minecraft:oak_fence", 12)):
        got = one_shot(wall)
        c.check(f"damage through {wall}", got == want, f"{got}, expected {want}")
    c.check("cows can be shot", one_shot(mob="cow", height=0.7) > 0)
    c.check("villagers cannot", one_shot(mob="villager") == 0)
    c.check("tamed wolves cannot", one_shot(mob="wolf", nbt=",Owner:[I;1,2,3,4]", height=0.5) == 0)

    # other players: only once it is switched on
    c.r("kill @e[tag=t_target]")
    c.reset_player("Other", pos=(x + 0.5, -60, 6.5))
    c.r("gamemode survival Other")
    c.r("effect give Other minecraft:instant_health 1 5 true")
    time.sleep(0.5)
    for on in (False, True):
        if on:
            c.r("function mobnet:gun/pvp_on")
        time.sleep(1.5)
        hold_gun(c, gun_item("kestrel", 8))
        crouch(c, True)
        aim_at(c, x, 1.0)
        c.r(f"{c.tp} Other {x + 0.5} -60 6.5")
        time.sleep(4.5)  # EssentialsX protects players for 4 seconds after a teleport
        hp = c.number("data get entity Other Health")
        shoot(c)
        after = c.number("data get entity Other Health")
        c.check("the pistol fired", gun_ammo(c) == 7, gun_ammo(c))
        crouch(c, False)
        # a well-fed player can heal a little in between
        c.check(f"players {'are' if on else 'are not'} hurt with PvP {'on' if on else 'off'}",
                (3 <= hp - after <= 5) if on else after >= hp, f"{hp} -> {after}")
    c.r("function mobnet:gun/pvp_off")
    c.r(f"{c.tp} Other 8.5 -60 0.5")


@test
def gun_reload_and_attachments(c):
    x = 500
    c.r(f"forceload add {x - 16} -16 {x + 16} 32")
    gun_range(c, x)
    rounds = '*[minecraft:custom_data~{mobnet:{ammo:"rounds"}}]'
    gun = "*[minecraft:custom_data~{mobnet:{gun:{}}}]"

    def swap(wait=0.3):
        c.bot.swap_hands()
        time.sleep(wait)

    hold_gun(c, gun_item("vanguard", 4))
    swap(0.5)
    c.expect("without ammo it stays empty", f"execute if items entity Tester weapon.mainhand {gun}")
    c.check("and does not reload", c.number("scoreboard players get Tester mobnet.rl") == 0
            if "none is set" not in c.r("scoreboard players get Tester mobnet.rl") else True)
    c.r(f"give Tester {recipe_item('gun/rounds')} 30")
    swap()
    c.expect("the gun is back in the main hand", f"execute if items entity Tester weapon.mainhand {gun}")
    c.expect("the other hand is empty", "execute unless items entity Tester weapon.offhand *")
    c.check("reloading takes time", gun_ammo(c) == 4, gun_ammo(c))
    c.check("it fills the magazine", wait_for(lambda: gun_ammo(c) == 24, 4), gun_ammo(c))
    c.check("and uses only what fits", c.r(f"clear Tester {rounds} 0").split()[1] == "10", c.r(f"clear Tester {rounds} 0"))

    hold_gun(c, gun_item("vanguard", 0))
    swap()
    c.bot.hold(3)
    time.sleep(3)
    c.bot.hold(0)
    c.expect("the gun is held again", f"execute if items entity Tester weapon.mainhand {gun}")
    c.check("switching items cancels the reload", gun_ammo(c) == 0, gun_ammo(c))
    c.r("item replace entity Tester weapon.offhand with minecraft:shield")
    swap()
    c.check("a partial reload works", wait_for(lambda: gun_ammo(c) == 10, 4), gun_ammo(c))
    c.expect("the shield is still in the other hand", "execute if items entity Tester weapon.offhand minecraft:shield")

    part = lambda p: f"*[minecraft:custom_data~{{mobnet:{{att:\"{p}\"}}}}]"
    fitted = lambda p, on: f"execute if items entity Tester weapon.mainhand *[minecraft:custom_data~{{mobnet:{{gun:{{{p}:{on}}}}}}}]"
    for p in ("reddot", "supp", "grip", "scope"):
        c.r(f"item replace entity Tester weapon.offhand with {recipe_item('gun/' + p)}")
        swap()
        c.expect(f"{p} is fitted", fitted(p, 1))
        c.expect(f"{p} is used up", "execute unless items entity Tester weapon.offhand *")
    c.expect("the scope replaced the red dot", fitted("reddot", 0))
    c.expect("and the red dot came back", f"execute if items entity Tester container.* {part('reddot')}")
    c.expect("the 3D model shows them", "execute if items entity Tester weapon.mainhand "
             "*[minecraft:custom_model_data={flags:[false,true,true,true]}]")
    c.check("ammo is untouched", gun_ammo(c) == 10, gun_ammo(c))
    crouch(c, True)
    time.sleep(0.2)
    aim_at(c, x, 1.0)
    before = c.bot.rot[1]
    shoot(c, 0.1)
    crouch(c, False)
    n = 10 - gun_ammo(c)
    c.check("a suppressor costs 15% damage", n >= 1 and abs(lost(c) - n * 4.675) < 0.05, f"{lost(c)} from {n}")
    c.check("a foregrip cuts recoil", 0.5 * n < before - c.bot.rot[1] < 0.8 * n, f"{before} -> {c.bot.rot[1]}, {n} shots")
    c.r("item replace entity Tester weapon.offhand with minecraft:shears")
    swap()
    for p in ("scope", "supp", "grip"):
        c.expect(f"shears take off the {p}", fitted(p, 0))
        c.expect(f"and give the {p} back", f"execute if items entity Tester container.* {part(p)}")
    c.expect("the shears stay", "execute if items entity Tester weapon.offhand minecraft:shears")
    c.r(f"item replace entity Tester weapon.mainhand with {gun_item('kestrel', 0)}")
    c.r(f"item replace entity Tester weapon.offhand with {recipe_item('gun/scope')}")
    swap()
    c.expect("a scope does not fit a pistol", fitted("scope", 0))
    c.expect("and is kept", f"execute if items entity Tester weapon.offhand {part('scope')}")
    c.r(f"item replace entity Tester weapon.offhand with {gun_item('hornet', 3)}")
    c.expect("a second gun goes back to the inventory", f"execute unless items entity Tester weapon.offhand {gun}")
    c.expect("without being lost", "execute if items entity Tester container.* *[minecraft:custom_data~{mobnet:{gun:{id:\"hornet\",ammo:3}}}]")
    c.r("kill @e[tag=t_target]")
    c.reset_player()


@test
def gun_items_from_potatoes(c):
    """Up to v1.9.0 gun items were poisonous potatoes underneath, which Bedrock players could eat."""
    c.reset_player()
    old = lambda item: item.replace("minecraft:trial_key[", "minecraft:poisonous_potato[!minecraft:food,", 1)
    c.r(f"item replace entity Tester weapon.mainhand with {old(gun_item('vanguard', 7, scope=1))}")
    c.r(f"item replace entity Tester container.20 with {old(recipe_item('gun/rounds')).replace('[', '[!minecraft:consumable,', 1)} 30")
    c.r(f"item replace entity Tester weapon.offhand with {old(recipe_item('gun/grip'))} 2")
    c.r("item replace entity Tester container.5 with minecraft:poisonous_potato 3")
    c.expect("a held gun is converted", "execute if items entity Tester weapon.mainhand minecraft:trial_key"
             "[minecraft:custom_data~{mobnet:{gun:{id:\"vanguard\",ammo:7,scope:1}}}]")
    c.expect("ammo in the inventory too", "execute if items entity Tester container.20 minecraft:trial_key[minecraft:count=30]")
    c.expect("and the other hand", "execute if items entity Tester weapon.offhand minecraft:trial_key[minecraft:count=2]")
    c.expect("real potatoes are left alone", "execute if items entity Tester container.5 minecraft:poisonous_potato[minecraft:count=3]")
    c.r(f"give Tester {recipe_item('gun/rounds')} 10")
    c.expect("old and new rounds stack", "execute if items entity Tester container.20 minecraft:trial_key[minecraft:count=40]")
    c.reset_player()


@test
def crafting_gun_and_xmas_recipes(c):
    """A crafter block really crafts each one."""
    x, z = 500, 40
    c.r(f"forceload add {x - 16} {z - 16} {x + 16} {z + 16}")
    c.r("kill @e[type=item]")
    example = {"#minecraft:planks": "minecraft:birch_planks", "#minecraft:wool": "minecraft:red_wool", "#minecraft:leaves": "minecraft:spruce_leaves", "#minecraft:eggs": "minecraft:egg"}
    for f in sorted([*(ROOT / "data/mobnet/recipe/gun").glob("*.json"), *(ROOT / "data/mobnet/recipe/xmas").glob("*.json"),
                     ROOT / "data/mobnet/recipe/femboy_kit.json"]):
        r = json.loads(f.read_text())
        if "pattern" in r:
            grid = [(row * 3 + col, r["key"][ch]) for row, line in enumerate(r["pattern"]) for col, ch in enumerate(line) if ch != " "]
        else:
            grid = list(enumerate(r["ingredients"]))
        c.r(f"setblock {x} -60 {z} minecraft:crafter[orientation=up_north]")
        for slot, item in grid:
            c.r(f"item replace block {x} -60 {z} container.{slot} with {example.get(item, item)}")
        c.r(f"setblock {x + 1} -60 {z} minecraft:redstone_block")
        comps = r["result"]["components"]
        n = r["result"].get("count", 1)
        ok = wait_for(lambda: c.passes("execute if entity @e[type=item,nbt={Item:{count:%d,components:{\"minecraft:item_model\":\"%s\"}}}]"
                                       % (n, comps["minecraft:item_model"])), 3)
        c.check(f"{f.stem} is crafted", ok, c.r("execute as @e[type=item] run data get entity @s Item"))
        c.r(f"setblock {x + 1} -60 {z} air")
        c.r(f"setblock {x} -60 {z} air")
        c.r("kill @e[type=item]")


# ---------------------------------------------------------------- Christmas


XM = "@e[type=interaction,tag=mobnet.xmas,distance=..40]"


def xmas_spot(c, x, z=0, name="Tester"):
    """An empty, flat test area with the player at x z, looking along +z."""
    for cmd in (f"forceload add {x - 24} {z - 24} {x + 24} {z + 24}", f"fill {x - 12} -60 {z - 12} {x + 12} -48 {z + 12} air",
                f"execute positioned {x} -60 {z} run kill @e[tag=mobnet.xmas,distance=..60]", f"execute positioned {x} -60 {z} run kill @e[type=item,distance=..60]"):
        c.r(cmd)
    c.reset_player(name, pos=(x + .5, -60, z + .5))


def click_at(c, target, bot=None, name="Tester"):
    """Turn to a point and right-click with the held item."""
    bot = bot or c.bot
    yaw, pitch = look_rotation((bot.pos[0], bot.pos[1] + EYE, bot.pos[2]), target)
    c.r(f"tp {name} {bot.pos[0]} {bot.pos[1]} {bot.pos[2]} {yaw:.3f} {pitch:.3f}")
    time.sleep(.25)
    bot.look(yaw, pitch)
    time.sleep(.1)
    bot.use_item()
    time.sleep(.45)


def box_id(c, near, bot=None, radius=1.5):
    eid = wait_for(lambda: (bot or c.bot).find("interaction", near, radius), 3)
    c.check(f"a click box near {near}", eid is not None)
    return eid


def hold_xmas(c, name, n=1, who="Tester"):
    c.r(f"item replace entity {who} weapon.mainhand with {recipe_item('xmas/' + name)} {n}")


def model_at(x, y, z, name, r=1):
    return f'execute positioned {x} {y} {z} if entity @e[type=item_display,distance=..{r},nbt={{item:{{components:{{"minecraft:item_model":"mobnet:xmas/{name}"}}}}}}]'


@test
def xmas_decorations(c):
    x = 700
    xmas_spot(c, x)
    lights = {"candy_cane_post": 9, "snow_globe": 10, "nutcracker": 11, "star_red": 13}
    for name, level in lights.items():
        hold_xmas(c, name, 2)
        click_at(c, (x + .5, -60, 2.5))
        c.expect(f"{name} stands there", model_at(x + .5, -59.5, 2.5, name))
        c.expect(f"{name} has its marker", f"execute if block {x} -60 2 minecraft:light[level={level}]")
        c.expect(f"{name} is paid for", "execute if items entity Tester weapon.mainhand *[count=1]")
        c.expect(f"{name} faces the player", f"execute positioned {x + .5} -59.5 2.5 if entity @e[type=item_display,tag=mobnet.xroot,distance=..1,y_rotation=-1..1]")
        click_at(c, (x + .5, -60, 2.5))
        c.expect("no second one in the same spot", "execute if items entity Tester weapon.mainhand *[count=1]")
        c.r("clear Tester")
        eid = box_id(c, (x + .5, -60, 2.5))
        c.bot.interact(eid)
        c.bot.attack(eid)
        c.expect(f"punching takes {name} away", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xmas,distance=..40]")
        c.expect("and its marker", f"execute if block {x} -60 2 air")
        c.expect(f"{name} comes back", f'execute positioned {x} -60 2 if entity @e[type=item,distance=..6,nbt={{Item:{{components:{{"minecraft:item_model":"mobnet:xmas/{name}"}}}}}}]')
        c.r("kill @e[type=item]")
        c.r("clear Tester")
    hold_xmas(c, "snow_globe")
    c.r("item replace entity Tester weapon.offhand with air")
    click_at(c, (x + .5, -56, 40))
    c.expect("nothing is placed in the air", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xmas,distance=..40]")
    c.reset_player(pos=(x + .5, -60, .5))


@test
def xmas_wall_decorations(c):
    """On each side of a pillar, facing away from it."""
    x = 700
    for name, base in (("stocking", 0), ("wreath", 4)):
        # where the player stands, the wall's click point, the cell, look direction
        for face, (px, pz, tx, tz, cx, cz) in enumerate(((.5, .5, .5, 3, 0, 2), (6.5, 3.5, 1, 3.5, 1, 3), (.5, 6.5, .5, 4, 0, 4), (-5.5, 3.5, 0, 3.5, -1, 3))):
            xmas_spot(c, x)
            c.r(f"fill {x} -60 3 {x} -57 3 stone")
            c.reset_player(pos=(x + px, -60, pz))
            hold_xmas(c, name)
            # walk up close enough
            sx, sz = (px, pz) if face in (0, 2) else (px - 2 if face == 1 else px + 2, pz)
            c.reset_player(pos=(x + sx, -60, sz))
            hold_xmas(c, name)
            click_at(c, (x + tx, -58.6, tz))
            c.expect(f"{name} hangs, marker {base + face}", f"execute if block {x + cx} -59 {cz} minecraft:light[level={base + face}]")
            yaw = (0, 90, 180, 270)[face]
            c.expect("turned to the player", f"execute positioned {x + cx + .5} -58.5 {cz + .5} if entity @e[type=item_display,tag=mobnet.xroot,distance=..0.2,y_rotation={yaw - 1}..{yaw + 1}]"
                     if yaw < 180 else f"execute positioned {x + cx + .5} -58.5 {cz + .5} if entity @e[type=item_display,tag=mobnet.xroot,distance=..0.2]")
    xmas_spot(c, x)
    hold_xmas(c, "wreath")
    click_at(c, (x + .5, -60, 2.5))
    c.expect("a wreath needs a wall", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xmas,distance=..40]")
    c.expect("and is kept", "execute if items entity Tester weapon.mainhand *[custom_data~{mobnet:{xmas:{id:\"wreath\"}}}]")
    c.reset_player()


@test
def xmas_tree(c):
    x = 700
    xmas_spot(c, x)
    c.r(f"setblock {x + 2} -58 3 stone")
    hold_xmas(c, "tree")
    click_at(c, (x + .5, -60, 3.5))
    c.expect("no tree without room", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xmas,distance=..40]")
    c.expect("the kit is kept", "execute if items entity Tester weapon.mainhand *")
    c.r(f"setblock {x + 2} -58 3 air")
    click_at(c, (x + .5, -60, 3.5))
    for part, r in (("tree_lower", 1), ("tree_upper", 1), ("star_gold", 1)):
        c.expect(f"{part} is there", model_at(x + .5, -59.5, 3.5, part, r))
    for y, level in ((-60, 8), (-54, 13)):
        c.expect(f"marker at {y}", f"execute if block {x} {y} 3 minecraft:light[level={level}]")
    c.expect("the kit is used up", "execute unless items entity Tester weapon.mainhand *")
    # presents fit under the branches
    hold_xmas(c, "star_blue")
    c.bot.interact(box_id(c, (x + .5, -59, 3.5), radius=.3))
    c.expect("a blue star goes on top", model_at(x + .5, -59.5, 3.5, "star_blue"))
    c.expect("and is used up", "execute unless items entity Tester weapon.mainhand *")
    c.expect("the tree's own star is not given out", f"execute positioned {x} -60 0 unless entity @e[type=item,distance=..30]")
    c.bot.attack(box_id(c, (x + .5, -60, 3.5), radius=.3))
    c.expect_not("a bare hand does not fell it", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xtree,distance=..40]", .5)
    c.r("item replace entity Tester weapon.mainhand with shears")
    c.bot.attack(box_id(c, (x + .5, -59, 3.5), radius=.3))
    c.expect("shears take it down", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xmas,distance=..40]")
    left = c.r(f"fill {x - 3} -60 0 {x + 3} -52 6 air replace minecraft:light")
    c.check("no marker is left", "No blocks" in left, left)
    time.sleep(1)  # the star drops at the player
    got = lambda n: f"execute if items entity Tester container.* *[item_model=\"mobnet:xmas/{n}\"]"
    c.r(f"tp Tester {x + .5} -60 3.5")
    c.expect("the kit comes back", got("tree"))
    c.expect("so does the blue star", got("star_blue"))
    c.reset_player()


@test
def xmas_lights(c):
    x = 700
    for (ax, ay, az), (bx, by, bz) in (((x + 3.5, -57, 6), (x - 2.5, -57, 6)), ((x + .5, -57, 6), (x + .5, -60, 1.8)), ((x + 3.5, -58, 6), (x + 3.5, -57, 6))):
        xmas_spot(c, x)
        c.r(f"fill {x - 6} -60 6 {x + 6} -56 6 stone")
        c.reset_player(pos=(x + .5, -60, 3.5))
        hold_xmas(c, "lights", 2)
        click_at(c, (ax, ay, az))
        c.expect("the first end hangs, nothing paid yet", "execute if items entity Tester weapon.mainhand *[count=2]")
        click_at(c, (bx, by, bz))
        c.expect("the string is paid for", "execute if items entity Tester weapon.mainhand *[count=1]")
        n = round(math.dist((ax, ay, az), (bx, by, bz)))
        pieces = lambda: c.r(f"execute positioned {x} -60 0 as @e[type=item_display,distance=..40,nbt={{item:{{components:{{\"minecraft:item_model\":\"mobnet:xmas/lights_segment\"}}}}}}] run data get entity @s Pos")
        k = pieces().count("entity data")
        c.check(f"about one piece per block ({n})", max(1, n - 1) <= k <= n + 1, f"{k}: {pieces()}")
        c.check("all between the ends", all(min(ax, bx) - .6 < float(p) < max(ax, bx) + .6 for p in re.findall(r"\[(-?[\d.]+)d,", pieces())), pieces())
        c.expect("it gives light", f"execute positioned {x} -60 0 if entity @e[tag=mobnet.xlit,distance=..40]")
        # punch one end
        c.r("clear Tester")
        c.bot.attack(box_id(c, (ax, ay, az), radius=.8))
        c.expect("punching an end takes all of it down", f"execute positioned {x} -60 0 unless entity @e[tag=mobnet.xmas,distance=..40]")
        left = c.r(f"fill {x - 6} -60 -2 {x + 6} -56 6 air replace minecraft:light")
        c.check("no light is left", "No blocks" in left, left)
        c.expect("and gives it back, once", f"execute positioned {x} -60 0 store result score #t mobnet.tmp if entity @e[type=item,distance=..40]")
        c.check("one item", c.number("scoreboard players get #t mobnet.tmp") == 1)
    # too far: the second click starts over
    xmas_spot(c, x)
    c.r(f"forceload add {x - 24} -24 {x + 48} 24")
    hold_xmas(c, "lights", 2)
    click_at(c, (x + .5, -60, 2.5))
    c.reset_player(pos=(x + 20.5, -60, .5))
    hold_xmas(c, "lights", 2)
    click_at(c, (x + 20.5, -60, 2.5))
    c.expect("still two", "execute if items entity Tester weapon.mainhand *[count=2]")
    c.expect("just one loose end", "execute store result score #t mobnet.tmp if entity @e[type=interaction,tag=mobnet.xstart]")
    c.check("one loose end", c.number("scoreboard players get #t mobnet.tmp") == 1)
    click_at(c, (x + 20.5, -60, 2.5))
    c.expect("clicking it again cancels", "execute unless entity @e[tag=mobnet.xmas]")
    c.reset_player()


@test
def xmas_presents(c):
    x = 700
    xmas_spot(c, x)
    c.reset_player("Other", pos=(x + 2.5, -60, 2.5))
    hold_xmas(c, "present")
    click_at(c, (x + .5, -60, 2.5))
    c.expect("the present is down", f"execute if block {x} -60 2 minecraft:structure_void")
    near = (x + .5, -60, 2.5)
    P = f"execute positioned {x} -60 2 if entity @e[type=interaction,tag=mobnet.xmas,distance=..3"
    eid = box_id(c, near)
    for i, item in enumerate(("minecraft:diamond 12", 'minecraft:diamond_sword[enchantments={"minecraft:sharpness":5},custom_name="Gift"]')):
        c.r(f"item replace entity Tester weapon.mainhand with {item}")
        time.sleep(.4)
        c.bot.interact(eid)
        c.expect(f"stack {i + 1} goes in", "execute unless items entity Tester weapon.mainhand *")
    oid = box_id(c, near, c.other)
    c.other.interact(oid)
    c.expect_not("nobody can open it before it is addressed", f"execute positioned {x} -60 2 unless entity @e[type=interaction,tag=mobnet.xmas,distance=..3]", .5)
    c.other.attack(oid)
    c.expect_not("or take it", f"execute positioned {x} -60 2 unless entity @e[type=interaction,tag=mobnet.xmas,distance=..3]", .5)
    c.bot.sneak(True)
    time.sleep(.2)
    c.bot.interact(eid, sneaking=True)
    time.sleep(.2)
    c.bot.sneak(False)
    c.expect("it is for Other", f"execute positioned {x} -60 2 as @e[type=interaction,tag=mobnet.xmas,distance=..3] if score @s mobnet.xto = Other mobnet.xpid")
    c.expect("the label names them", f'execute positioned {x} -60 2 if data entity @e[type=text_display,tag=mobnet.xlabel,distance=..3,limit=1] text.extra[{{insertion:"Other"}}]')
    time.sleep(.4)
    c.other.interact(oid)
    c.expect("Other opens it", f"execute positioned {x} -60 2 unless entity @e[tag=mobnet.xmas,distance=..5]")
    c.expect("the marker is gone", f"execute if block {x} -60 2 air")
    c.r(f"tp Other {x + .5} -60 2.5")
    c.expect("Other gets the diamonds", "execute if items entity Other container.* minecraft:diamond[count=12]")
    c.expect("and the sword as it was", 'execute if items entity Other container.* minecraft:diamond_sword[enchantments~[{enchantments:"minecraft:sharpness",levels:5}]]')
    # the giver changes their mind
    c.reset_player("Other", pos=(x + 8.5, -60, 2.5))
    c.r("kill @e[type=item]")
    hold_xmas(c, "present")
    click_at(c, (x + .5, -60, 2.5))
    c.r("item replace entity Tester weapon.mainhand with minecraft:emerald 5")
    time.sleep(.4)
    eid = box_id(c, near)
    c.bot.interact(eid)
    c.expect("emeralds go in", "execute unless items entity Tester weapon.mainhand *")
    c.bot.sneak(True)
    time.sleep(.4)
    for _ in range(2):  # Other, then everyone
        c.bot.interact(eid, sneaking=True)
        time.sleep(.5)
    c.bot.sneak(False)
    c.expect("for everyone", f"execute positioned {x} -60 2 if entity @e[type=interaction,tag=mobnet.xmas,distance=..3,scores={{mobnet.xto=-1}}]")
    c.bot.attack(eid)
    c.r(f"tp Tester {x + .5} -60 2.5")
    c.expect("the giver gets the emeralds back", "execute if items entity Tester container.* minecraft:emerald[count=5]")
    c.expect("and the present", 'execute if items entity Tester container.* *[item_model="mobnet:xmas/present"]')
    c.reset_player("Other")
    c.reset_player()


@test
def xmas_antlers(c):
    x = 700
    xmas_spot(c, x)
    uuid = c.r("data get entity Tester UUID").split("data: ")[1]
    ant = "@e[type=item_display,tag=mobnet.antlers]"
    for kind in ("wolf", "cat"):
        c.r(f"summon {kind} {x + .5} -60 2.5 {{Tags:[\"t_pet\"],NoAI:1b,CollarColor:4b}}")
        hold_xmas(c, "antlers", 2)
        yaw, pitch = look_rotation((x + .5, -60 + EYE, .5), (x + .5, -59.6, 2.5))
        c.r(f"tp Tester {x + .5} -60 .5 {yaw} {pitch}")
        time.sleep(.3)
        pet = wait_for(lambda: c.bot.find(kind, (x + .5, -60, 2.5)) or next((e for e, v in c.bot.entities.items() if math.dist(v[1:], (x + .5, -60, 2.5)) < .3), None), 3)
        c.r(f"data modify entity @e[tag=t_pet,limit=1] Owner set value {uuid}")
        c.bot.interact(pet)
        # wild wolves and cats do not react to the click, tame ones sit down
        c.expect(f"the {kind} wears antlers", "execute as @e[tag=t_pet] on passengers if entity @s[tag=mobnet.antlers]")
        c.expect("collar turns green", "execute if entity @e[tag=t_pet,nbt={CollarColor:13b}]")
        c.expect("one pair used", "execute if items entity Tester weapon.mainhand *[count=1]")
        c.r("rotate @e[tag=t_pet,limit=1] 70 0")
        c.expect("they turn with it", f"execute if entity {ant[:-1]},y_rotation=65..75]")
        c.r("item replace entity Tester weapon.mainhand with shears")
        time.sleep(.3)
        c.bot.interact(pet)
        c.expect("shears take them off", f"execute unless entity {ant}")
        c.expect("own collar back", "execute if entity @e[tag=t_pet,nbt={CollarColor:4b}]")
        c.r("kill @e[type=item]")
        hold_xmas(c, "antlers")
        time.sleep(.3)
        c.bot.interact(pet)
        c.expect("on again", f"execute if entity {ant}")
        c.r("tp @e[tag=t_pet] ~ -1000 ~")
        c.r("kill @e[tag=t_pet]")
        c.expect("a lost pet leaves its antlers behind", f"execute unless entity {ant}")
        c.r("kill @e[type=item]")
    c.reset_player()


@test
def xmas_items(c):
    x = 700
    xmas_spot(c, x)
    # food
    for name, effect in (("hot_cocoa", "speed"), ("eggnog", "absorption"), ("gingerbread_man", "speed"), ("candy_cane", None)):
        c.r("effect clear Tester")
        hold_xmas(c, name, 2)
        time.sleep(.2)
        c.bot.use_item()
        c.expect(f"{name} is eaten", "execute if items entity Tester weapon.mainhand *[count=1]", 4)
        c.bot.release_use()
        if effect:
            c.expect(f"{name} gives {effect}", f"execute if entity @a[name=Tester,nbt={{active_effects:[{{id:\"minecraft:{effect}\"}}]}}]")
    # hat
    c.r("clear Tester")
    hold_xmas(c, "santa_hat")
    time.sleep(.2)
    c.bot.use_item()
    c.expect("the hat goes on", 'execute if items entity Tester armor.head *[item_model="mobnet:xmas/santa_hat"]')
    # ornament
    hold_xmas(c, "ornament", 4)
    c.bot.look(0, 10)
    time.sleep(.2)
    c.bot.use_item()
    c.expect("an ornament flies with its marker", "execute if entity @e[type=marker,tag=mobnet.xball]", 1)
    c.expect("and bursts", "execute unless entity @e[tag=mobnet.xtick]", 5)
    # gingerbread is a real block
    c.r("clear Tester")
    for name, state in (("gingerbread", "double"), ("gingerbread_slab", "bottom")):
        hold_xmas(c, name, 2)
        time.sleep(.2)
        c.bot.place(x, -61, 2)
        c.expect(f"{name} is placed", f"execute if block {x} -60 2 minecraft:petrified_oak_slab[type={state}]")
        c.r(f"loot spawn {x} -60 0 mine {x} -60 2 minecraft:iron_pickaxe")
        c.expect(f"{name} drops itself", f'execute if entity @e[type=item,nbt={{Item:{{components:{{"minecraft:item_model":"mobnet:xmas/{name}"}}}}}}]')
        c.r("kill @e[type=item]")
        c.r("clear Tester")
        c.r(f"setblock {x} -60 2 air")
    # sleigh harness
    c.r(f"summon happy_ghast {x + .5} -58 6.5 {{Tags:[\"t_ghast\"],NoAI:1b}}")
    c.r(f"item replace entity @e[tag=t_ghast] armor.body with {recipe_item('xmas/sleigh_harness')}")
    c.expect("a ghast wears the sleigh harness", 'execute if items entity @e[tag=t_ghast] armor.body *[item_model="mobnet:xmas/sleigh_harness"]')
    c.r("ride Tester mount @e[tag=t_ghast,limit=1]")
    c.expect("it is checked for bells", "execute if entity @e[tag=t_ghast,scores={mobnet.xto=-2147483648..}]")
    c.r("ride Tester dismount")
    c.r("tp @e[tag=t_ghast] ~ -1000 ~")
    c.r("kill @e[tag=t_ghast]")
    # everything at once
    c.r("clear Tester")
    c.r("execute as Tester at @s run function mobnet:xmas/give_all")
    n = len(list((ROOT / "data/mobnet/recipe/xmas").glob("*.json")))
    c.r("execute store result score #t mobnet.tmp run clear Tester * 0")
    c.check("give_all gives one of each", c.number("scoreboard players get #t mobnet.tmp") == n)
    c.reset_player()


@test
def xmas_net_still_works(c):
    """Clicking a decoration with other things in hand goes on as before."""
    x = 700
    xmas_spot(c, x)
    hold_xmas(c, "snow_globe")
    click_at(c, (x + .5, -60, 2.5))
    c.r(f"summon pig {x + 1.5} -60 2.5 {{NoAI:1b,Tags:[\"t_pig\"]}}")
    c.r(f"item replace entity Tester weapon.mainhand with {recipe_item('mob_net')}")
    click_at(c, (x + 1.5, -59.5, 2.5))
    c.expect("the net catches a pig beside a globe", "execute unless entity @e[tag=t_pig]")
    c.r("kill @e[tag=t_pig]")
    c.r(f"execute positioned {x} -60 0 run kill @e[tag=mobnet.xmas,distance=..40]")
    c.reset_player()


@test
def gun_blizzard(c):
    gun_range(c, 460)
    hold_gun(c, gun_item("blizzard", 20))
    aim_at(c, 460, 1.0)
    c.bot.use_item()
    c.expect("it shoots a snowball", "execute if entity @e[type=snowball]", 1)
    time.sleep(.4)
    c.bot.release_use()
    c.expect("a monster is slowed", "execute if entity @e[tag=t_target,nbt={active_effects:[{id:\"minecraft:slowness\"}]}]")
    c.check("but not hurt", lost(c) == 0, lost(c))
    c.expect("snow is used up", "execute unless items entity Tester weapon.mainhand *[custom_data~{mobnet:{gun:{ammo:20}}}]")
    c.r("kill @e[tag=t_target]")
    c.reset_player()


# ---------------------------------------------------------------- Femboy Kit


@test
def femboy_kit(c):
    x, y, z = 440, -60, 20
    outfit = {"head": "cat_ears", "chest": "hoodie", "legs": "skirt"}
    kit = lambda n: f"execute if items entity Tester weapon.mainhand *[count={n},custom_data~{{mobnet:{{makeover:true}}}}]"
    wears = lambda who, slot: f'execute if items entity {who} armor.{slot} *[item_model="mobnet:makeover/{outfit[slot]}"]'
    yaw, pitch = look_rotation((x + .5, y + EYE, z + .5), (x + 2.5, y + 1, z + .5))

    def ready(n=3, away=False):
        c.reset_player("Other", pos=(x + 2.5, y, z + .5))
        c.reset_player(pos=(x + .5, y, z + .5), rot=(yaw + (180 if away else 0), pitch))
        c.r(f"item replace entity Tester weapon.mainhand with {recipe_item('femboy_kit')} {n}")
        time.sleep(.3)

    # a friend in armour: it moves to their inventory, untouched
    ready()
    c.r('item replace entity Other armor.head with minecraft:diamond_helmet[enchantments={"minecraft:protection":4},damage=7]')
    c.r("item replace entity Other armor.legs with minecraft:iron_leggings")
    c.r("item replace entity Other armor.feet with minecraft:iron_boots")
    c.bot.use_item()
    for slot in outfit:
        c.expect(f"Other wears the {outfit[slot]}", wears("Other", slot))
        c.check(f"Tester's {slot} is left alone", not c.passes(f"execute if items entity Tester armor.{slot} *"))
    c.expect("the helmet is kept as it was", 'execute if items entity Other container.* minecraft:diamond_helmet[enchantments={"minecraft:protection":4},damage=7]')
    c.expect("the leggings too", "execute if items entity Other container.* minecraft:iron_leggings")
    c.expect("boots stay on", "execute if items entity Other armor.feet minecraft:iron_boots")
    c.expect("one kit is used", kit(2))
    time.sleep(.5)
    c.bot.use_item()
    c.expect_not("a second go uses nothing", kit(1))

    # clicking the player themselves, which sends an interaction before the item use
    ready()
    eid = wait_for(lambda: c.bot.find("player", (x + 2.5, y, z + .5), 1000), 3)
    c.check("Tester sees Other", eid is not None)
    c.bot.interact(eid)
    c.bot.use_item()
    c.expect("clicking them works", wears("Other", "chest"))
    c.expect("and uses one kit", kit(2))

    # no room, and Curse of Binding: armour stays on
    ready()
    for n in range(36):
        c.r(f"item replace entity Other container.{n} with minecraft:stone")
    c.r("item replace entity Other armor.head with minecraft:diamond_helmet")
    c.r('item replace entity Other armor.chest with minecraft:iron_chestplate[enchantments={"minecraft:binding_curse":1}]')
    c.bot.use_item()
    c.expect("a free slot is filled", wears("Other", "legs"))
    c.expect("with no room the helmet stays on", "execute if items entity Other armor.head minecraft:diamond_helmet")
    c.expect("a cursed chestplate stays on", "execute if items entity Other armor.chest minecraft:iron_chestplate")

    # nobody there: nothing happens, unless sneaking
    ready(away=True)
    c.bot.use_item()
    c.expect_not("nobody is dressed", "execute if items entity Other armor.chest *")
    c.check("the kit is kept", c.passes(kit(3)))
    c.check("Tester is not dressed", not c.passes("execute if items entity Tester armor.chest *"))
    c.bot.sneak(True)
    time.sleep(.4)
    c.bot.use_item()
    c.expect("sneaking dresses yourself", wears("Tester", "chest"))
    c.bot.sneak(False)
    c.check("not Other", not c.passes("execute if items entity Other armor.chest *"))
    c.expect("no tags are left behind", "execute unless entity @a[tag=mobnet.target] unless entity @a[tag=mobnet.user]")
    c.reset_player("Other")
    c.reset_player()


# ---------------------------------------------------------------- runner


def run(kind, only, plugins=()):
    srv = Server(kind, plugins).start()
    ships_on = "\nfunction mobnet:ship/tick" in (ROOT / "data/mobnet/function/tick.mcfunction").read_text()
    results = []
    try:
        srv.rcon("forceload add -16 -32 480 32")  # every overworld test area stays loaded
        srv.rcon("gamerule spawn_mobs false")  # wild slimes killed the bot in the middle of a test
        bot, other = Bot("Tester", port=PORT), Bot("Other", port=PORT)
        time.sleep(1)
        for fn in TESTS:
            if only and only not in fn.__name__:
                continue
            if fn.__name__.startswith("happy_ghast_ship") and not ships_on:
                print(f"[{kind}] SKIP {fn.__name__}: ships are switched off in tick.mcfunction")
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
