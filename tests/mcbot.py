"""A minimal Minecraft Java 26.3 client (protocol 777) for driving real-player tests.

It logs in to an offline-mode server with compression off, answers keep-alives and
teleports, respawns after death, and can click: attack, interact, use an item, place
a block, sneak. It tracks entities the server shows it, so tests can find the network
id of an entity to click.

Packet ids and formats come from the 26.3 server (`--reports` packets.json and the
packet classes). A different game version needs them checked again.
"""
import math
import socket
import struct
import threading
import time
import uuid

PROTOCOL = 777

# play, serverbound
ACCEPT_TELEPORTATION = 0
ATTACK = 1
CHAT_COMMAND = 7
CLIENT_COMMAND = 12
CLIENT_TICK_END = 13
CONTAINER_CLOSE = 19
CHUNK_BATCH_RECEIVED = 11
INTERACT = 26
KEEP_ALIVE = 28
MOVE_PLAYER_POS_ROT = 31
MOVE_PLAYER_ROT = 32
MOVE_VEHICLE = 34
PLAYER_ACTION = 41
PLAYER_INPUT = 43
PLAYER_LOADED = 44
SET_CARRIED_ITEM = 54
USE_ITEM_ON = 66
USE_ITEM = 67
CUSTOM_CLICK_ACTION = 68
# play, clientbound
ADD_ENTITY = 1
CHUNK_BATCH_FINISHED = 11
COMMANDS = 16
DISCONNECT = 32
KEEP_ALIVE_IN = 45
OPEN_SCREEN = 60
SHOW_DIALOG = 143
RESPAWN = 84
PLAYER_POSITION = 73
PLAYER_ROTATION = 74
REMOVE_ENTITIES = 78
SET_HEALTH = 106
SYSTEM_CHAT = 124

# minecraft:entity_type protocol ids
ENTITY_TYPES = {70: "interaction", 143: "villager", 145: "wandering_trader", 101: "pig",
                32: "creeper", 72: "item", 154: "zombie", 59: "happy_ghast", 159: "player"}

DIRECTIONS = {"down": 0, "up": 1, "north": 2, "south": 3, "west": 4, "east": 5}


def varint(n):
    out = b""
    n &= 0xFFFFFFFF
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out += bytes([b | 0x80])
        else:
            return out + bytes([b])


def string(s):
    b = s.encode()
    return varint(len(b)) + b


def read_varint(buf, i):
    n = shift = 0
    while True:
        b = buf[i]
        i += 1
        n |= (b & 0x7F) << shift
        shift += 7
        if not b & 0x80:
            return n, i


def block_pos(x, y, z):
    return struct.pack(">q", ((x & 0x3FFFFFF) << 38) | ((z & 0x3FFFFFF) << 12) | (y & 0xFFF))


