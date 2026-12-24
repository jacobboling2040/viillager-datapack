"""End-to-end checks for the shop plugin, with real (bot) players on a real Paper server.

fake-floodgate/ stands in for Floodgate (see test_menu.py): players whose name starts with a dot are Bedrock players.

    python3 shop-plugin/build.py && python3 tests/test_shop.py [-k name] [--plugins DIR]

DIR holds the Floodgate, EssentialsX and LuckPerms jars, and GriefPrevention if you use it (tests/.cache/plugins unless you give another).
"""
import argparse
import json
import re
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import Bot, varint, wait_for  # noqa: E402
from run_tests import EYE, Ctx, Failed, look_rotation  # noqa: E402
from server import PORT, ROOT, Rcon, Server, server_jar  # noqa: E402
from test_menu import fake_floodgate  # noqa: E402

CONTAINER_CLICK = 18
GOODS, BUY = 11, 15  # slots of the shop screen
Y = -60
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class ShopCtx(Ctx):
    def say(self, command, bot):
        # the server kicks players who send more than about one command a second for long
        time.sleep(max(0, getattr(bot, "last_command", 0) + 1 - time.time()))
        bot.last_command = time.time()
        bot.messages.clear()
        bot.command(command)

    def told(self, what, text, bot):
        self.check(what, wait_for(lambda: any(text.encode() in m for m in list(bot.messages)), 5), bot.messages[-3:])

    def stand(self, bot, x, z=0):
        """In front of the chest at x z, looking at it."""
        bot.close_screen()
        yaw, pitch = look_rotation((x + .5, Y + EYE, z - 1.5), (x + .5, Y + .5, z + .5))
        self.r(f"{self.tp} {bot.name} {x + .5} {Y} {z - 1.5} {yaw} {pitch}")
        time.sleep(.4)

    def chest(self, x, z=0, block="chest"):
        self.r(f"setblock {x} {Y} {z} air")
        self.r(f"setblock {x} {Y} {z} minecraft:{block}")

    def hold(self, bot, item):
        self.r(f"item replace entity {bot.name} weapon.mainhand with {item}")
        time.sleep(.2)

    def make(self, x, item="oak_log", terms="16 5 diamond", bot=None, stock=None):
        """A stocked shop of the seller's at x."""
        bot = bot or self.seller
        self.chest(x)
        self.stand(bot, x)
        self.hold(bot, item)
        self.say("shop create " + terms, bot)
        self.told("the shop is made", "Your shop is ready", bot)
        for i, n in enumerate(stock or ()):
            self.r(f"item replace block {x} {Y} 0 container.{i} with {item} {n}")

    def count(self, bot, item):
        m = re.search(r"Found (\d+)", self.r(f"clear {bot.name} {item} 0"))
        return int(m.group(1)) if m else 0

    def in_chest(self, x, item):
        """How many of an item are in the chest."""
        m = re.search(r"count: (\d+)", self.r(f"execute if items block {x} {Y} 0 container.* {item}"), re.I)
        return int(m.group(1)) if m else 0

    def click_chest(self, bot, x):
        bot.screen = None
        bot.place(x, Y, 0, "north")

    def open(self, bot, x):
        self.stand(bot, x)
        self.click_chest(bot, x)
        self.check("the shop screen opens", wait_for(lambda: bot.screen, 3))

    def click(self, bot, slot, button=0, mode=0):
        bot._send(CONTAINER_CLICK, varint(bot.screen) + varint(0) + struct.pack(">hb", slot, button) + varint(mode) + varint(0) + b"\0")
        time.sleep(.3)

    def label(self, x):
        """The price and the stock on the label (`data get` cuts off the whole text)."""
        return " ".join(self.r(f"data get entity @e[type=text_display,x={x},y={Y},z=0,dx=0,dy=3,dz=0,limit=1] text.extra[{i}]") for i in ("2].extra[0", 5))

    # Bedrock forms
    def raw(self, bot):
        out = self.srv.rcon(f"floodgate:form {bot.name}").strip()
        return None if out == "none" else json.loads(out)

    def form(self, bot, title):
        got = wait_for(lambda: (f := self.raw(bot)) and f["title"] == title and f, 4)
        self.check(f"the {title} form is open", got, self.raw(bot))
        return got

    def answer(self, bot, value):
        self.say("answer " + json.dumps(value), bot)

    def tap(self, bot, title, label):
        names = lambda: [b["text"].split("\n")[0].strip() for b in self.form(bot, title)["buttons"]]
        self.check(f"{title} has {label}", wait_for(lambda: label in names(), 4), names())  # the menu and the list share a title
        labels = names()
        self.answer(bot, labels.index(label))


