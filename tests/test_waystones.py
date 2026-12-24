"""End-to-end checks for the waystones, with real (bot) players on a real Paper server.

fake-floodgate/ stands in for Floodgate (see test_menu.py): players whose name starts with a dot are Bedrock players.

    python3 waystone-plugin/build.py && python3 tests/test_waystones.py [-k name] [--plugins DIR]

DIR holds the Floodgate, EssentialsX and LuckPerms jars, and GriefPrevention if you use it (tests/.cache/plugins unless you give another).
The tests don't depend on each other: to save time, run some with -k and the rest with TEST_PORT_OFFSET set to another number.
"""
import argparse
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
LOOK = "mushroom_stem[down=false,east=false,north=false,south=false,up=false,west=false]"
NETHER = "execute in minecraft:the_nether run"
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class Ways(ShopCtx):
    def at(self, bot, x, z=0, y=Y, dim="minecraft:overworld"):
        """Two blocks north of x z, looking at the foot of the block there. The bot forgets what it was told and shown."""
        yaw, pitch = look_rotation((x + .5, y + EYE, z - 1.5), (x + .5, y + .5, z + .5))
        self.r(f"execute in {dim} run {self.tp} {bot.name} {x + .5} {y} {z - 1.5} {yaw} {pitch}")
        time.sleep(.4)
        bot.dialog = None
        bot.messages.clear()

    def give(self, bot, name=None):
        self.r(f"clear {bot.name}")
        self.srv.rcon(f"waystones:waystone give {bot.name}")
        self.check("the item is a waystone", self.count(bot, 'mushroom_stem[item_model="mobnet:waystone"]') == 1)
        if name:
            self.r(f"item modify entity {bot.name} container.0 {{type:'minecraft:set_name',target:'custom_name',name:'{name}'}}")
        bot.hold(0)
        time.sleep(.2)

    def put(self, x, name=None, bot=None, z=0, y=Y, dim="minecraft:overworld"):
        """The bot puts a waystone down at x y z; returns its number."""
        bot = bot or self.ann
        self.at(bot, x, z, y, dim)
        self.give(bot, name)
        bot.place(x, y - 1, z, "up")
        self.told("it is ready", "is ready, and everyone can travel here", bot)
        self.check("the block is there", self.stands(x, z, y, dim), self.r(f"execute in {dim} run data get block {x} {y} {z}"))
        return self.number_of(x, z, y)

    def stands(self, x, z=0, y=Y, dim="minecraft:overworld"):
        return self.passes(f"execute in {dim} if block {x} {y} {z} {LOOK}")

    def saved(self):
        file = self.srv.dir / "plugins/Waystones/waystones.yml"
        return file.read_text() if file.exists() else ""

    def number_of(self, x, z=0, y=Y):
        for entry in self.saved().split("- id: ")[1:]:
            if re.search(rf"\bx: {x}\n\s+y: {y}\n\s+z: {z}\n", entry + "\n"):
                return int(entry.split("\n")[0])
        return None

    def click(self, bot, x, z=0, y=Y):
        time.sleep(.5)  # quicker clicks count as one
        bot.dialog = None
        bot.place(x, y, z, "north")

    def shown(self, what, bot, *texts, without=()):
        """The Java dialog on screen has these texts."""
        d = wait_for(lambda: bot.dialog and all(t.encode() in bot.dialog for t in texts) and bot.dialog, 4)
        self.check(what, d and not any(t.encode() in d for t in without), bot.dialog)

    def go(self, bot, where):
        self.say(f"waystone go {where}", bot)

    def beside(self, what, bot, x, z=0, y=Y, dim="minecraft:overworld", timeout=7):
        self.expect(what, f"execute in {dim} positioned {x + .5} {y} {z + .5} if entity @a[name={bot.name},distance=.9..1.9]", timeout)

    def dig(self, bot, x, z=0, y=Y):
        for action, wait in ((0, 1.2), (3, .3)):  # start, and stop because it is done
            bot.seq += 1
            bot._send(PLAYER_ACTION, varint(action) + block_pos(x, y, z) + b"\2" + varint(bot.seq))
            time.sleep(wait)

    def clean(self):
        """Takes every waystone away, so that the next test starts without any."""
        for entry in self.saved().split("- id: ")[1:]:
            x, y, z, world = (re.search(rf"\b{k}: (\S+)", entry).group(1) for k in ("x", "y", "z", "world"))
            self.r(f"execute in {world} run setblock {x} {y} {z} air")

    def rested(self):
        """Long enough after the last fight."""
        time.sleep(10.5)


