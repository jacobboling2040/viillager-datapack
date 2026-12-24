"""End-to-end checks for /report and /reports, with real (bot) players on a real Paper server.

A stand-in for GitHub's API runs here, so nothing is posted. fake-floodgate/ stands in for Floodgate (see test_menu.py).

    python3 feedback-plugin/build.py && python3 tests/test_feedback.py [-k name] [--plugins DIR]

DIR holds the Floodgate, EssentialsX and LuckPerms jars (tests/.cache/plugins unless you give another).
"""
import argparse
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcbot import Bot, wait_for  # noqa: E402
from run_tests import Failed  # noqa: E402
from server import PORT, ROOT, Server  # noqa: E402
from test_menu import fake_floodgate  # noqa: E402
from test_shop import ShopCtx, restart  # noqa: E402

TOKEN = "test-token-1234"
TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


class GitHub(BaseHTTPRequestHandler):
    issues = []
    posts = 0
    mode = "ok"  # or: "down" (500, nothing made), "lost" (makes the issue, but the answer never arrives), "refuse" (422)

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def handle_any(self):
        G = GitHub
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or "null")
        path, _, query = self.path.partition("?")
        if self.headers["Authorization"] != f"Bearer {TOKEN}":
            return self.reply(401, {})
        if G.mode == "down":
            return self.reply(500, {})
        if not path.startswith("/repos/someone/something/issues"):
            return self.reply(404, {})
        if self.command == "POST":
            G.posts += 1
            if G.mode == "refuse":
                return self.reply(422, {})
            issue = {**body, "number": 100 + len(G.issues), "state": "open", "state_reason": None}
            G.issues.append(issue)
            if G.mode == "lost":
                self.connection.close()
                return None
            return self.reply(201, issue)
        if self.command == "PATCH":
            issue = G.issues[int(path.rsplit("/", 1)[1]) - 100]
            issue.update(body)
            return self.reply(200, issue)
        return self.reply(200, [i for i in reversed(G.issues) if "state=all" in query or i["state"] == "closed"])

    do_GET = do_POST = do_PATCH = handle_any

    def log_message(self, *a):
        pass


class Ctx(ShopCtx):
    @property
    def folder(self):
        return self.srv.dir / "plugins/Feedback"

    def saved(self):
        f = self.folder / "reports.json"
        return json.loads(f.read_text()) if f.exists() else []

    def issue(self, text, timeout=12):
        return wait_for(lambda: next((i for i in GitHub.issues if text in i["body"]), None), timeout)

    def shown(self, what, bot, *texts):
        self.check(what, wait_for(lambda: bot.dialog and all(t.encode() in bot.dialog for t in texts), 4), bot.dialog)

    def new(self, name):
        """A player who has not reported anything yet."""
        bot = Bot(name, port=PORT)
        self.made.append(bot)
        time.sleep(1)
        bot.messages.clear()
        return bot


@test
def java_dialog(c):
    p = c.new("Ann")
    c.r(f"{c.tp} Ann 12.5 -60 7.5")
    c.r("item replace entity Ann weapon.mainhand with paper[item_model='mobnet:net',custom_name='Secret Name']")
    c.say("report", p)
    c.shown("a choice", p, "Something's broken", "I have an idea")
    c.say("report bug", p)
    c.shown("says it is public", p, "What went wrong", "public website", "mobnet:report_bug")
    p.answer_dialog("mobnet:report_bug", typed="short")
    c.shown("asks for more and keeps the text", p, "write a little more", "short")
    text = "The net is broken @jacob #1\n```\n<img src=x> \u00a7cred\n\n\n\n**bold** \u2603 \U0001f600"
    p.answer_dialog("mobnet:report_bug", typed=text)
    c.told("thanked", "Thank you! This is report", p)
    i = c.issue("The net is broken")
    c.check("an issue", i)
    c.check("labelled", i["labels"] == ["bug"], i)
    c.check("titled with the first line", i["title"] == "The net is broken @jacob #1", i)
    c.check("in a code block that the text can't end", i["body"].startswith("````text\nThe net is broken @jacob #1\n```\n<img src=x> red\n\n**bold** \u2603 \U0001f600\n````\n"), i)
    c.check("with details", all(t in i["body"] for t in ("Java", "minecraft:overworld", "mobnet:net", "Feedback 1.0.0")), i)
    c.check("but nothing private", not any(t in i["body"] + i["title"] for t in ("Ann", "12", "Secret", "Essentials", "LuckPerms", TOKEN)), i)
    c.check("the server knows who and where", (r := c.saved()[-1])["name"] == "Ann" and int(r["x"]) == 12 and int(r["z"]) == 7, r)
    c.say("report bug", p)
    c.told("not again at once", "You can send another in", p)
    n = len(c.saved())
    p.answer_dialog("mobnet:report_idea", typed="A client can send this at any time")
    c.told("not by skipping the dialog either", "You can send another in", p)
    c.check("nothing was added", len(c.saved()) == n)