@test
def make_a_shop(c):
    c.chest(2)
    c.stand(c.seller, 2)
    c.r("clear Seller")
    c.say("shop create 16 5 diamond", c.seller)
    c.told("needs an item", "Hold the item you want to sell", c.seller)
    c.hold(c.seller, "oak_log 3")
    for args, problem in (("0 5", "whole numbers"), ("16 many", "whole numbers"), ("1 99999", "whole numbers"),
                          ("1 5 moonstone", "no item called"), ("1 5 oak_log", "same item")):
        c.say(f"shop create {args}", c.seller)
        c.told(f"{args} is refused", problem, c.seller)
    c.r(f"item replace block 2 {Y} 0 container.4 with dirt 1")
    c.say("shop create 16 5 diamond", c.seller)
    c.told("a chest in use is refused", "Empty the chest first", c.seller)
    c.chest(2)
    c.r(f"setblock 2 {Y} 0 minecraft:chest[type=left,facing=north]")
    c.say("shop create 16 5 diamond", c.seller)
    c.told("a double chest is refused", "single chest", c.seller)
    c.r(f"setblock 2 {Y} 0 minecraft:stone")
    c.say("shop create 16 5 diamond", c.seller)
    c.told("a stone is refused", "Look at a chest", c.seller)
    c.make(2, "oak_log 3")
    c.check("creating takes nothing", c.count(c.seller, "oak_log") == 3, c.count(c.seller, "oak_log"))
    c.check("the label says sold out", wait_for(lambda: "Sold out" in c.label(2), 3), c.label(2))
    c.expect("the item floats above", f"execute if entity @e[type=item,x=2,y={Y},z=0,dx=0,dy=2,dz=0]")
    c.expect_not("and nobody can pick it up", f"execute unless entity @e[type=item,x=2,y={Y},z=0,dx=0,dy=2,dz=0]", 1)
    # the owner's right-click opens the real chest, and closing it updates the label
    c.open(c.seller, 2)
    c.r(f"item replace block 2 {Y} 0 container.0 with oak_log 48")
    c.seller.close_screen()
    c.check("the label shows the stock", wait_for(lambda: "48 left" in c.label(2), 3), c.label(2))
    c.stand(c.buyer, 2)
    c.hold(c.buyer, "dirt")
    c.say("shop create 1 1", c.buyer)
    c.told("someone else can't take it over", "belongs to Seller", c.buyer)
    c.r("clear Buyer")


@test
def buy(c):
    c.make(6, stock=(20, 20))
    c.r("clear Buyer")
    c.r('give Buyer diamond[custom_name="fake"] 64')
    c.r("give Buyer diamond 12")
    c.open(c.buyer, 6)
    c.click(c.buyer, BUY)
    c.told("the buyer is told", "You bought", c.buyer)
    c.told("the seller is told", "Buyer bought", c.seller)
    c.check("got 16 logs", c.count(c.buyer, "oak_log") == 16, c.count(c.buyer, "oak_log"))
    c.check("paid 5 plain diamonds", c.count(c.buyer, "diamond[!custom_name]") == 7, c.count(c.buyer, "diamond"))
    c.check("payment is in the chest", c.in_chest(6, "diamond") == 5, c.r(f"data get block 6 {Y} 0 Items"))
    c.check("24 logs left", c.in_chest(6, "oak_log") == 24, c.r(f"data get block 6 {Y} 0 Items"))
    c.click(c.buyer, BUY)
    c.click(c.buyer, BUY)
    c.told("sold out", "Sold out", c.buyer)
    c.r(f"item replace block 6 {Y} 0 container.20 with oak_log 64")
    c.click(c.buyer, BUY)
    c.told("needs the money", "You need 5", c.buyer)
    c.check("32 logs, 2 diamonds", (c.count(c.buyer, "oak_log"), c.count(c.buyer, "diamond[!custom_name]")) == (32, 2))