@test
def crafting(c):
    def craft():
        c.r(f"setblock 0 {Y} 8 air")
        c.r("kill @e[type=item]")
        c.r(f"setblock 0 {Y} 8 crafter[orientation=up_north]")
        for slot, item in enumerate((None, "amethyst_shard", None, "stone_bricks", "ender_pearl", *["stone_bricks"] * 4)):
            if item:
                c.r(f"item replace block 0 {Y} 8 container.{slot} with {item} 1")
        c.r(f"setblock 1 {Y} 8 redstone_block")
        c.expect("a crafter makes one", 'execute if entity @e[type=item,nbt={Item:{id:"minecraft:mushroom_stem",count:1,components:{"minecraft:item_model":"mobnet:waystone"}}}]')
        c.r(f"setblock 1 {Y} 8 air")
    craft()
    c.expect("players know the recipe", "execute if entity @a[name=Ann,nbt={recipeBook:{recipes:['waystones:waystone']}}]")
    c.r("reload")
    time.sleep(3)
    craft()
    c.r("kill @e[type=item]")


@test
def place_and_name(c):
    c.at(c.ann, 4)
    c.give(c.ann)
    c.ann.place(4, Y - 1, 0, "up")
    c.told("told", "Ann's waystone is ready", c.ann)
    c.shown("asked for a name", c.ann, "Name this waystone", "Ann's waystone", f"waystone rename #{c.number_of(4)} $(typed)")
    c.check("the item is used up", c.count(c.ann, "mushroom_stem") == 0)
    c.check("the block is a waystone", c.stands(4))
    c.say(f"waystone rename #{c.number_of(4)}   #Harbour   Town ", c.ann)
    c.told("renamed", "now called Harbour Town", c.ann)
    label = f"data get entity @e[type=text_display,x=4,y={Y},z=0,dx=0,dy=3,dz=0,limit=1] text"
    c.check("the name floats above it", wait_for(lambda: "Harbour Town" in c.r(label), 3), c.r(label))
    n = c.put(8, "harbour town")
    c.check("a name that is taken gets a number", "harbour town 2" in c.saved(), c.saved())
    c.say(f"waystone rename #{n} HARBOUR TOWN", c.ann)
    c.told("and can't be chosen", "already called", c.ann)
    c.at(c.bob, 4)
    c.say("waystone rename Mine", c.bob)
    c.told("someone else can't rename it", "belongs to Ann", c.bob)
    c.say("waystone private", c.bob)
    c.told("nor hide it", "belongs to Ann", c.bob)
    c.r(f"setblock 4 {Y} 1 mushroom_stem")
    c.r(f"setblock 5 {Y} 0 mushroom_stem")
    c.check("mushroom stems beside it don't change it", c.stands(4))
    c.r(f"fill 4 {Y} 1 5 {Y} 1 air")
    c.r(f"setblock 5 {Y} 0 air")