@test
def bedrock_form(c):
    p = c.new(".Bed")
    c.say("report", p)
    c.tap(p, "Tell us", "I have an idea")
    form = c.form(p, "I have an idea")
    c.check("says it is public", "public website" in form["content"][0]["text"], form)
    c.answer(p, [None, "Please add a mailbox"])
    c.told("thanked", "Thank you! This is report", p)
    i = c.issue("Please add a mailbox")
    c.check("an idea from Bedrock", i and i["labels"] == ["enhancement"] and "Bedrock" in i["body"], i)
    c.check("no name", ".Bed" not in i["body"], i)


@test
def operators_only(c):
    p = c.new("Carl")
    c.say("reports", p)
    time.sleep(1)
    c.check("no list for players", p.dialog is None, p.dialog)
    c.say("report idea A longer idea, typed as a command", p)
    c.told("typed works too", "Thank you", p)
    r = c.saved()[-1]
    c.r("op Boss")
    c.say("reports", c.boss)
    c.shown("the list", c.boss, "A longer idea", "from Carl")
    c.say(f"reports {r['id']}", c.boss)
    c.shown("one report", c.boss, "typed as a command", "Go there", "Close it", "Carl")
    c.r(f"{c.tp} Boss 50 -60 50")
    c.say(f"reports go {r['id']}", c.boss)
    c.expect("went there", "execute at Carl if entity @a[name=Boss,distance=..1]")
    i = c.issue("A longer idea")
    c.say(f"reports close {r['id']}", c.boss)
    c.told("closed", "Closed report", c.boss)
    c.told("and Carl knows", "has been picked up", p)
    c.check("closed on GitHub", wait_for(lambda: i["state"] == "closed", 12), i)
    c.say(f"reports close {r['id']}", c.boss)
    c.told("only once", "already closed", c.boss)
    c.check("the console can look", "open" in c.srv.rcon("feedback:reports"))


@test
def closed_on_github(c):
    p, q = c.new("Dora"), c.new("Eve")
    c.say("report bug Dora found something odd", p)
    c.say("report idea Eve wants flying pigs", q)
    a, b = c.issue("Dora found"), c.issue("flying pigs")
    c.check("both there", a and b)
    p.sock.close()
    time.sleep(1)
    a.update(state="closed", state_reason="completed")
    b.update(state="closed", state_reason="not_planned")
    c.check("told at once, and not thanked for a no", wait_for(lambda: any(b"was looked at and closed" in m for m in q.messages), 75), q.messages[-2:])
    p = c.new("Dora")
    c.check("told on joining", wait_for(lambda: any(b"has been dealt with" in m for m in list(p.messages)), 6), p.messages[-3:])
    c.check("once", all("news" not in r for r in c.saved()), c.saved())


@test
def github_is_down(c):
    GitHub.mode = "down"
    p = c.new("Finn")
    c.say("report bug Sent while GitHub is down", p)
    c.told("thanked all the same", "Thank you", p)
    time.sleep(3)
    c.check("kept", c.saved()[-1]["issue"] == 0)
    GitHub.mode = "ok"
    c.check("sent later", c.issue("while GitHub is down", 20))
    c.check("and noted", wait_for(lambda: c.saved()[-1]["issue"] >= 100, 5), c.saved()[-1])


