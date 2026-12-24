"""End-to-end checks for the Bedrock menu, with real (bot) players on a real Paper server.

There is no Bedrock client to test with, so fake-floodgate/ stands in for Floodgate: it treats players whose name
starts with a dot as Bedrock players, and lets them read and answer the same form data a Bedrock client gets.

    python3 priest-plugin/build.py && python3 menu-plugin/build.py && python3 shop-plugin/build.py && python3 waystone-plugin/build.py && python3 feedback-plugin/build.py && python3 tests/test_menu.py [--plugins DIR]

DIR holds the Floodgate, EssentialsX and LuckPerms jars (tests/.cache/plugins unless you give another).
"""
import argparse
import hashlib
import json
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent / "menu-plugin")]
from build import build  # noqa: E402
from mcbot import Bot, wait_for  # noqa: E402
from run_tests import Ctx, Failed  # noqa: E402
from server import PORT, ROOT, Server  # noqa: E402

FAKE = ROOT / "tests/fake-floodgate"
HOME_AND_TP = ("home", "sethome", "delhome", "tpa", "tpahere", "tpaccept", "tpdeny")
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def fake_floodgate(plugins, jar):
    """The stand-in plugin, together with the real API and form code from Floodgate's own jar."""
    build(FAKE, [FAKE / "plugin.yml"], jar, plugins)
    real = next(iter(sorted(Path(plugins).glob("floodgate*.jar"))))
    with zipfile.ZipFile(real) as src, zipfile.ZipFile(jar, "a") as dst:
        for name in src.namelist():
            if name.startswith(("org/geysermc/cumulus/", "org/geysermc/event/", "org/geysermc/floodgate/api/", "org/geysermc/floodgate/shadow/")) and name.endswith(".class"):
                dst.writestr(name, src.read(name))


def luckperms_id(name):
    """LuckPerms does not take names that start with a dot."""
    return uuid.UUID(bytes=hashlib.md5(f"OfflinePlayer:{name}".encode()).digest(), version=3)


class Menu(Ctx):
    def say(self, command, bot):
        # the server kicks players who send more than about one command a second for long
        time.sleep(max(0, getattr(bot, "last_command", 0) + 1 - time.time()))
        bot.last_command = time.time()
        bot.messages.clear()
        bot.command(command)

    def told(self, what, text, bot):
        self.check(what, wait_for(lambda: any(text.encode() in m for m in list(bot.messages)), 4), bot.messages[-3:])

    def raw(self, bot):
        out = self.srv.rcon(f"floodgate:form {bot.name}").strip()
        return None if out == "none" else json.loads(out)

    def form(self, bot, title):
        got = wait_for(lambda: (f := self.raw(bot)) and f["title"] == title and f, 4)
        self.check(f"the {title} form is open", got, self.raw(bot))
        return got

    def open(self, bot):
        self.srv.rcon(f"floodgate:form {bot.name} close")  # an old unanswered menu would pass for the new one
        self.say("menu", bot)
        return self.form(bot, "Menu")

    def labels(self, form):
        return [b["text"].split("\n")[0] for b in form["buttons"]]

    def answer(self, bot, value):
        self.say("answer " + json.dumps(value), bot)

    def tap(self, bot, title, label):
        labels = self.labels(self.form(bot, title))
        self.check(f"{title} has {label}", label in labels, labels)
        self.answer(bot, labels.index(label))

    def closed(self, bot):
        time.sleep(.7)
        self.check("no form is open", self.raw(bot) is None, self.raw(bot))


@test
def java_players_are_told(c):
    c.say("menu", c.java)
    c.told("the menu is for Bedrock", "The menu is for Bedrock players", c.java)


@test
def a_regular_player_sees_only_their_commands(c):
    c.check("no buttons without permission", c.labels(c.open(c.dave)) == ["Shops", "Waystones", "Find my graves", "Report a bug or idea"], c.raw(c.dave))
    c.check("homes, teleport, graves", c.labels(c.open(c.steve)) == ["Homes", "Teleport", "Shops", "Waystones", "Find my graves", "Report a bug or idea"], c.raw(c.steve))


@test
def one_home(c):
    """Without essentials.sethome.multiple there is one home, and replacing it is asked about."""
    c.r("tp .Steve 5 -60 5")
    for again in (False, True):
        c.open(c.steve)
        c.tap(c.steve, "Menu", "Homes")
        c.tap(c.steve, "Homes", "Set a home here")
        if again:
            c.form(c.steve, "Are you sure?")
        else:
            c.told("home set", "ome set", c.steve)