@test
def choose_and_travel(c):
    a, b = c.put(12, "Oak Hill"), c.put(20, "Pine Lake")
    c.at(c.bob, 12)
    c.click(c.bob, 12)
    c.shown("a click shows where to go", c.bob, "Oak Hill", "Pine Lake", "by Ann, 8 blocks away", f"/waystone go #{b}", without=(f"go #{a}\"", "Rename this"))
    c.at(c.ann, 12)
    c.click(c.ann, 12)
    c.shown("its owner can also change it", c.ann, "Rename this waystone", "Make it private")
    c.go(c.bob, f"#{b}")
    c.told("told to stand still", "Stand still", c.bob)
    c.expect_not("not there yet", f"execute positioned 20.5 {Y} .5 if entity @a[name=Bob,distance=..3]", 1.5)
    c.beside("beside the waystone", c.bob, 20)
    c.told("welcomed", "Welcome to Pine Lake", c.bob)
    c.expect("facing it", f"execute as Bob at @s positioned ^ ^ ^1 if entity @s[distance=..1.1] positioned 20.5 ~ .5 if entity @s[distance=..2]")
    yaw, z = c.number("data get entity Bob Rotation[0]"), c.number("data get entity Bob Pos[2]")
    c.check("turned to it", z > 1 and abs(abs(yaw) - 180) < 2, (yaw, z))
    c.at(c.bob, 60, 30)
    c.go(c.bob, "oak hill")
    c.beside("by name, from anywhere", c.bob, 12)
    c.go(c.bob, "Nowhere")
    c.told("no such place", "no waystone called", c.bob)
    c.say("waystone", c.bob)
    c.shown("the command shows the list", c.bob, "Oak Hill", "Pine Lake")
    c.say("waystone dance", c.bob)
    c.told("help for a mistyped command", "/waystone go", c.bob)


@test
def what_stops_a_traveller(c):
    n = c.put(28, "Stop")
    def stays(what, why):
        c.told(what, why, c.bob)
        c.expect_not(f"{what}: stays", f"execute positioned 28.5 {Y} .5 if entity @a[name=Bob,distance=..3]", 3.5)
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(1)
    c.r(f"{c.tp} Bob 63 {Y} 0")
    stays("moving", "You moved")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(1)
    c.r("damage Bob 1 minecraft:generic")
    stays("being hurt", "You were hurt")
    c.at(c.bob, 60)
    c.r(f'summon minecart 60.5 {Y} -1.5 {{Tags:["w_cart"]}}')
    c.r("ride Bob mount @e[tag=w_cart,limit=1]")
    c.go(c.bob, f"#{n}")
    stays("riding", "Get off")
    c.r("ride Bob dismount")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(1)
    c.r(f"{c.tp} @e[tag=w_cart] Bob")
    c.r("ride Bob mount @e[tag=w_cart,limit=1]")
    c.expect_not("getting on something on the way", f"execute positioned 28.5 {Y} .5 if entity @a[name=Bob,distance=..3]", 4)
    c.r("kill @e[tag=w_cart]")
    c.r("gamemode spectator Bob")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    stays("a spectator", "can't travel like this")
    c.r("gamemode survival Bob")
    c.at(c.bob, 60)
    c.r(f'summon zombie 60.5 {Y} -0.5 {{NoAI:1b,Tags:["w_z"],PersistenceRequired:1b,equipment:{{head:{{id:"minecraft:stone_button"}}}}}}')
    c.r("damage Bob 1 minecraft:mob_attack by @e[tag=w_z,limit=1]")
    c.go(c.bob, f"#{n}")
    stays("after being hit", "You were just in a fight")
    c.rested()
    zombie = wait_for(lambda: c.bob.find("zombie", (60.5, Y, -.5)), 3)
    c.check("the zombie is seen", zombie)
    c.bob.attack(zombie)
    time.sleep(.3)
    c.go(c.bob, f"#{n}")
    stays("after hitting a monster", "You were just in a fight")
    c.r("kill @e[tag=w_z]")
    c.rested()
    c.go(c.bob, f"#{n}")
    c.beside("and then it works", c.bob, 28)