@test
def the_answer_gets_lost(c):
    GitHub.mode = "lost"
    p = c.new("Gus")
    c.say("report bug The answer to this one gets lost", p)
    i = c.issue("gets lost")
    c.check("made", i)
    GitHub.mode = "ok"
    c.check("found again", wait_for(lambda: c.saved()[-1]["issue"] == i["number"], 25), c.saved()[-1])
    c.check("not made twice", sum("gets lost" in i["body"] for i in GitHub.issues) == 1)


@test
def one_refused(c):
    GitHub.mode = "refuse"
    p, q = c.new("Hal"), c.new("Ida")
    before = GitHub.posts
    c.say("report bug GitHub does not want this", p)
    c.check("tried", wait_for(lambda: GitHub.posts > before, 12))
    GitHub.mode = "ok"
    c.say("report bug This one is fine though", q)
    c.check("doesn't hold up the next", c.issue("fine though", 25))


@test
def no_token_then_a_restart(c):
    (c.folder / "token.txt").write_text("")
    p = c.new("Jan")
    c.say("report bug Made without any token", p)
    c.told("thanked", "Thank you", p)
    time.sleep(6)
    c.check("waits", c.saved()[-1]["issue"] == 0)
    before = c.saved()
    for b in [*c.made, c.boss]:
        b.sock.close()
    c.restart()
    c.r = c.srv.rcon
    c.check("still there", c.saved() == before)
    (c.folder / "token.txt").write_text(TOKEN + "\n")
    c.check("sent once there is a token", c.issue("without any token", 20))
    c.boss = Bot("Boss", port=PORT)
    time.sleep(1)
    p = c.new("Kim")
    c.say("report idea Numbers go on after a restart", p)
    c.told("thanked", f"This is report {before[-1]['id'] + 1}", p)
    p = c.new("Jan")
    c.say("report bug Jan still has to wait", p)
    c.told("the wait survives too", "You can send another in", p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-k", default="", help="only tests whose name contains one of these, separated by commas")
    ap.add_argument("--plugins", default=ROOT / "tests/.cache/plugins", help="folder of Floodgate, EssentialsX and LuckPerms jars")
    a = ap.parse_args()
    failed = 0
    web = ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "FakeFloodgate.jar"
        fake_floodgate(a.plugins, fake)
        others = [p for n in ("EssentialsX", "LuckPerms") for p in sorted(Path(a.plugins).glob(f"{n}*.jar"))[:1]]
        settings = (f"repository: someone/something\nminutes-between-reports: 2\nreports-per-day: 10\ncheck-minutes: 1\nretry-seconds: 3\n"
                    f"api: http://127.0.0.1:{web.server_port}\n")
        srv = Server("paper", [ROOT / "dist/Feedback.jar", fake, *others], files={"plugins/Feedback/config.yml": settings, "plugins/Feedback/token.txt": TOKEN})
        try:
            srv.start()
            for command in ("forceload add -16 -16 64 64", "gamerule spawn_mobs false"):
                srv.rcon(command)
            boss = Bot("Boss", port=PORT)
            time.sleep(1)
            for fn in TESTS:
                if not any(k in fn.__name__ for k in a.k.split(",")):
                    continue
                c = Ctx(srv, boss, boss)
                c.boss, c.made = boss, []
                c.restart = lambda: restart(srv)
                err = None
                try:
                    fn(c)
                except Failed as e:
                    err = str(e)
                GitHub.mode = "ok"
                boss = c.boss
                for bot in c.made:
                    bot.sock.close()
                failed += bool(err)
                print(f"{'FAIL' if err else 'PASS'} {fn.__name__} ({len(c.checks)} checks)" + (f"\n    {err}" if err else ""), flush=True)
            log = "".join(f.read_text(errors="replace") for f in srv.dir.glob("out*.log"))
            bad = [l for l in log.splitlines() if "[Feedback]" in l and ("ERROR" in l or "WARN" in l and "GitHub" not in l) or "dev.mobnet" in l]
            print("plugin errors in the log:", bad[:5] or "none")
            leaked = TOKEN in log
            print("token in the log:", leaked)
            failed += bool(bad) + leaked
        finally:
            srv.stop()
    print(f"{failed} failed" if failed else "all passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