@test
def many_homes(c):
    c.r("lp group mobile permission set essentials.sethome.multiple")
    time.sleep(1)
    c.r("tp .Steve 5 -60 5")
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Homes")
    c.tap(c.steve, "Homes", "Set a home here")
    c.form(c.steve, "Set a home here")
    c.answer(c.steve, [" My Base\n"])
    time.sleep(1)
    c.r("tp .Steve 40 -60 40")
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Homes")
    c.tap(c.steve, "Homes", "my_base")
    c.expect("went home", "execute positioned 5 -60 5 if entity @a[name=.Steve,distance=..3]", 6)
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Homes")
    c.tap(c.steve, "Homes", "Set a home here")
    c.form(c.steve, "Set a home here")
    c.answer(c.steve, ["my base"])
    c.form(c.steve, "Are you sure?")
    c.answer(c.steve, False)
    c.closed(c.steve)
    for sure in (False, True):
        c.open(c.steve)
        c.tap(c.steve, "Menu", "Homes")
        c.tap(c.steve, "Homes", "Delete a home")
        c.tap(c.steve, "Delete a home", "my_base")
        c.form(c.steve, "Are you sure?")
        c.answer(c.steve, sure)
        time.sleep(.7)
        c.open(c.steve)
        c.tap(c.steve, "Menu", "Homes")
        c.check(f"deleted: {sure}", ("my_base" in c.labels(c.form(c.steve, "Homes"))) != sure)


@test
def teleport_requests(c):
    c.r("tp .Dave 60 -60 60")
    c.r("tp .Steve 5 -60 5")
    c.r(f"lp user {luckperms_id('.Dave')} parent set mobile")
    time.sleep(1)
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Teleport")
    c.tap(c.steve, "Teleport", "Go to a player")
    c.tap(c.steve, "Go to a player", ".Dave")
    time.sleep(1)
    c.open(c.dave)
    c.tap(c.dave, "Menu", ".Steve wants to teleport to you")
    c.tap(c.dave, "Teleport request", "Accept")
    c.expect("teleported", "execute positioned 60 -60 60 if entity @a[name=.Steve,distance=..3]", 8)
    c.check("the request is gone", ".Steve wants to teleport to you" not in c.labels(c.open(c.dave)))


@test
def graves(c):
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Find my graves")
    c.told("graves are listed", "You have no graves", c.steve)


@test
def shops(c):
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Shops")
    c.tap(c.steve, "Shops", "How shops work")
    c.form(c.steve, "How shops work")


@test
def waystones(c):
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Waystones")
    c.check("the list of waystones", "no waystones yet" in c.form(c.steve, "Waystones")["content"])


@test
def reports(c):
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Report a bug or idea")
    c.form(c.steve, "Tell us")
    c.open(c.op)
    c.tap(c.op, "Menu", "Operator")
    c.tap(c.op, "Operator", "Reports from players")
    c.check("the list of reports", "no open reports" in c.form(c.op, "Reports")["content"])


@test
def the_priest(c):
    c.check("Priest shown, Operator not", "Priest" in (seen := c.labels(c.open(c.priest))) and "Operator" not in seen, seen)
    c.tap(c.priest, "Menu", "Priest")
    c.tap(c.priest, "Priest", "Bless")
    c.tap(c.priest, "Bless", ".Steve")
    c.expect("blessed", 'execute as .Steve if data entity @s active_effects[{id:"minecraft:regeneration"}]', 4)
    c.open(c.priest)
    c.tap(c.priest, "Menu", "Priest")
    c.tap(c.priest, "Priest", "Purgatory points")
    names = c.form(c.priest, "Purgatory points")["content"][0]["options"]
    c.answer(c.priest, [names.index(".Steve"), 3, "12"])
    c.told("points set", "has 12 purgatory points", c.priest)
    c.open(c.priest)
    c.tap(c.priest, "Menu", "Priest")
    c.tap(c.priest, "Priest", "Church grounds")
    c.tap(c.priest, "Church grounds", "Mark them around me")
    c.form(c.priest, "Church grounds")
    c.answer(c.priest, [15.0])
    c.told("church marked", "now 15 blocks around you", c.priest)