@test
def mob_net(c):
    """A caught player can't leave the net this way, and goes along when the one carrying them travels."""
    n = c.put(36, "Net", y=70, dim="minecraft:the_nether")
    c.at(c.bob, 60, 10)
    c.r(f"{c.tp} Ann 60.5 {Y} 10.5 180 0")
    c.r("clear Bob")
    c.r(f"item replace entity Bob weapon.mainhand with {recipe_item('mob_net')}")
    c.bob.hold(0)
    time.sleep(.5)
    c.bob.use_item()
    held = "execute as Ann if entity @s[gamemode=spectator]"
    c.expect("Ann is caught", held)
    c.go(c.ann, f"#{n}")
    c.told("no way out of a net", "can't travel like this", c.ann)
    c.go(c.bob, f"#{n}")
    c.beside("the carrier travels", c.bob, 36, y=70, dim="minecraft:the_nether")
    c.expect("with the caught player", "execute at Bob as Ann if entity @s[gamemode=spectator,distance=..3]", 5)
    c.bob.use_item()
    c.expect("who can be let out there", "execute at Bob as Ann if entity @s[gamemode=survival,distance=..8]", 5)


@test
def other_dimensions(c):
    a = c.put(44, "Up here")
    b = c.put(44, "Hell", y=70, dim="minecraft:the_nether")
    e = c.put(100, "End", y=70, dim="minecraft:the_end")
    c.at(c.bob, 44)
    c.click(c.bob, 44)
    c.shown("says which dimension", c.bob, "in the Nether", "in the End")
    c.go(c.bob, f"#{b}")
    c.beside("to the Nether", c.bob, 44, y=70, dim="minecraft:the_nether")
    c.go(c.bob, f"#{e}")
    c.beside("to the End", c.bob, 100, y=70, dim="minecraft:the_end")
    c.go(c.bob, f"#{a}")
    c.beside("and back", c.bob, 44)


@test
def far_away_chunks(c):
    """The chunks there are not loaded, and the waystone is in the corner of one."""
    x = 4096
    c.r(f"forceload add {x - 1} -1 {x} 0")
    n = c.put(x, "Far")
    c.r(f"forceload remove {x - 1} -1 {x} 0")
    c.at(c.ann, 60)
    c.check("unloaded", wait_for(lambda: not c.passes(f"execute if loaded {x} {Y} 0"), 40, 1))
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    c.beside("arrived", c.bob, x, timeout=15)
    c.expect("the name is back", f"execute if entity @e[type=text_display,x={x},y={Y},z=0,dx=0,dy=3,dz=0]")


@test
def safe_arrival(c):
    x, y = 70, -40
    c.r(f"fill {x - 3} {y - 3} -3 {x + 3} {y + 3} 3 air")
    c.r(f"setblock {x} {y - 1} 0 stone")
    c.at(c.ann, x, 0, y - 1)
    c.r(f"setblock {x} {y - 2} -2 stone")
    c.r(f"{c.tp} Ann {x + .5} {y - 1} -1.5")
    c.give(c.ann, "Ledge")
    c.ann.place(x, y - 1, 0, "up")
    c.told("warned that nobody can arrive", "no safe place to stand", c.ann)
    n = c.number_of(x, y=y)

    def go(what, spot=None, height=0):
        c.r("effect clear Bob")
        c.at(c.bob, 60)
        c.go(c.bob, f"#{n}")
        if spot:
            c.expect(what, f"execute positioned {x + .5 + spot[0]} {y + height} {.5 + spot[1]} if entity @a[name=Bob,distance=..0.2]", 7)
        else:
            c.told(what, "no safe place to stand", c.bob)
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(3.2)
    c.told("a drop on every side", "no safe place to stand", c.bob)
    c.expect("so nobody goes", f"execute positioned 60.5 {Y} -1.5 if entity @a[name=Bob,distance=..1]")
    # a floor all around, but every block of it is dangerous except one
    c.r(f"fill {x - 1} {y - 1} -1 {x + 1} {y - 1} 1 stone")
    ring = [(0, 1), (-1, 0), (0, -1), (1, 0), (-1, 1), (-1, -1), (1, -1), (1, 1)]
    bad = ["lava", "fire", "stone", "water", "sweet_berry_bush[age=3]", "oak_fence", "stone_pressure_plate", None]
    c.r("gamerule fire_spread_radius_around_player 0")
    for (dx, dz), block in zip(ring, bad):
        if block == "stone":  # a wall
            c.r(f"fill {x + dx} {y} {dz} {x + dx} {y + 2} {dz} stone")
        elif block in ("lava", "water"):  # held in, so that it does not flow
            c.r(f"setblock {x + dx} {y - 1} {dz} {block}")
            c.r(f"setblock {x + dx} {y - 2} {dz} stone")
        elif block:
            c.r(f"setblock {x + dx} {y} {dz} {block}")
    go("only one corner is safe", ring[-1])
    c.r(f"setblock {x + 1} {y + 1} 1 stone")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(3)
    c.told("too low to stand", "no safe place to stand", c.bob)
    c.r(f"setblock {x + 1} {y + 1} 1 air")
    c.r(f"setblock {x + 1} {y - 1} 1 magma_block")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(3)
    c.told("a hot floor", "no safe place to stand", c.bob)
    c.r(f"setblock {x + 1} {y - 1} 1 stone")
    c.r(f"setblock {x + 1} {y} 1 red_carpet")
    go("on a carpet", ring[-1], .0625)
    c.r(f"setblock {x + 1} {y} 1 stone_slab")
    go("on a slab", ring[-1], .5)
    c.r(f"setblock {x + 1} {y} 1 stone")
    go("one block up", ring[-1], 1)