@test
def a_sale_that_does_not_fit_changes_nothing(c):
    c.make(10, stock=(64,))
    c.r("clear Buyer")
    c.r("give Buyer diamond 64")
    for i in range(1, 36):
        c.r(f"item replace entity Buyer container.{i} with dirt 64")
    c.open(c.buyer, 10)
    c.click(c.buyer, BUY)
    c.told("no room", "enough room", c.buyer)
    c.check("nothing moved", (c.count(c.buyer, "diamond"), c.in_chest(10, "oak_log"), c.in_chest(10, "diamond")) == (64, 64, 0))
    c.r("clear Buyer dirt")
    for i in range(1, 27):
        c.r(f"item replace block 10 {Y} 0 container.{i} with dirt 64")
    c.click(c.buyer, BUY)
    c.told("a full chest", "chest is full", c.buyer)
    c.check("nothing moved", (c.count(c.buyer, "diamond"), c.count(c.buyer, "oak_log"), c.in_chest(10, "oak_log")) == (64, 0, 64))


@test
def the_screen_gives_nothing_away(c):
    c.make(14, stock=(64,))
    c.r("clear Buyer")
    c.r("give Buyer dirt 5")
    c.open(c.buyer, 14)
    for slot, button, mode in ((GOODS, 0, 0), (GOODS, 0, 1), (GOODS, 3, 2), (GOODS, 0, 4), (GOODS, 0, 6), (BUY, 0, 1), (54, 0, 1), (54, 0, 0)):
        c.click(c.buyer, slot, button, mode)
    c.buyer.close_screen()
    time.sleep(.5)
    c.check("no logs", c.count(c.buyer, "oak_log") == 0, c.count(c.buyer, "oak_log"))
    c.check("no button", c.count(c.buyer, "lime_concrete") == 0)
    c.check("own items kept", c.count(c.buyer, "dirt") == 5, c.count(c.buyer, "dirt"))


@test
def the_price_changes_while_someone_looks(c):
    c.make(18, stock=(64,))
    c.r("clear Buyer")
    c.r("give Buyer diamond 64")
    c.open(c.buyer, 18)
    c.stand(c.seller, 18)
    c.hold(c.seller, "oak_log")
    c.say("shop create 16 50 diamond", c.seller)
    c.told("changed", "Your shop is ready", c.seller)
    c.click(c.buyer, BUY)
    c.told("the old price is refused", "just changed", c.buyer)
    c.check("nothing paid", c.count(c.buyer, "diamond") == 64)
    c.click(c.buyer, BUY)
    c.told("the new price works", "You bought", c.buyer)
    c.check("50 paid", c.count(c.buyer, "diamond") == 14, c.count(c.buyer, "diamond"))


@test
def protected(c):
    c.make(22, stock=(64,))
    here = f"execute if block 22 {Y} 0 chest"
    c.stand(c.buyer, 22)
    c.r("gamemode creative Buyer")
    time.sleep(.3)
    c.buyer.seq += 1
    c.buyer._send(41, varint(0) + struct.pack(">q", (22 & 0x3FFFFFF) << 38 | (Y & 0xFFF)) + b"\2" + varint(c.buyer.seq))
    c.told("can't break it", "belongs to Seller", c.buyer)
    c.check("still there", c.passes(here))
    c.hold(c.buyer, "stone")
    c.r(f"{c.tp} Buyer 22.5 {Y} -1.5 0 20")
    c.buyer.sneak(True)
    time.sleep(.2)
    c.buyer.place(22, Y, 0, "up")
    c.told("can't build on top", "on top of", c.buyer)
    # a chest beside it, in both orientations, does not join it
    for x, z in ((21, 0), (23, 0)):
        c.buyer.sneak(False)
        c.hold(c.buyer, "chest")
        c.buyer.messages.clear()
        c.buyer.place(x, Y - 1, z, "up")
        c.told("a chest that would join is refused", "join a shop", c.buyer)
        c.check("the shop stays single", c.passes(f"execute if block 22 {Y} 0 chest[type=single]"), c.r(f"data get block 22 {Y} 0"))
        c.check(f"no double beside it at {x}", not c.passes(f"execute if block {x} {Y} {z} chest[type=left]")
                and not c.passes(f"execute if block {x} {Y} {z} chest[type=right]"))
        c.r(f"setblock {x} {Y} {z} air")
    c.r("gamemode survival Buyer")
    c.r(f"{c.tp} Buyer 22.5 {Y} -12")
    c.r(f"{c.tp} Seller 22.5 {Y} -12")
    c.r(f"setblock 24 {Y} 0 dirt")
    c.r(f"summon tnt 23.5 {Y} 0.5 {{fuse:1}}")
    if "GriefPrevention" in c.srv.rcon("bukkit:plugins"):  # which lets no blast break blocks
        time.sleep(2)
    else:
        c.expect("the blast breaks other blocks", f"execute if block 24 {Y} 0 air", 4)
    c.check("but not the shop", c.passes(here))
    c.check("nor its goods", c.in_chest(22, "oak_log") == 64)
    c.r(f"setblock 22 {Y - 1} 0 hopper")
    c.r(f"setblock 22 {Y + 1} 0 hopper")
    c.r(f"item replace block 22 {Y + 1} 0 container.0 with dirt 5")
    time.sleep(2)
    c.check("hoppers take and add nothing", (c.in_chest(22, "oak_log"), c.in_chest(22, "dirt")) == (64, 0), c.r(f"data get block 22 {Y} 0 Items"))
    c.r(f"setblock 22 {Y - 1} 0 grass_block")
    c.r(f"setblock 22 {Y + 1} 0 air")
    c.stand(c.buyer, 22)
    c.say("shop remove", c.buyer)
    c.told("others can't remove it", "belongs to Seller", c.buyer)
    c.r("op Buyer")
    c.say("shop remove", c.buyer)
    c.told("an operator can", "The shop is closed", c.buyer)
    c.r("deop Buyer")
    c.expect("the floating things are gone", f"execute unless entity @e[type=text_display,x=22,y={Y},z=0,dx=0,dy=3,dz=0]")