class Bot:
    def __init__(self, name, host="127.0.0.1", port=25565):
        self.name = name
        self.entities = {}  # network id -> (type name or id, x, y, z)
        self.alive = True
        self.in_play = threading.Event()
        self.closed = None
        self.seq = 0
        self.screen = None  # id of the open container, if any
        self.messages = []  # raw system chat packets
        self.dialog = None  # raw packet of the last dialog shown
        self.command_tree = b""  # the commands the server offers this player
        self._loading = True
        self.pos = (0.0, 0.0, 0.0)
        self.rot = (0.0, 0.0)
        self._lock = threading.Lock()
        self.sock = socket.create_connection((host, port))
        self._send(0, varint(PROTOCOL) + string(host) + struct.pack(">H", port) + varint(2))
        self._send(0, string(name) + uuid.uuid3(uuid.NAMESPACE_DNS, name).bytes)
        threading.Thread(target=self._loop, daemon=True).start()
        if not self.in_play.wait(20):
            raise RuntimeError(f"{name} did not join: {self.closed}")
        threading.Thread(target=self._heartbeat, daemon=True).start()

    def _heartbeat(self):
        # A real client reports where it is every tick. The server only re-checks which
        # existing entities a player can see when that happens, so without it a bot that is
        # teleported never sees entities that were already there.
        while self.closed is None:
            if self.alive and not self._loading:
                try:
                    # at most one position per client tick, then end the tick
                    self._send(MOVE_PLAYER_POS_ROT, struct.pack(">dddffB", *self.pos, *self.rot, 1))
                    self._send(CLIENT_TICK_END)
                except OSError:
                    return
            time.sleep(0.05)

    # --- wire ---
    def _send(self, pid, data=b""):
        p = varint(pid) + data
        with self._lock:
            self.sock.sendall(varint(len(p)) + p)

    def _recv_exact(self, n):
        b = b""
        while len(b) < n:
            c = self.sock.recv(n - len(b))
            if not c:
                raise ConnectionError("closed")
            b += c
        return b

    def _recv(self):
        n = shift = 0
        while True:
            b = self._recv_exact(1)[0]
            n |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                break
        d = self._recv_exact(n)
        pid, i = read_varint(d, 0)
        return pid, d[i:]

    def _loop(self):
        state = "login"
        try:
            while True:
                pid, d = self._recv()
                if state == "login":
                    if pid == 2:  # login_finished
                        self._send(3)
                        state = "config"
                    elif pid == 3:
                        raise RuntimeError("server uses compression: set network-compression-threshold=-1")
                    elif pid == 0:
                        raise RuntimeError(f"login refused: {d!r}")
                elif state == "config":
                    if pid == 15:  # select_known_packs: echo back
                        self._send(7, d)
                    elif pid == 4:
                        self._send(4, d)
                    elif pid == 20:  # code_of_conduct
                        self._send(9)
                    elif pid == 3:  # finish_configuration
                        self._send(3)
                        state = "play"
                else:
                    self._play(pid, d)
        except Exception as e:  # noqa: BLE001 - recorded for the test to report
            self.closed = e

    def _play(self, pid, d):
        if pid == KEEP_ALIVE_IN:
            self._send(KEEP_ALIVE, d)
        elif pid == PLAYER_POSITION:
            tid, i = read_varint(d, 0)
            x, y, z, _dx, _dy, _dz, yaw, pitch, rel = struct.unpack(">ddddddffi", d[i:i + 60])
            # a relative teleport (e.g. `tp @s ~ ~1 ~`) sends offsets: bits 0-4 are x, y, z, yaw, pitch
            old = self.pos or (0.0, 0.0, 0.0)
            x, y, z = (v + (old[k] if rel >> k & 1 else 0) for k, v in enumerate((x, y, z)))
            yaw += self.rot[0] if rel & 8 and self.rot else 0
            pitch += self.rot[1] if rel & 16 and self.rot else 0
            self.pos, self.rot = (x, y, z), (yaw, pitch)
            self._send(ACCEPT_TELEPORTATION, varint(tid) + struct.pack(">dddff", x, y, z, yaw, pitch))
            if self._loading:  # first spawn, and after every respawn
                self._send(PLAYER_LOADED)
                self._loading = False
                self.in_play.set()
        elif pid == PLAYER_ROTATION:  # `rotate`: yaw, is it relative, pitch, is it relative
            yaw, ryaw, pitch, rpitch = struct.unpack(">f?f?", d[:10])
            old = self.rot or (0.0, 0.0)
            self.rot = (yaw + (old[0] if ryaw else 0), max(-90, min(90, pitch + (old[1] if rpitch else 0))))
            self._send(MOVE_PLAYER_ROT, struct.pack(">ffB", *self.rot, 1))
        elif pid == CHUNK_BATCH_FINISHED:
            self._send(CHUNK_BATCH_RECEIVED, struct.pack(">f", 20.0))
        elif pid == ADD_ENTITY:
            eid, i = read_varint(d, 0)
            etype, i = read_varint(d, i + 16)
            x, y, z = struct.unpack(">ddd", d[i:i + 24])
            self.entities[eid] = (ENTITY_TYPES.get(etype, etype), x, y, z)
        elif pid == REMOVE_ENTITIES:
            n, i = read_varint(d, 0)
            for _ in range(n):
                eid, i = read_varint(d, i)
                self.entities.pop(eid, None)
        elif pid == SET_HEALTH:
            hp = struct.unpack(">f", d[:4])[0]
            if hp <= 0 and self.alive:
                self.alive = False
                threading.Timer(1.0, self.respawn).start()
            elif hp > 0:
                self.alive = True
        elif pid == SYSTEM_CHAT:
            self.messages.append(d)
        elif pid == SHOW_DIALOG:
            self.dialog = d
        elif pid == COMMANDS:
            self.command_tree = d
        elif pid == OPEN_SCREEN:
            self.screen, _ = read_varint(d, 0)
        elif pid == RESPAWN:  # respawn or dimension change: the client forgets all entities
            self.entities.clear()
            self._loading = True
        elif pid == DISCONNECT:
            self.closed = d

    # --- actions ---
    def command(self, text):
        """Type a slash command (without the slash)."""
        self._send(CHAT_COMMAND, string(text))

    def answer_dialog(self, key, **texts):
        """Click a dialog button that sends its text inputs to the server."""
        def utf(t):  # like Java, which writes an emoji as two halves
            units = t.encode("utf-16-be")
            data = b"".join(chr(int.from_bytes(units[i:i + 2])).encode("utf-8", "surrogatepass") for i in range(0, len(units), 2))
            return struct.pack(">H", len(data)) + data
        nbt = b"\x0a" + b"".join(b"\x08" + utf(k) + utf(v) for k, v in texts.items()) + b"\0"
        self._send(CUSTOM_CLICK_ACTION, string(key) + varint(len(nbt)) + nbt)

    def respawn(self):
        self._send(CLIENT_COMMAND, varint(0))

    def find(self, kind, near, radius=1.5):
        """Network id of the nearest tracked entity of a kind within radius of a point."""
        best = None
        for eid, (t, x, y, z) in list(self.entities.items()):
            if t != kind:
                continue
            dist = math.dist((x, y, z), near)
            if dist <= radius and (best is None or dist < best[0]):
                best = (dist, eid)
        return best and best[1]

    def attack(self, eid):
        self._send(ATTACK, varint(eid))

    def interact(self, eid, sneaking=False):
        # hand MAIN_HAND, location: LpVec3 zero vector is one 0 byte
        self._send(INTERACT, varint(eid) + varint(0) + b"\x00" + bytes([sneaking]))

    def close_screen(self):
        if self.screen is not None:
            self._send(CONTAINER_CLOSE, varint(self.screen))
            self.screen = None

    def look(self, yaw, pitch):
        self.rot = (yaw, pitch)
        self._send(MOVE_PLAYER_ROT, struct.pack(">ffB", yaw, pitch, 1))

    def use_item(self):
        self.seq += 1
        self._send(USE_ITEM, varint(0) + varint(self.seq) + struct.pack(">ff", *self.rot))

    def release_use(self):
        """Let go of right-click."""
        self.seq += 1
        self._send(PLAYER_ACTION, varint(6) + block_pos(0, 0, 0) + b"\0" + varint(self.seq))

    def swap_hands(self):
        self.seq += 1
        self._send(PLAYER_ACTION, varint(7) + block_pos(0, 0, 0) + b"\0" + varint(self.seq))

    def place(self, x, y, z, face="up"):
        """Right-click a face of the block at x y z with the held item."""
        self.seq += 1
        self._send(USE_ITEM_ON, varint(0) + block_pos(x, y, z) + varint(DIRECTIONS[face])
                   + struct.pack(">fff??", 0.5, 1.0 if face == "up" else 0.5, 0.5, False, False)
                   + varint(self.seq))

    def move_vehicle(self, x, y, z, yaw=0.0, pitch=0.0):
        """Steer the vehicle being ridden to x y z, as a client does each tick."""
        self._send(MOVE_VEHICLE, struct.pack(">dddff?", x, y, z, yaw, pitch, False))

    def sneak(self, on=True):
        self._send(PLAYER_INPUT, bytes([0x20 if on else 0]))

    def hold(self, slot):
        self._send(SET_CARRIED_ITEM, struct.pack(">h", slot))

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


def wait_for(cond, timeout=5.0, step=0.1):
    end = time.time() + timeout
    while time.time() < end:
        v = cond()
        if v:
            return v
        time.sleep(step)
    return None
