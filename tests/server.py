"""Starts a throwaway 26.3 server (vanilla or Paper) with this datapack and talks to it over RCON."""
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(__file__).resolve().parent / ".cache"
VERSION = "26.3"
# TEST_PORT_OFFSET=1, 2, ... lets several runs go side by side, each with its own ports and folder
OFFSET = int(os.environ.get("TEST_PORT_OFFSET", "0"))
PORT = 25565 + 100 * OFFSET
RCON_PORT = 25575 + 100 * OFFSET
RCON_PASSWORD = "mobnet-tests"

PROPERTIES = {
    "online-mode": "false",
    "network-compression-threshold": "-1",
    "enable-rcon": "true",
    "rcon.port": str(RCON_PORT),
    "rcon.password": RCON_PASSWORD,
    "level-type": "minecraft:flat",
    "generate-structures": "false",
    "spawn-protection": "0",
    "pause-when-empty-seconds": "-1",
    "white-list": "false",
    "difficulty": "easy",
    "spawn-monsters": "false",
    "spawn-animals": "false",
    "view-distance": "4",
    "simulation-distance": "4",
    "server-port": str(PORT),
}


def _get(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def server_jar(kind):
    CACHE.mkdir(exist_ok=True)
    jar = CACHE / f"{kind}-{VERSION}.jar"
    if jar.exists():
        return jar
    if kind == "vanilla":
        manifest = json.loads(_get("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"))
        meta_url = next(v["url"] for v in manifest["versions"] if v["id"] == VERSION)
        dl = json.loads(_get(meta_url))["downloads"]["server"]
        data = _get(dl["url"])
        assert hashlib.sha1(data).hexdigest() == dl["sha1"], "server jar checksum mismatch"
    else:
        build = json.loads(_get(f"https://fill.papermc.io/v3/projects/paper/versions/{VERSION}/builds/latest"))
        dl = build["downloads"]["server:default"]
        data = _get(dl["url"])
        assert hashlib.sha256(data).hexdigest() == dl["checksums"]["sha256"], "paper jar checksum mismatch"
    jar.write_bytes(data)
    return jar


class Rcon:
    def __init__(self, namespaced=False):
        self.namespaced = namespaced
        self.sock = socket.create_connection(("127.0.0.1", RCON_PORT))
        self.rid = 0
        self._packet(3, RCON_PASSWORD)

    def _packet(self, kind, body):
        self.rid += 1
        payload = struct.pack("<ii", self.rid, kind) + body.encode() + b"\0\0"
        self.sock.sendall(struct.pack("<i", len(payload)) + payload)
        size = struct.unpack("<i", self._read(4))[0]
        data = self._read(size)
        rid = struct.unpack("<i", data[:4])[0]
        if rid == -1:
            raise RuntimeError("RCON login refused")
        return data[8:-2].decode()

    def _read(self, n):
        b = b""
        while len(b) < n:
            c = self.sock.recv(n - len(b))
            if not c:
                raise ConnectionError("RCON closed")
            b += c
        return b

    def __call__(self, command):
        # On Paper, always the vanilla command: plugins such as EssentialsX replace give, clear,
        # xp, item... (vanilla has no minecraft: aliases, so leave its commands alone)
        if self.namespaced and ":" not in command.split(" ", 1)[0]:
            command = "minecraft:" + command
        if self.namespaced:  # the same after `execute ... run`, where EssentialsX also catches kill
            command = re.sub(r"\brun (?=[a-z_]+(?![a-z_:]))", "run minecraft:", command)
        return self._packet(2, command)


class Server:
    def __init__(self, kind="vanilla", plugins=(), files=None):
        self.kind = kind
        self.plugins = [Path(p) for p in plugins]  # Paper plugin jars to install
        self.files = files or {}  # path in the server's folder: text
        self.dir = CACHE / (f"run-{kind}" + (f"-{OFFSET}" if OFFSET else ""))
        self.proc = None

    def start(self):
        jar = server_jar(self.kind)
        if self.dir.exists():
            shutil.rmtree(self.dir)
        pack = self.dir / "world/datapacks/mobnet"
        pack.mkdir(parents=True)
        shutil.copy(ROOT / "pack.mcmeta", pack)
        shutil.copytree(ROOT / "data", pack / "data")
        (self.dir / "eula.txt").write_text("eula=true\n")
        if self.plugins:
            (self.dir / "plugins").mkdir()
            for plugin in self.plugins:
                shutil.copy(plugin, self.dir / "plugins")
        for path, text in self.files.items():
            (self.dir / path).parent.mkdir(parents=True, exist_ok=True)
            (self.dir / path).write_text(text)
        (self.dir / "server.properties").write_text("".join(f"{k}={v}\n" for k, v in PROPERTIES.items()))
        self.log = open(self.dir / "out.log", "w")
        self.proc = subprocess.Popen(["java", "-Xmx2G", "-jar", str(jar), "nogui"], cwd=self.dir,
                                     stdin=subprocess.PIPE, stdout=self.log, stderr=subprocess.STDOUT)
        end = time.time() + 240
        while time.time() < end:
            text = (self.dir / "out.log").read_text(errors="replace")
            # Geyser prints its own "Done (" line earlier
            if re.search(r"Done \([^)]*\)! For help", text):
                break
            if self.proc.poll() is not None:
                raise RuntimeError("server exited:\n" + text[-3000:])
            time.sleep(0.5)
        else:
            self.proc.kill()
            raise RuntimeError("server did not start in time")
        self.rcon = Rcon(namespaced=self.kind == "paper")
        return self

    def errors(self):
        """Datapack load problems in the server log."""
        text = (self.dir / "out.log").read_text(errors="replace")
        plugin_line = re.compile(r"\]: \[[A-Za-z0-9_-]+\] ")  # e.g. "[Essentials] ..."
        return [l for l in text.splitlines()
                if ("ERROR" in l or "Failed to" in l or "Couldn't" in l)
                and "No key layers" not in l and not plugin_line.search(l)]

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.rcon("stop")
            except Exception:  # noqa: BLE001
                self.proc.terminate()
            try:
                self.proc.wait(60)
            except subprocess.TimeoutExpired:
                self.proc.kill()