@test
def the_owner_breaks_it(c):
    c.make(26)
    c.r("gamemode creative Seller")
    time.sleep(.3)
    c.seller.seq += 1
    c.seller._send(41, varint(0) + struct.pack(">q", (26 & 0x3FFFFFF) << 38 | (Y & 0xFFF)) + b"\2" + varint(c.seller.seq))
    c.told("closed", "The shop is closed", c.seller)
    c.expect("the chest is gone", f"execute if block 26 {Y} 0 air")
    c.expect("so is the label", f"execute unless entity @e[type=text_display,x=26,y={Y},z=0,dx=0,dy=3,dz=0]")
    c.r("gamemode survival Seller")


@test
def not_on_a_ship(c):
    c.chest(30)
    c.r(f'summon happy_ghast 36.5 {Y + 3} 0.5 {{NoAI:1b,Tags:["t_ghast"]}}')
    c.r("scoreboard players set @e[tag=t_ghast] mobnet.ship 950")
    for k, v in zip(("ox", "oy", "oz"), (36, Y + 3, 0)):
        c.r(f"scoreboard players set @e[tag=t_ghast] mobnet.{k} {v}")
    c.r("data modify storage mobnet:ships list append value {id:950,cells:[{x:-6,y:-3,z:0}]}")
    c.r("tag @e[tag=t_ghast] add mobnet.ship")
    c.stand(c.seller, 30)
    c.hold(c.seller, "oak_log")
    c.say("shop create 1 1", c.seller)
    c.told("a ship's chest is refused", "flying ship", c.seller)
    c.r("data modify storage mobnet:ships list[{id:950}].cells set value [{x:-6,y:-2,z:0}]")
    c.say("shop create 1 1", c.seller)
    c.told("a chest beside a ship is fine", "Your shop is ready", c.seller)
    c.r("kill @e[tag=t_ghast]")


@test
def special_items(c):
    sword = 'diamond_sword[enchantments={"minecraft:sharpness":5},damage=100,custom_name="Biter",custom_data={mobnet:{x:1}}]'
    c.make(34, sword, "1 3", stock=(1,))
    c.r(f"item replace block 34 {Y} 0 container.5 with diamond_sword 1")  # an ordinary one is not for sale
    c.r("clear Buyer")
    c.r("give Buyer emerald 6")
    c.open(c.buyer, 34)
    c.click(c.buyer, BUY)
    c.told("bought", "You bought", c.buyer)
    c.check("exactly that sword", c.count(c.buyer, 'diamond_sword[enchantments={"minecraft:sharpness":5},damage=100,custom_data={mobnet:{x:1}}]') == 1)
    c.click(c.buyer, BUY)
    c.told("the ordinary one is not sold", "Sold out", c.buyer)