@test
def breaking(c):
    n = c.put(76, "Breaky")
    c.at(c.bob, 76)
    c.dig(c.bob, 76)
    c.told("others can't", "belongs to Ann", c.bob)
    c.check("it still stands", c.stands(76) and c.number_of(76) == n)
    c.r("clear Ann")
    c.at(c.ann, 76, 1)
    c.dig(c.ann, 76)
    c.expect("gone", f"execute if block 76 {Y} 0 air")
    c.check("from the list too", c.number_of(76) is None and "Breaky" not in c.saved())
    c.expect("and its name", f"execute unless entity @e[type=text_display,x=76,y={Y},z=0,dx=0,dy=3,dz=0]")
    c.r(f"execute at @e[type=item,x=76,y={Y},z=0,distance=..6,limit=1] run {c.tp} Ann ~ ~ ~")  # it can land out of reach
    named = 'mushroom_stem[custom_name="Breaky",item_model="mobnet:waystone"]'
    c.check("the item comes back", wait_for(lambda: c.count(c.ann, named) == 1, 4), c.r("data get entity Ann Inventory"))
    time.sleep(1)
    c.check("once", c.count(c.ann, "mushroom_stem") == 1 and not c.passes(f"execute if entity @e[type=item,x=76,y={Y},z=0,distance=..6]"))
    c.go(c.bob, f"#{n}")
    c.told("an old menu leads nowhere", "is gone", c.bob)
    c.at(c.ann, 76)
    c.ann.hold(0)
    time.sleep(.2)
    c.ann.place(76, Y - 1, 0, "up")
    c.told("it kept its name", "Breaky is ready", c.ann)
    c.check("and does not ask for one", c.ann.dialog is None)
    # broken while someone is on the way
    c.at(c.bob, 60)
    c.go(c.bob, "Breaky")
    c.r("gamemode creative Ann")
    time.sleep(.3)
    c.dig(c.ann, 76)
    time.sleep(2)
    c.told("broken meanwhile", "Breaky is gone", c.bob)
    c.check("nothing drops in creative", not c.passes(f"execute if entity @e[type=item,x=76,y={Y},z=0,distance=..6]"))
    c.r("gamemode survival Ann")
    c.put(76, "Breaky")
    c.r("op Bob")
    c.r("clear Bob")
    c.at(c.bob, 76, 1)
    c.dig(c.bob, 76)
    c.expect("an operator can break it", f"execute if block 76 {Y} 0 air")
    c.r("deop Bob")
    c.r("kill @e[type=item]")


