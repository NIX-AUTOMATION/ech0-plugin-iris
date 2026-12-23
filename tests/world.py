"""A pretend ECH0 for the screens (test_screens.py): the plugins they ask, with the shapes of the real ones' answers and
more, and longer, of everything than a person has."""

from __future__ import annotations

import time

from ech0_plugin import errors

LONG = "Una reunión larguísima de planificación con Ana y Luis para revisar «todo» lo pendiente del año entero"
BODY = ("Primero hay que revisar las ventas. " * 40 + "\n\n- **Uno**\n- `dos`\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n") * 3
AT = "2026-12-22T15:00:00Z"
DOOR = {"who": "owner", "via": "panel", "click": True, "off_computer": False, "proof": "p"}


def both(words):
    return {"es": words, "en": words}


class World:
    """`did` is what was changed: (contract, operation, arguments, who asked)."""

    def __init__(self, h, much=True, without=()):
        self.h, self.much, self.without = h, much, without
        self.slow, self.broken = 0, False
        self.look = {"theme": "noche", "backdrop": "niebla", "surface": "vidrio"}
        self.turn, self.unread, self.latest, self.dnd, self.running = None, 3, 7, False, True
        self.messages = [{"id": f"m{i}", "role": "user" if i % 2 == 0 else "assistant", "text": LONG if i % 2 == 0 else BODY, "at": AT}
                         for i in range(12 if much else 2)]
        self.confirmation = {"token": "t1", "name": "reloj", "version": "1.0.0", "author": "ana", "type": "plugin", "title": both("Reloj"), "full": True,
                             "summary": both(LONG), "verified": True, "refusal": None, "previous": None, "asks": [{"purpose": both(LONG)}] * 9, "price": {"model": "free"}}
        n = 30 if much else 2
        named = [{"name": x, "title": both(x.title() + " " + LONG[:40]), "summary": both(LONG * 3), "version": "1.0.0", "author": "nix", "running": True, "stopped": False,
                  "state": "running"} for x in ("agent", "artifacts", "energy", "iris", "nix-ui", *(f"cosa-{i}" for i in range(n)))]
        t = self.table = {
            "nix.host@1": {"look.get": lambda: self.look, "look.set": self._look, "news.list": lambda: {"version": "0.38.0"},
                           "host.get": lambda: {"load": 12, "memory": {"used": 4e9, "total": 8e9}, "disk": {"free": 1e11, "total": 5e11}, "os": {"name": "macOS", "version": "27.2 (x)"}}},
            "nix.chat@1": {"conversation.get": lambda: {"messages": self.messages}, "turn.get": lambda id, steps=False: self.turn,
                           "settings.get": lambda: {"running": self.turn and not self.turn["done"] and {"id": self.turn["id"], "said": "hola"}, "model": "m0", "provider": {"needs_key": False},
                                                    "models": [{"id": f"m{i}", "label": f"Modelo {i}", "note": both("El más capaz"), "provider": "x"} for i in range(n)]}},
            "nix.agent@1": {"soul.get": lambda: {"values": {"name": "V0", "profile": "quiet", "_seen": 1}, "profiles": ["balanced", "quiet", "conversational", "initiative"]}},
            "nix.memory@1": {"memory.activity": lambda days=7: {"days": [{"date": f"2026-12-{16 + i}", "turns": i, "memories": 1, "tools": 2} for i in range(7)], "tools": 9, "memories": 1234},
                             "memories.list": lambda **_: self.broken and self.changed("memories.list") or self._memories(n), "memories.recall": lambda **_: self._memories(n),
                             "memories.get": lambda id: {**self._memories(1)[0], "id": id, "body": BODY},
                             "subjects.list": lambda **_: [{"id": f"s{i}", "slug": f"s{i}", "title": LONG, "last_at": AT, "active": i == 0, "pinned": i == 1} for i in range(n)]},
            "nix.artifacts@1": {"artifacts.list": lambda: [{"name": f"a{i}", "title": LONG, "pinned": i == 0, "updated_at": AT, "modified": AT, "type": "app" if i == 2 else "folder"} for i in range(n)],
                                "apps.list": lambda: []},
            "nix.marketplace@1": {"plugins.list": lambda: {"plugins": named}, "packages.updates": lambda: [{"name": "energy", "installed": "1.0.0", "available": "1.1.0"}],
                                  "catalog.list": lambda **_: {"items": [{"name": f"t{i}", "type": "plugin", "title": both(LONG), "summary": both(LONG), "author_name": "Ana", "version": "1.0.0", "free": True,
                                                                         "installs": 4, "installed": i == 0} for i in range(n)], "next": None},
                                  "listing.get": lambda name: {"name": name, "title": both("Reloj"), "summary": both(LONG * 4), "author_name": "Ana", "price": {"model": "paid" if name == "caro" else "free"}},
                                  "packages.confirm": self._confirm, "packages.confirm_update": lambda name: {"confirmation": {**self.confirmation, "name": name, "previous": "1.0.0"}}},
            "nix.notify@1": {"status": lambda: {"unread": self.unread, "latest": self.latest, "dnd": self.dnd},
                             "list": lambda limit=45, **_: {"items": self._notices(n)[:limit], "unread": self.unread, "latest": self.latest, "dnd": self.dnd},
                             "settings.get": lambda: {"sources": [{"source": x["name"], "allowed": True, "banner": True, "count": 2} for x in named], "dnd": self.dnd}},
            "nix.orbit@1": {"devices.list": lambda: {"devices": [{"id": f"d{i}", "name": f"Computadora {i}", "platform": "darwin", "hostname": f"d{i}.ejemplo.com", "principal": i == 0, "self": i == 1,
                                                                 "state": "unchecked", "app_version": "0.38.0", "relation": "own"} for i in range(min(n, 12) + 1)]},
                            "peers.ping": lambda device: {"device": device, "online": True, "state": "on"},
                            "sync.status": lambda: {"on": True, "sets": [{"set": x, "title": both(x), "state": y} for x, y in
                                                                        zip(("memory", "agent", "plugins", "artifacts", "own-domain"), ("up_to_date", "pulling", "waiting", "blocked", "off"))]}},
            "nix.account@1": {"account.get": lambda: {"account": {"email": "ana@ejemplo.com", "slug": "ana", "plan": "free", "hostname": "ana.ejemplo.com"}},
                              "details.get": self._mine("details.get", {"name": "Ana Ejemplo", "email": "ana@ejemplo.com"})},
            "nix.guard@1": {"security.get": lambda: {"on": True, "auto_publish": {"on": False}}},
            "nix.entry@1": {"web_access.get": lambda: {"on": True, "state": "open"}},
            "nix.mcp@2": {"server.get": lambda: {"running": True, "public": True}, "claude_code.get": lambda: {"installed": True, "connected": True},
                          "tools.list": lambda: [{"name": "read", "enabled": True}] * 64, "keys.list": lambda: [{"name": f"Llave {i}", "last_used": AT} for i in range(n)],
                          "capabilities.list": lambda: [{"id": f"c{i}", "title": both(LONG), "allowed": True, "tools": ["a"]} for i in range(min(n, 12))]},
            "nix.energy@1": {"keep_awake.get": lambda: {"awake": False, "can": True}},
            "nix.permissions@1": {"capabilities.list": lambda: [{"id": x, "title": both(LONG), "state": y, "action": "ask", "level": "a"} for x, y in
                                                                (("microphone", "missing"), ("screen", "granted"), ("camera", "unknown"), ("photos", "not_applicable"), *((f"p{i}", "missing") for i in range(n)))]},
            "nix.support@1": {"reports.list": self._mine("reports.list", {"reports": [{"id": i, "text": LONG * 2, "state": "answered", "created_at": AT, "unread": True} for i in range(n)]})},
            "nix.guide@1": {"guides.list": lambda: [{"name": x["name"], "steps": 3} for x in named], "guides.get": lambda name: {"steps": [{"title": both(LONG), "text": both(BODY), "place": "x"}] * 3}},
            "nix.maker@1": {"sources.list": lambda: {"sources": [{"name": f"mio-{i}", "title": both(LONG), "version": "1.0.0", "published": True} for i in range(n)]}},
            "nix.publish@1": {"publications.list": lambda: [{"name": f"p{i}", "title": LONG} for i in range(n)]},
            "nix.activity@1": {"list": lambda **_: {"events": self._events(n)}, "get": lambda id: self._events(1)[0]},
        }
        for contract, changes in {
                "nix.chat@1": ("turn.send", "turn.stop", "turn.answer", "conversation.new", "model.set"), "nix.agent@1": ("soul.save",), "nix.memory@1": ("subjects.switch", "memories.forget"),
                "nix.artifacts@1": ("artifacts.show", "artifacts.pin", "apps.start", "apps.stop"), "nix.energy@1": ("keep_awake.set",), "nix.mcp@2": ("server.toggle", "capability.set"),
                "nix.marketplace@1": ("packages.install", "packages.cancel", "packages.start", "packages.stop", "packages.update_all"), "nix.permissions@1": ("capabilities.act",),
                "nix.support@1": ("report.send",), "nix.notify@1": ("read", "clear", "settings.set")}.items():
            for name in changes:
                t[contract][name] = lambda _which=name, **_: self.changed(_which)
        for contract, table in t.items():
            if contract not in without:
                h.add_peer("peer-" + contract[4:].partition("@")[0], {contract: table})

    def changed(self, _name):
        time.sleep(self.slow)
        if self.broken:
            raise errors.Failed("no")
        return {"sent": True, "online": True, "updated": [{}], "waiting": []}

    # what each answers
    def _look(self, **given):
        self.look = {**self.look, **given}
        return self.look

    def _memories(self, n):
        return [{"id": f"M{i}", "kind": ("semantic", "episodic", "procedural")[i % 3], "title": LONG, "body": "x", "created_at": "2026-12-22T15:00:00", "updated_at": "2026-12-22T15:00:00"} for i in range(n)]

    def _notices(self, n):
        return [{"id": f"n{i}", "seq": self.latest - i, "at": AT, "title": LONG if i else "Llegó algo", "body": LONG * 4, "source": "agent" if i % 2 else "energy", "level": "info", "url": "/v1/chat",
                 "group": None, "read": i > 2, "banner": True} for i in range(n)]

    def _events(self, n):
        return [{"seq": i, "id": f"E{i}", "type": "nix.memory.memories.remember", "time": AT, "source": "gateway", "source_title": both("Entrada"),
                 "actor": {"who": ("owner", "agent", "outside", "plugin")[i % 4], "via": "panel", "name": None}, "actor_by": "door", "subject": "x",
                 "data": {"summary": both(LONG), "contract": "nix.memory", "operation": "memories.remember", "plugin": "memory"}} for i in range(n)]

    def _mine(self, operation, answer):
        """What only the owner reads."""
        def read(**_):
            asked = self.h.calls_to(None, operation)[-1].requester
            if (asked or {}).get("who") != "owner":
                raise errors.Refused("only the owner")
            return answer
        return read

    def _confirm(self, link):
        return {"confirmation": self.confirmation}