@test
def shop_list(c):
    c.make(50, 'stick[custom_name="Magic Wand"]', "1 3", stock=(1,))
    c.say("shop list wand", c.buyer)
    c.told("found by name", "50 -60 0", c.buyer)
    c.say("shop list bedrock", c.buyer)
    c.told("nothing found", "No shop sells", c.buyer)
    c.say("shop list", c.buyer)
    c.told("everything", "page 1 of", c.buyer)
    c.say("shop create 5", c.buyer)
    c.told("help for a mistyped command", "/shop create", c.buyer)


@test
def guide(c):
    def shows(what, command, *texts):
        c.buyer.dialog = None
        c.say(command, c.buyer)
        c.check(what, wait_for(lambda: c.buyer.dialog, 4) and all(t.encode() in c.buyer.dialog for t in texts), c.buyer.dialog)
    shows("the contents", "shop", "How shops work", "Buying", "Making a shop", "Rules and problems", "/shop help 5", "Done")
    shows("the same from help", "shop help", "How shops work")
    shows("a page", "shop help 2", "/shop create 16 5 diamond", "Next: Looking after your shop", "All topics")
    shows("the last page", "shop help 5", "land claim", "All topics")
    c.check("nothing after the last page", b"Next:" not in c.buyer.dialog)
    for odd in ("9", "0", "bread"):
        shows(f"the contents for {odd}", f"shop help {odd}", "How shops work")


@test
def told_of_the_guide_on_joining(c):
    """sales_while_away_and_a_restart checks that it happens only once."""
    new = Bot("Newbie", port=PORT)
    c.told("told", "/shop help", new)
    new.close()


@test
def bedrock_guide(c):
    c.say("shop", c.bed)
    c.tap(c.bed, "Shops", "How shops work")
    c.tap(c.bed, "How shops work", "Making a shop")
    c.check("the steps are Bedrock's", "choose Make a shop" in (text := c.form(c.bed, "Making a shop")["content"]) and "`" not in text, text)
    c.tap(c.bed, "Making a shop", "Next: Looking after your shop")
    c.tap(c.bed, "Looking after your shop", "All topics")
    c.tap(c.bed, "How shops work", "Done")
    c.check("the form closes", wait_for(lambda: c.raw(c.bed) is None, 4), c.raw(c.bed))
    c.say("shop help 5", c.bed)
    c.check("no next on the last page", [b["text"] for b in c.form(c.bed, "Rules and problems")["buttons"]] == ["All topics", "Done"])
    c.tap(c.bed, "Rules and problems", "Done")


@test
def bedrock_buyer(c):
    c.make(38, 'diamond_sword[enchantments={"minecraft:sharpness":5},damage=100]', "1 5 diamond", stock=(1, 1))
    c.r("clear .Bed")
    c.r("give .Bed diamond 7")
    c.stand(c.bed, 38)
    c.click_chest(c.bed, 38)
    form = c.form(c.bed, "Seller's shop")
    for text in ("1 × Diamond Sword for 5 × Diamond", "Sharpness 5", "Durability: 1461 of 1561", "2 left", "You have 7 × Diamond"):
        c.check(f"it says {text}", text in form["content"], form["content"])
    c.check("no chest screen", c.bed.screen is None)
    c.tap(c.bed, "Seller's shop", "Buy")
    c.check("bought", wait_for(lambda: c.count(c.bed, "diamond_sword") == 1, 3))
    c.check("paid", c.count(c.bed, "diamond") == 2, c.count(c.bed, "diamond"))
    c.check("the form says so", wait_for(lambda: "You bought" in (c.raw(c.bed) or {}).get("content", ""), 3), c.raw(c.bed))
    c.tap(c.bed, "Seller's shop", "Buy")
    c.check("too poor", wait_for(lambda: "You need 5 × Diamond" in (c.raw(c.bed) or {}).get("content", ""), 3), c.raw(c.bed))