@test
def blasts_and_pistons(c):
    c.put(84, "Tough")
    c.at(c.ann, 60)
    c.at(c.bob, 60)
    c.r(f"setblock 86 {Y} 0 dirt")
    c.r(f"summon tnt 85.5 {Y} 0.5 {{fuse:1}}")
    if "GriefPrevention" in c.srv.rcon("bukkit:plugins"):  # which lets no blast break blocks
        time.sleep(2)
    else:
        c.expect("the blast breaks other blocks", f"execute if block 86 {Y} 0 air", 4)
    c.check("but not the waystone", c.stands(84))
    c.r(f"fill 80 {Y - 1} -4 88 {Y - 1} 4 stone")
    c.r(f"setblock 82 {Y} 0 piston[facing=east]")
    c.r(f"setblock 83 {Y} 0 dirt")
    c.r(f"setblock 82 {Y + 1} 0 redstone_block")
    time.sleep(1)
    c.check("a piston can't push it", c.stands(84) and c.passes(f"execute if block 82 {Y} 0 piston[extended=false]"))
    c.r(f"fill 82 {Y} 0 83 {Y + 1} 0 air")
    if "GriefPrevention" not in c.srv.rcon("bukkit:plugins"):  # which lets no piston move outside a claim
        c.r(f"setblock 84 {Y} 2 sticky_piston[facing=north]")
        c.r(f"setblock 85 {Y} 2 redstone_block")
        c.expect("a sticky piston reaches it", f"execute if block 84 {Y} 2 sticky_piston[extended=true]")
        time.sleep(.5)
        c.r(f"setblock 85 {Y} 2 air")
        time.sleep(1)
        c.check("but can't pull it", c.stands(84))
    c.check("no item came out", not c.passes("execute if entity @e[type=item,nbt={Item:{id:\"minecraft:mushroom_stem\"}}]"))
    c.r(f"fill 84 {Y} 1 85 {Y} 2 air")


@test
def taken_by_a_command(c):
    n = c.put(92, "Ghost")
    c.r(f"setblock 92 {Y} 0 dirt")
    c.at(c.bob, 92)
    c.dig(c.bob, 92)
    c.expect("what stands there now is ordinary", f"execute if block 92 {Y} 0 air")
    c.check("off the list", c.number_of(92) is None)
    n = c.put(92, "Ghost")
    c.r(f"setblock 92 {Y} 0 air")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    time.sleep(3)
    c.told("the traveller is told", "Ghost is gone", c.bob)
    c.check("off the list again", c.number_of(92) is None)


@test
def private(c):
    n = c.put(98, "Secret")
    c.at(c.ann, 98)
    c.say("waystone private", c.ann)
    c.told("made private", "Only you can travel to Secret", c.ann)
    c.at(c.bob, 60)
    c.say("waystone list", c.bob)
    c.shown("not in the list of others", c.bob, "Done", without=("Secret",))
    c.go(c.bob, f"#{n}")
    c.told("not by number", "is gone", c.bob)
    c.go(c.bob, "secret")
    c.told("not by name", "no waystone called", c.bob)
    c.check("nor when typing", "Secret" not in str(c.bob.command_tree))
    c.at(c.ann, 60)
    c.say("waystone list", c.ann)
    c.shown("but the owner sees it", c.ann, "Secret", "private")
    c.go(c.ann, "Secret")
    c.beside("and goes there", c.ann, 98)
    c.say(f"waystone public #{n}", c.ann)
    c.told("public again", "Everyone can travel", c.ann)
    c.at(c.bob, 60)
    c.say("waystone list", c.bob)
    c.shown("everyone sees it", c.bob, "Secret")


@test
def not_too_many(c):
    """Bed puts down ten, and there are more than fit on one page."""
    c.at(c.bed, 50, 24)
    for i in range(11):
        c.srv.rcon("waystones:waystone give .Bed")
    c.bed.hold(0)
    time.sleep(.3)
    c.r("clear .Bed")
    c.r("gamemode survival .Bed")
    for i in range(11):
        c.at(c.bed, 40 + i * 2, 24)
        c.give(c.bed, f"Row {i:02}")
        c.bed.place(40 + i * 2, Y - 1, 24, "up")
        time.sleep(.3)
    c.told("the eleventh is refused", "You already have 10 waystones", c.bed)
    c.check("and stays in the hand", c.count(c.bed, "mushroom_stem") == 1 and c.passes(f"execute if block 60 {Y} 24 air"))
    for i in range(10):
        c.put(40 + i * 2, f"Second {i:02}", z=28)
    c.put(60, "Third", bot=c.bob, z=28)
    c.say("waystone", c.bob)
    c.shown("the first page", c.bob, "Row 00", "waystone list 2")
    c.say("waystone list 2", c.bob)
    c.shown("the second page", c.bob, "Third", without=("Row 00", "waystone list 3"))
    c.r(f"fill 40 {Y} 24 60 {Y} 28 air")
    for i in range(10):
        c.r(f"setblock {40 + i * 2} {Y} 24 dirt")


