"""The person's AIs that come in from outside (nix.mcp@2), and what they may do."""

from __future__ import annotations

from .scene import Quiet, Scene


def mcp(s: Scene) -> dict:
    """Who of the person's AIs comes in, and with what."""
    now, claude, tools, keys = s.ech0.together(("nix.mcp@2", "server.get"), ("nix.mcp@2", "claude_code.get"), ("nix.mcp@2", "tools.list"),
                                                ("nix.mcp@2", "keys.list"))
    if not isinstance(now, dict):
        raise Quiet("server.get")
    rows = [{"mark": "mcp", "title": s.say("Tu IA llega aquí", "Your AI gets here"), "note": s.say("a esta computadora", "to this computer"), "on": bool(now.get("running")), "do": "server"}]
    if isinstance(tools, list):
        on = sum(bool(one.get("enabled")) for one in tools)
        rows.append({"mark": "settings", "title": s.say("Herramientas", "Tools"), "note": s.say(f"{on} encendidas", f"{on} on"), "do": "go:tools"})
    if isinstance(claude, dict) and claude.get("installed"):
        rows.append({"mark": "agent", "title": "Claude Code", "note": s.say("Conectado", "Connected") if claude.get("connected") else s.say("Sin conectar", "Not connected"),
                     "end": "live" if claude.get("connected") else "quiet"})
    for one in keys if isinstance(keys, list) else []:
        used = s.ago(one.get("last_used") or one.get("used_at"))
        rows.append({"mark": "agent", "title": str(one.get("name") or ""), "note": used or s.say("con su llave", "with its key"), "end": "live"})
    return s.list("MCP", rows, turn="go:mcp:", at=s.sheet, refresh=20)


def server(s: Scene, _which: str, _value: str) -> None:
    s.try_("nix.mcp@2", "server.toggle")


def tools(s: Scene) -> dict:
    """What the AI may do, in the groups the panel has."""
    rows = [{"mark": "", "title": s.words(one.get("title"), str(one.get("id"))), "note": s.say(f"{len(one.get('tools') or [])} herramientas", f"{len(one.get('tools') or [])} tools"),
             "on": bool(one.get("allowed")), "do": f"may:{one['id']}"} for one in s.need("nix.mcp@2", "capabilities.list") if one.get("id")]
    return s.list(s.say("Herramientas", "Tools"), rows, turn="go:tools:", at=s.sheet)


def may(s: Scene, which: str, _value: str) -> None:
    now = next((one for one in s.need("nix.mcp@2", "capabilities.list") if one.get("id") == which), None)
    if now:
        s.try_("nix.mcp@2", "capability.set", {"capability": which, "allowed": not now.get("allowed")})


SCREENS = {"mcp": mcp, "tools": tools}
ACTS = {"server": server, "may": may}
SURE = frozenset(ACTS)