@test
def bedrock_seller(c):
    c.r("clear .Bed")
    c.chest(42)
    c.stand(c.bed, 42)
    c.say("shop", c.bed)
    c.tap(c.bed, "Shops", "Make a shop")
    c.check("told to hold something", "hold the item" in c.form(c.bed, "Make a shop")["content"])
    c.hold(c.bed, "bread 8")
    c.say("shop", c.bed)
    c.tap(c.bed, "Shops", "Make a shop")
    form = c.form(c.bed, "Make a shop")
    c.check("starts with the amount held", form["content"][1]["default"] == "8", form)
    c.answer(c.bed, [None, "8", "lots", 1, ""])
    c.check("a mistake is explained and kept", wait_for(lambda: (f := c.raw(c.bed)) and "whole numbers" in f["content"][0]["text"]
            and f["content"][2]["default"] == "lots" and f["content"][3]["default"] == 1, 4), c.raw(c.bed))
    c.answer(c.bed, [None, "8", "2", 5, "Copper Ingot"])
    c.told("made", "Your shop is ready", c.bed)
    c.check("the label is right", wait_for(lambda: "Sold out" in c.label(42), 3) and "copper_ingot" in c.label(42), c.label(42))
    c.click_chest(c.bed, 42)
    c.tap(c.bed, "Your shop", "Open the chest")
    c.check("the real chest opens", wait_for(lambda: c.bed.screen, 3))
    c.r(f"item replace block 42 {Y} 0 container.0 with bread 32")
    c.bed.close_screen()
    c.check("the stock is counted", wait_for(lambda: "32 left" in c.label(42), 3), c.label(42))
    c.hold(c.bed, "cake")
    c.click_chest(c.bed, 42)
    c.tap(c.bed, "Your shop", "Change the item or price")
    form = c.form(c.bed, "Change your shop")
    c.check("filled in", form["content"][4]["default"] == "copper_ingot" and "Cake" in form["content"][5]["text"], form)
    c.answer(c.bed, [None, "4", "1", 0, "", False])
    c.check("changed, still bread", wait_for(lambda: "4 × Bread for 1 × Emerald" in str((c.raw(c.bed) or {}).get("content")), 4), c.raw(c.bed))
    c.say("shop", c.bed)
    c.tap(c.bed, "Shops", "The shop I'm looking at")
    c.form(c.bed, "Your shop")
    c.r(f"{c.tp} .Bed 42.5 {Y} -1.5 0 -60")
    time.sleep(.4)
    c.say("shop", c.bed)
    c.tap(c.bed, "Shops", "My shops")
    c.tap(c.bed, "Shops", "4 × Bread for 1 × Emerald")
    c.check("says where", "42 -60 0" in c.form(c.bed, ".Bed's shop")["content"])
    c.tap(c.bed, ".Bed's shop", "Done")
    # the server runs commands after clicks, so a late "Done" would answer the form the click opens
    c.check("the form closes", wait_for(lambda: c.raw(c.bed) is None, 4), c.raw(c.bed))
    c.click_chest(c.bed, 42)
    c.tap(c.bed, "Your shop", "Close this shop")
    c.tap(c.bed, "Close shop", "No")
    c.tap(c.bed, "Your shop", "Close this shop")
    c.tap(c.bed, "Close shop", "Yes, close the shop")
    c.told("closed", "The shop is closed", c.bed)
    c.check("the goods stay", c.in_chest(42, "bread") == 32)


@test
def sales_while_away_and_a_restart(c):
    c.make(46, stock=(64,))
    c.seller.close()
    time.sleep(1.5)
    c.r("clear Buyer")
    c.r("give Buyer diamond 10")
    c.open(c.buyer, 46)
    c.click(c.buyer, BUY)
    c.click(c.buyer, BUY)
    c.check("two sales", c.count(c.buyer, "oak_log") == 32, c.count(c.buyer, "oak_log"))
    c.restart()
    c.r = c.srv.rcon
    c.buyer = Bot("Buyer", port=PORT)
    c.bed = Bot(".Bed", port=PORT)
    time.sleep(3)
    c.check("the label is back, once", wait_for(lambda: "32 left" in c.label(46), 5), c.label(46))
    n = c.r(f"execute if entity @e[type=item,x=46,y={Y},z=0,dx=0,dy=2,dz=0]")
    c.check("one floating item", n.endswith("Count: 1") or n.endswith("count: 1"), n)
    c.seller = Bot("Seller", port=PORT)
    c.told("told what sold", "While you were away", c.seller)
    c.told("how much", "32 ×", c.seller)
    c.r("give Buyer diamond 5")
    c.open(c.buyer, 46)
    c.click(c.buyer, BUY)
    c.told("it still sells", "You bought", c.buyer)
    c.check("not told of the guide again", not any(b"/shop help" in m for m in c.buyer.messages), c.buyer.messages)