@test
def bedrock_forms(c):
    c.at(c.bed, 4, 12)
    c.give(c.bed)
    c.bed.place(4, Y - 1, 12, "up")
    form = c.form(c.bed, "Name this waystone")
    c.check("filled in", form["content"][1]["default"] == ".Bed's waystone", form)
    c.answer(c.bed, [None, "Bed Rock"])
    c.told("named", "now called Bed Rock", c.bed)
    c.put(12, "Elsewhere", z=12)
    c.at(c.bed, 4, 12)
    c.click(c.bed, 4, 12)
    form = c.form(c.bed, "Bed Rock")
    c.check("no dialog for Bedrock", c.bed.dialog is None)
    c.check("says who and how far", any(re.fullmatch(r"Elsewhere\nby Ann, 8 blocks away", b["text"]) for b in form["buttons"]), form)
    c.tap(c.bed, "Bed Rock", "Make it private")
    c.told("private", "Only you can travel to Bed Rock", c.bed)
    c.click(c.bed, 4, 12)
    c.tap(c.bed, "Bed Rock", "Rename this waystone")
    c.form(c.bed, "Name this waystone")
    c.answer(c.bed, [None, "Bedrock"])
    c.told("renamed", "now called Bedrock", c.bed)
    c.say("waystone", c.bed)
    c.tap(c.bed, "Waystones", "Elsewhere")
    c.beside("travelled", c.bed, 12, 12)
    c.say("waystone", c.bed)
    c.tap(c.bed, "Waystones", "Done")
    c.check("the form closes", wait_for(lambda: c.raw(c.bed) is None, 4), c.raw(c.bed))


@test
def after_a_restart(c):
    n = c.put(108, "Lasting")
    c.at(c.ann, 108)
    c.say("waystone private", c.ann)
    c.told("private", "Only you", c.ann)
    before = c.saved()
    c.restart()
    c.r = c.srv.rcon
    c.ann, c.bob, c.bed = (Bot(b, port=PORT) for b in ("Ann", "Bob", ".Bed"))
    time.sleep(5)
    c.check("the list is the same", c.saved() == before, c.saved())
    c.check("the block is still there", c.stands(108))
    out = wait_for(lambda: "ount: 1" in (o := c.r(f"execute if entity @e[type=text_display,x=108,y={Y},z=0,dx=0,dy=3,dz=0]")) and o, 5)
    c.check("with its name above it, once", out)
    c.at(c.ann, 60)
    c.go(c.ann, f"#{n}")
    c.beside("and it works", c.ann, 108)
    m = c.put(112, "Newer")
    c.check("numbers are not used again", m > n, (m, n))