@test
def operators(c):
    c.check("Operator and All commands", {"Operator", "All commands"} <= set(seen := c.labels(c.open(c.op))) and "Priest" not in seen, seen)
    c.r("give .Steve minecraft:dirt 5")
    for sure in (False, True):
        c.open(c.op)
        c.tap(c.op, "Menu", "Operator")
        c.tap(c.op, "Operator", "Clear a player's inventory")
        c.tap(c.op, "Clear inventory", ".Steve")
        c.form(c.op, "Are you sure?")
        c.answer(c.op, sure)
        time.sleep(1)
        has = "passed" in c.r("execute if items entity .Steve container.* minecraft:dirt").lower()
        c.check(f"cleared: {sure}", has != sure)
    c.open(c.op)
    c.tap(c.op, "Menu", "All commands")
    c.form(c.op, "All commands")
    c.answer(c.op, ["/bless"])
    time.sleep(1)
    c.check("priest commands are not listed", "/bless" not in c.labels(c.form(c.op, "All commands")), c.raw(c.op))
    c.tap(c.op, "All commands", "Search again")
    time.sleep(.5)
    c.answer(c.op, ["effect"])
    time.sleep(1)
    c.tap(c.op, "All commands", "/effect")
    c.form(c.op, "/effect")
    c.answer(c.op, [None, "give .Dave minecraft:luck 60"])
    c.expect("the command ran", 'execute as .Dave if data entity @s active_effects[{id:"minecraft:luck"}]', 4)
    c.open(c.op)
    c.tap(c.op, "Menu", "All commands")
    time.sleep(.5)
    c.answer(c.op, [""])
    time.sleep(1)
    form = c.form(c.op, "All commands")
    c.check("the long list is cut", len(form["buttons"]) == 61 and "Search to narrow" in form["content"], form["content"])


@test
def the_book(c):
    c.r("clear .Dave")
    c.say("menu item", c.dave)
    time.sleep(1)
    c.say("menu item", c.dave)
    c.told("only one", "You already have a Menu book", c.dave)
    c.dave.hold(0)
    time.sleep(.3)
    for _ in range(2):  # it is not used up
        c.dave.use_item()
        c.tap(c.dave, "Menu", "Find my graves")
        time.sleep(.5)


@test
def losing_permission_with_the_menu_open(c):
    c.say("delhome home", c.steve)  # left by one_home: with a home set, the menu asks before replacing it
    c.open(c.steve)
    c.tap(c.steve, "Menu", "Homes")
    c.form(c.steve, "Homes")
    c.r(f"lp user {luckperms_id('.Steve')} parent set default")
    time.sleep(1)
    c.tap(c.steve, "Homes", "Set a home here")
    c.told("the command refuses", "do not have access", c.steve)


@test
def banning(c):
    c.open(c.op)
    c.tap(c.op, "Menu", "Operator")
    c.tap(c.op, "Operator", "Ban a player")
    names = c.form(c.op, "Ban")["content"][0]["options"]
    c.answer(c.op, [names.index("Javan"), "being\nrude"])
    c.form(c.op, "Are you sure?")
    c.check("not banned yet", c.java.closed is None)
    c.answer(c.op, True)
    c.check("banned", wait_for(lambda: "Javan" in c.r("banlist"), 4), c.r("banlist"))
    c.check("with the reason", "being rude" in c.r("banlist"), c.r("banlist"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of Floodgate, EssentialsX and LuckPerms jars")
    a = ap.parse_args()
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "FakeFloodgate.jar"
        fake_floodgate(a.plugins, fake)
        others = [p for n in ("EssentialsX", "LuckPerms") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1]]
        srv = Server("paper", [fake, ROOT / "dist/Priest.jar", ROOT / "dist/BedrockMenu.jar", ROOT / "dist/Shop.jar", ROOT / "dist/Waystones.jar", ROOT / "dist/Feedback.jar", *others])
        try:
            srv.start()
            for command in ("forceload add -16 -16 80 80", "gamerule spawn_mobs false", "op .Boss", "lp creategroup mobile",
                            *(f"lp group mobile permission set essentials.{n}" for n in HOME_AND_TP)):
                srv.rcon("luckperms:" + command if command.startswith("lp") else command)
                time.sleep(.6 if command.startswith("lp") else 0)  # LuckPerms works in the background, one command at a time
            bots = {n: Bot(b, port=PORT) for n, b in
                    dict(java="Javan", steve=".Steve", dave=".Dave", priest=".Lithium68", op=".Boss").items()}
            time.sleep(5)  # EssentialsX protects players who just joined
            srv.rcon(f"luckperms:lp user {luckperms_id('.Steve')} parent set mobile")
            time.sleep(1)
            for fn in TESTS:
                if not any(k in fn.__name__ for k in a.k.split(",")):
                    continue
                c = Menu(srv, bots["steve"], bots["dave"])
                vars(c).update(bots)
                c.r = lambda cmd: srv.rcon("luckperms:" + cmd if cmd.startswith("lp ") else cmd)
                err = None
                try:
                    fn(c)
                except Failed as e:
                    err = str(e)
                failed += bool(err)
                print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
            log = (srv.dir / "out.log").read_text(errors="replace")
            bad = [l for l in log.splitlines() if ("BedrockMenu" in l or "floodgate" in l) and ("ERROR" in l or "WARN" in l) or "dev.mobnet" in l]
            print("plugin errors in the log:", bad[:5] or "none")
            failed += bool(bad)
        finally:
            srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