@test
def grief_prevention(c):
    """Shops inside a claim: open to every buyer, but only players trusted there can make one."""
    if "GriefPrevention" not in c.srv.rcon("bukkit:plugins"):
        print("  (GriefPrevention is not installed: --plugins has no jar)")
        return
    x = 54
    c.chest(x)
    c.stand(c.seller, x)
    c.srv.rcon("griefprevention:adjustbonusclaimblocks Seller 1000")
    c.hold(c.seller, "golden_shovel")
    c.say("claim 5", c.seller)
    c.told("the land is claimed", "laim", c.seller)
    c.check("by the seller", wait_for(lambda: list((c.srv.dir / "plugins/GriefPreventionData/ClaimData").glob("[0-9]*.yml")), 5), c.seller.messages)
    c.hold(c.buyer, "oak_log")
    c.stand(c.buyer, x)
    c.say("shop create 1 1", c.buyer)
    c.told("no shop in someone else's claim", "You can't make a shop here", c.buyer)
    c.make(x, stock=(64,))
    c.r("clear Buyer")
    c.r("give Buyer diamond 5")
    c.buyer.messages.clear()
    c.open(c.buyer, x)
    # GriefPrevention also says when a new player's protection from fights ends
    complaints = [m for m in c.buyer.messages if b"Now you can fight" not in m]
    c.check("no complaint about permission", not complaints, complaints)
    c.click(c.buyer, BUY)
    c.told("a stranger can buy", "You bought", c.buyer)
    c.make(x + 1, stock=(64,))
    c.r("clear .Bed")
    c.stand(c.bed, x + 1)
    c.click_chest(c.bed, x + 1)
    c.form(c.bed, "Seller's shop")


def restart(srv):
    srv.stop()
    log = srv.dir / "out.log"
    log.rename(srv.dir / "out-1.log")
    srv.log = open(log, "w")
    srv.proc = subprocess.Popen(["java", "-Xmx2G", "-jar", str(server_jar("paper")), "nogui"], cwd=srv.dir,
                                stdin=subprocess.PIPE, stdout=srv.log, stderr=subprocess.STDOUT)
    if not wait_for(lambda: "! For help" in log.read_text(errors="replace"), 200, .5):
        raise RuntimeError("the server did not come back")
    srv.rcon = Rcon(namespaced=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of Floodgate, EssentialsX and LuckPerms jars")
    ap.add_argument("--jar", default=ROOT / "dist/Shop.jar", help="the shop plugin to test")
    ap.add_argument("--no-floodgate", action="store_true", help="leave the stand-in out: the Java tests must pass without it")
    a = ap.parse_args()
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        plugins = [a.jar]
        if not a.no_floodgate:
            plugins.append(Path(tmp) / "FakeFloodgate.jar")
            fake_floodgate(a.plugins, plugins[-1])
        plugins += [p for n in ("EssentialsX", "LuckPerms", "GriefPrevention") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1]]
        srv = Server("paper", plugins)
        try:
            srv.start()
            for command in ("forceload add -16 -16 64 16", "gamerule spawn_mobs false"):
                srv.rcon(command)
            bots = {n: Bot(b, port=PORT) for n, b in dict(seller="Seller", buyer="Buyer", bed=".Bed").items()}
            time.sleep(5)  # EssentialsX protects players who just joined
            for fn in TESTS:
                if not any(k in fn.__name__ for k in a.k.split(",")) or a.no_floodgate and "bedrock" in fn.__name__:
                    continue
                c = ShopCtx(srv, bots["seller"], bots["buyer"])
                vars(c).update(bots)
                c.restart = lambda: restart(srv)
                err = None
                try:
                    fn(c)
                except Failed as e:
                    err = str(e)
                bots = {n: getattr(c, n) for n in bots}
                failed += bool(err)
                print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
            log = "".join(f.read_text(errors="replace") for f in srv.dir.glob("out*.log"))
            bad = [l for l in log.splitlines() if ("[Shop]" in l or "floodgate" in l) and ("ERROR" in l or "WARN" in l) or "dev.mobnet" in l]
            print("plugin errors in the log:", bad[:5] or "none")
            failed += bool(bad)
        finally:
            srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