@test
def grief_prevention(c):
    if "GriefPrevention" not in c.srv.rcon("bukkit:plugins"):
        print("  (GriefPrevention is not installed: --plugins has no jar)")
        return
    c.srv.rcon("griefprevention:adjustbonusclaimblocks Ann 1000")
    c.at(c.ann, 60, 60)
    c.r("clear Ann")
    c.r("item replace entity Ann weapon.mainhand with golden_shovel")
    c.ann.hold(0)
    time.sleep(.3)
    c.say("claim 5", c.ann)
    claims = c.srv.dir / "plugins/GriefPreventionData/ClaimData"
    c.check("the land is claimed", wait_for(lambda: list(claims.glob("[0-9]*.yml")), 5), c.ann.messages)
    c.at(c.bob, 60, 60)
    c.give(c.bob, "Intruder")
    c.bob.place(60, Y - 1, 60, "up")
    time.sleep(1)
    c.check("a stranger can't put one down", c.passes(f"execute if block 60 {Y} 60 air") and "Intruder" not in c.saved())
    c.check("and keeps it", c.count(c.bob, "mushroom_stem") == 1)
    n = c.put(60, "Home", z=60)
    c.at(c.bob, 60, 60)
    c.r("clear Bob")
    c.click(c.bob, 60, 60)
    c.shown("a stranger can use one", c.bob, "Home")
    c.at(c.bob, 60)
    c.go(c.bob, f"#{n}")
    c.beside("and arrive there", c.bob, 60, 60)
    # Bob's own waystone, which Ann then claims the land around: trust is needed to break it
    c.put(80, "Bobs", bot=c.bob, z=60)
    c.at(c.ann, 80, 60)
    c.r("item replace entity Ann weapon.mainhand with golden_shovel")
    time.sleep(.3)
    c.say("claim 5", c.ann)
    c.check("a second claim", wait_for(lambda: len(list(claims.glob("[0-9]*.yml"))) == 2, 5), c.ann.messages)
    c.at(c.bob, 80, 60)
    c.r("clear Bob")
    c.dig(c.bob, 80, 60)
    c.check("the claim stops its owner breaking it", c.stands(80, 60) and "Bobs" in c.saved())
    c.at(c.ann, 80, 60)
    c.dig(c.ann, 80, 60)
    c.told("and the waystone stops the claim's", "belongs to Bob", c.ann)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of Floodgate, EssentialsX and LuckPerms jars")
    ap.add_argument("--no-floodgate", action="store_true", help="leave the stand-in out: the Java tests must pass without it")
    a = ap.parse_args()
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        plugins = [ROOT / "dist/Waystones.jar"]
        if not a.no_floodgate:
            plugins.append(Path(tmp) / "FakeFloodgate.jar")
            fake_floodgate(a.plugins, plugins[-1])
        plugins += [p for n in ("EssentialsX", "LuckPerms", "GriefPrevention") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1]]
        srv = Server("paper", plugins)
        try:
            srv.start()
            for command in ("forceload add -16 -16 128 80", "gamerule spawn_mobs false", "gamerule respawn_radius 0",
                            f"{NETHER} forceload add 16 -16 64 16", "execute in minecraft:the_end run forceload add 80 -16 128 16",
                            *(f"{NETHER} fill {x - 6} 70 -6 {x + 6} 75 6 air" for x in (36, 44)), f"{NETHER} fill 28 69 -6 52 69 6 obsidian",
                            "execute in minecraft:the_end run fill 94 69 -6 106 69 6 obsidian",
                            "execute in minecraft:the_end run fill 94 70 -6 106 75 6 air"):
                srv.rcon(command)
                time.sleep(.2)
            bots = {n: Bot(b, port=PORT) for n, b in dict(ann="Ann", bob="Bob", bed=".Bed").items()}
            time.sleep(5)  # EssentialsX protects players who just joined
            for fn in TESTS:
                if not any(k in fn.__name__ for k in a.k.split(",")) or a.no_floodgate and "bedrock" in fn.__name__:
                    continue
                c = Ways(srv, bots["ann"], bots["bob"])
                vars(c).update(bots)
                c.restart = lambda: restart(srv)
                err = None
                try:
                    fn(c)
                except Failed as e:
                    err = str(e)
                c.clean()
                bots = {n: getattr(c, n) for n in bots}
                failed += bool(err)
                print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
            log = "".join(f.read_text(errors="replace") for f in srv.dir.glob("out*.log"))
            bad = [l for l in log.splitlines() if ("[Waystones]" in l or "floodgate" in l) and ("ERROR" in l or "WARN" in l and "not there any more" not in l)
                   or "dev.mobnet" in l]
            print("plugin errors in the log:", bad[:5] or "none")
            failed += bool(bad)
        finally:
            srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
