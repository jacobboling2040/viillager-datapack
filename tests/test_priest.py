"""End-to-end checks for the priest plugin, with real (bot) players on a real Paper server.

    python3 priest-plugin/build.py && python3 tests/test_priest.py [--plugins DIR]
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import Bot, string, wait_for  # noqa: E402
from run_tests import Ctx, Failed  # noqa: E402
from server import PORT, ROOT, Server  # noqa: E402

COMMANDS = ("bless protection absolution sanctify divinefavor holystrength pilgrimage anoint exorcise miracle "
            "benediction consecrate last lastrites purgatory indulgence church").split()
PURGATORY = "priest:purgatory"
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class Priest(Ctx):
    def say(self, command, bot=None):
        bot = bot or self.bot
        # the server kicks players who send more than about one command a second for long
        time.sleep(max(0, getattr(bot, "last_command", 0) + 1 - time.time()))
        bot.last_command = time.time()
        bot.messages.clear()
        bot.command(command)

    def told(self, what, text, bot=None):
        bot = bot or self.bot
        self.check(what, wait_for(lambda: any(text.encode() in m for m in list(bot.messages)), 3), bot.messages[-3:])

    def effect(self, name, effect, level, seconds, timeout=3):
        """The player has an effect at this level (1 = I) with about this long left."""
        sel = f'data get entity {name} active_effects[{{id:"minecraft:{effect}"}}]'
        out = wait_for(lambda: "duration" in self.r(sel) and self.r(sel), timeout)
        self.check(f"{name} has {effect}", out, self.r(f"data get entity {name} active_effects"))
        amp = self.number(sel + ".amplifier") if "amplifier" in out else 0
        self.check(f"{effect} level", amp == level - 1, out)
        left = self.number(sel + ".duration") / 20
        self.check(f"{effect} lasts {seconds} s", seconds - 8 <= left <= seconds, out)

    def points(self, n, name="Tester"):
        self.say(f"purgatory {name} set {n}")
        self.told(f"points set to {n}", f"has {n} purgatory points")

    def dim(self, name, dim):
        self.expect(f"{name} is in {dim}", f"execute in {dim} if entity @a[name={name},distance=0..]", 6)

    def die(self, name="Tester", bot=None):
        bot = bot or self.other
        self.r(f"kill {name}")
        time.sleep(1.5)
        self.check(f"{name} respawned", wait_for(lambda: bot.alive and not bot._loading, 6))


@test
def only_the_priest(c):
    def offered(bot, name):
        return string(name) in bot.command_tree
    for name in COMMANDS:
        c.check(f"/{name} offered to Lithium68", offered(c.bot, name))
        c.check(f"/{name} offered to .Lithium68", offered(c.bedrock, name))
        c.check(f"/{name} hidden from others", not offered(c.other, name))
    c.r("op Tester")  # not even an operator
    for command in ("bless Tester", "priest:bless Tester", "miracle Tester", "purgatory Tester set 5", "church set 10"):
        c.say(command, c.other)
    time.sleep(1)
    c.check("an operator cannot bless", "regeneration" not in c.r("data get entity Tester active_effects"))
    c.r("deop Tester")
    c.say("purgatory Tester")
    c.told("nor change points", "has 0 purgatory points")
    c.say("bless Tester", c.bedrock)
    c.effect("Tester", "regeneration", 2, 30)


@test
def each_blessing(c):
    for command, effects in {
        "bless": [("regeneration", 2, 30)],
        "protection": [("resistance", 2, 180)],
        "sanctify": [("fire_resistance", 1, 300), ("resistance", 1, 300)],
        "divinefavor": [("luck", 1, 600), ("haste", 1, 600)],
        "holystrength": [("strength", 2, 120)],
        "pilgrimage": [("speed", 2, 300), ("saturation", 1, 10)],
        "anoint": [("absorption", 2, 120)],
    }.items():
        c.r("effect clear Tester")
        time.sleep(.2)
        c.say(f"{command} Tester")
        for e in effects:
            c.effect("Tester", *e)
    c.check("anoint gives 4 extra hearts", c.number("data get entity Tester AbsorptionAmount") == 8)
    c.say("bless Nobody")
    c.told("a wrong name is explained", "No player named Nobody")


@test
def absolution_and_miracle(c):
    c.r("effect clear Tester")
    for e in ("poison", "weakness", "slowness", "darkness", "speed"):
        c.r(f"effect give Tester {e} 60")
    c.say("absolution Tester")
    time.sleep(.5)
    out = c.r("data get entity Tester active_effects")
    c.check("only the good effect is left", "speed" in out and out.count("id:") == 1, out)
    c.r("effect give Tester hunger 4 255")
    c.r("damage Tester 9 minecraft:generic")
    time.sleep(4)
    before = c.number("data get entity Tester Health"), c.number("data get entity Tester foodLevel")
    c.check("hurt and hungry first", before[0] < 20 and before[1] < 20, before)
    c.say("miracle Tester")
    time.sleep(.4)
    after = c.number("data get entity Tester Health"), c.number("data get entity Tester foodLevel")
    c.check("fully healed and fed", after == (20, 20), after)


@test
def exorcise(c):
    c.r("effect give Tester poison 60")
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 40.5 -60 0.5")
    c.r('execute in minecraft:overworld run summon husk 43.5 -60 0.5 {Tags:["t"],PersistenceRequired:1b}')
    c.r('execute in minecraft:overworld run summon cow 40.5 -60 3.5 {Tags:["t2"],NoAI:1b}')
    time.sleep(.5)
    c.say("exorcise Tester")
    c.expect("the undead mob is pushed away", "execute at Tester if entity @e[tag=t,distance=8..]")
    c.expect_not("and stays away", "execute at Tester if entity @e[tag=t,distance=..6]", 3)
    c.expect("a cow is not", "execute at Tester if entity @e[tag=t2,distance=..4]")
    c.check("poison is gone", "poison" not in c.r("data get entity Tester active_effects"))
    c.r("kill @e[tag=t]")
    c.r("kill @e[tag=t2]")


@test
def benediction(c):
    c.r("effect clear @a")
    c.r(f"execute in minecraft:overworld run {c.tp} Lithium68 40.5 -60 0.5")
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 54.5 -60 0.5")
    c.r(f"execute in minecraft:overworld run {c.tp} .Lithium68 57.5 -60 0.5")
    time.sleep(.5)
    c.say("benediction")
    c.effect("Tester", "regeneration", 2, 30)
    c.effect("Lithium68", "regeneration", 2, 30)
    c.check("17 blocks away is too far", "regeneration" not in c.r("data get entity .Lithium68 active_effects"))


@test
def consecrate(c):
    # a spawner makes spawns quick and certain; it goes through the same event as natural ones
    def spawner(x):
        c.r(f"execute in minecraft:overworld run setblock {x} -60 6 spawner{{SpawnData:{{entity:{{id:\"minecraft:husk\"}}}},"
            "Delay:20,MinSpawnDelay:20,MaxSpawnDelay:21,SpawnCount:4,RequiredPlayerRange:60,MaxNearbyEntities:30}")
    c.r("time set midnight")
    c.r("difficulty normal")
    c.r("gamerule spawn_monsters true")
    c.r(f"execute in minecraft:overworld run {c.tp} Lithium68 0.5 -60 0.5")
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 60.5 -60 0.5")
    c.r("gamemode creative Tester")
    c.r("gamemode creative Lithium68")
    c.say("consecrate")
    c.told("consecrated", "No hostile mobs will spawn")
    spawner(3)
    spawner(60)
    c.expect("mobs still spawn far away", "execute positioned 60 -60 6 if entity @e[type=husk,distance=..10]", 15)
    c.expect_not("none spawn near the priest", "execute positioned 3 -60 6 if entity @e[type=husk,distance=..10]", 3)
    c.r(f"execute in minecraft:overworld run {c.tp} Lithium68 60.5 -60 0.5")
    c.expect("the old place works again once the priest leaves",
             "execute positioned 3 -60 6 if entity @e[type=husk,distance=..10]", 15)
    for x in (3, 60):
        c.r(f"execute in minecraft:overworld run setblock {x} -60 6 air")
    c.r("kill @e[type=husk]")
    c.r("gamemode survival Tester")
    c.r("gamemode survival Lithium68")


@test
def last_rites(c):
    for command in ("last rites Tester", "lastrites Tester"):
        c.r("effect clear Tester")
        time.sleep(1)
        c.say(command)
        c.told("last rites given", "You gave Tester the blessing")
        c.r("damage Tester 100 minecraft:generic")
        time.sleep(.5)
        c.check("saved from death", c.other.alive and c.number("data get entity Tester Health") > 0)
        c.effect("Tester", "regeneration", 2, 45)
        c.effect("Tester", "absorption", 2, 5)
    time.sleep(1)
    c.r("effect clear Tester")
    c.r("damage Tester 100 minecraft:generic")
    c.check("only once", wait_for(lambda: not c.other.alive, 3))
    c.check("then respawns", wait_for(lambda: c.other.alive, 6))


@test
def points_and_blessings(c):
    c.points(24)
    c.r("effect clear Tester")
    c.say("holystrength Tester")
    c.effect("Tester", "strength", 2, 120)
    c.say("purgatory Tester add 1")
    c.told("points add up", "has 25 purgatory points")
    c.r("effect clear Tester")
    for command in ("holystrength", "divinefavor", "miracle", "lastrites", "last rites"):
        c.say(f"{command} Tester")
        c.told(f"/{command} refused at 25", "cannot receive this blessing")
    c.say("bless Tester")
    c.effect("Tester", "regeneration", 2, 30)
    c.say("purgatory Tester remove 90")
    c.told("never below 0", "has 0 purgatory points")
    c.say("purgatory Tester set -4")
    c.told("no negative points", "whole number")


@test
def weakness_on_respawn(c):
    c.points(49)
    c.die()
    c.check("none at 49", "weakness" not in c.r("data get entity Tester active_effects"))
    c.points(50)
    c.die()
    c.effect("Tester", "weakness", 1, 120)
    c.points(0)


@test
def church_grounds(c):
    inside = "execute positioned 100.5 -60 0.5 if entity @a[name=Tester,distance=..9]"
    c.r(f"execute in minecraft:overworld run {c.tp} Lithium68 100.5 -60 0.5")
    time.sleep(.5)
    c.say("church set 10")
    c.told("church marked", "10 blocks around you")
    c.points(74)
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 103.5 -60 0.5")
    c.expect("74 points may enter", inside)
    time.sleep(1)
    c.expect("and stay", inside)
    c.points(75)
    c.told("75 points: told why", "banished from the church", c.other)
    c.expect_not("and put outside", inside)
    c.expect("nearby, on the ground", "execute positioned 100.5 -60 0.5 if entity @a[name=Tester,distance=10..14]")
    c.points(60)
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 103.5 -60 0.5")
    time.sleep(1)
    c.expect("welcome again", inside)
    c.say("church clear")
    c.points(0)


@test
def purgatory(c):
    c.points(99)
    c.die()
    c.dim("Tester", "minecraft:overworld")
    c.points(100)
    c.dim("Tester", "minecraft:overworld")  # only upon death
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 20.5 -60 0.5")
    c.r("clear Tester")
    c.r("kill @e[tag=mobnet.grave]")
    c.r("give Tester diamond 3")
    c.die()
    c.dim("Tester", PURGATORY)
    c.effect("Tester", "weakness", 1, 120)
    c.told("told why", "stay in purgatory", c.other)
    c.expect("the grave is where they died", "execute positioned 20 -60 0 if entity @e[tag=mobnet.grave,distance=..4]")
    time.sleep(1)
    y = c.number("data get entity Tester Pos[1]")
    c.check("standing on the ground", 64 <= y <= 66, y)
    c.r(f"execute in minecraft:overworld run {c.tp} Tester 0.5 -60 0.5")
    time.sleep(1)
    c.dim("Tester", PURGATORY)  # cannot leave early
    c.r("damage Tester 100 minecraft:generic")
    time.sleep(.5)
    c.check("cannot be hurt there", c.number("data get entity Tester Health") == 20)
    rule = c.r(f"execute in {PURGATORY} run gamerule spawn_mobs")
    c.check("no mobs there", rule.endswith("false"), rule)
    c.say("purgatory Tester remove 1")
    c.dim("Tester", "minecraft:overworld")
    c.told("told they are free", "released from purgatory", c.other)
    c.points(0)
    c.r("kill @e[tag=mobnet.grave]")


@test
def indulgences(c):
    def count(item):
        c.r(f"execute store result score n t run minecraft:clear Lithium68 {item} 0")
        return int(c.r("scoreboard players get n t").split(" has ")[1].split()[0])
    c.r("scoreboard objectives add t dummy")
    c.r("clear Lithium68")
    c.points(90)
    c.say("indulgence Tester minor")
    c.told("not free", "costs 5 emeralds")
    for kind, item, price, left in (("minor", "emerald", 5, 85), ("greater", "diamond", 2, 70),
                                    ("plenary", "diamond", 10, 20), ("papal", "netherite_ingot", 2, 0)):
        c.r(f"give Lithium68 {item} {price - 1}")
        time.sleep(.2)
        c.say(f"indulgence Tester {kind}")
        c.told(f"{kind}: one short is refused", "costs ")
        c.check("nothing taken", count(item) == price - 1, count(item))
        c.r(f"give Lithium68 {item} 2")
        time.sleep(.2)
        c.say(f"indulgence Tester {kind}")
        c.told(f"{kind} leaves {left} points", f"has {left} purgatory points")
        c.check("exact price taken", count(item) == 1, count(item))
        c.r("clear Lithium68")
    c.r("give Lithium68 emerald 5")
    time.sleep(.2)
    c.say("indulgence Tester minor")
    c.told("no sale at 0 points", "has no purgatory points")
    c.points(300)
    c.r("give Lithium68 netherite_ingot 2")
    time.sleep(.2)
    c.die()
    c.dim("Tester", PURGATORY)
    c.say("indulgence Tester papal")
    c.dim("Tester", "minecraft:overworld")


@test
def points_are_remembered(c):
    c.points(33)
    c.other.close()
    time.sleep(1.5)
    c.other = Bot("Tester", port=PORT)
    time.sleep(1)
    c.say("purgatory Tester")
    c.told("points survive logging off", "has 33 purgatory points")
    c.points(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="")
    ap.add_argument("--plugins", default="", help="folder of other plugin jars to install too")
    a = ap.parse_args()
    others = sorted(Path(a.plugins).glob("*.jar")) if a.plugins else []
    srv = Server("paper", [ROOT / "dist/Priest.jar", *others]).start()
    failed = 0
    try:
        for command in ("forceload add -16 -32 128 32", "gamerule spawn_mobs false", "gamerule immediate_respawn false"):
            srv.rcon(command)
        bots = [Bot(n, port=PORT) for n in ("Lithium68", "Tester", ".Lithium68")]
        time.sleep(5)  # EssentialsX protects players who just joined
        other = bots[1]
        for fn in TESTS:
            if a.k not in fn.__name__:
                continue
            c = Priest(srv, bots[0], other)
            c.bedrock = bots[2]
            err = None
            try:
                fn(c)
            except Failed as e:
                err = str(e)
            other = c.other
            failed += bool(err)
            print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
        log = (srv.dir / "out.log").read_text(errors="replace")
        bad = [l for l in log.splitlines() if "Priest" in l and ("ERROR" in l or "WARN" in l) or "dev.mobnet" in l]
        print("plugin errors in the log:", bad[:5] or "none")
        failed += bool(bad)
    finally:
        srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
