"""Which of ECH0's marks each plugin has: the ones Iris can draw. Any other plugin shows its first letter."""

from __future__ import annotations

PLUGINS = {"agent": "agent", "artifacts": "artifacts", "nix-marketplace": "marketplace", "memory": "memory", "iris": "iris",
           "notificaciones": "notifications", "orbit": "computer", "accesos": "permissions", "nix-ui": "ui", "nix-support": "guide",
           "guide": "guide", "energy": "energy", "nix-mcp": "mcp", "plugin-maker": "plugin-maker", "system-events": "system-events",
           "nix-guard": "guard", "vault": "vault", "own-domain": "domain", "nix-publish": "publish", "nix-tunnel": "tunnel",
           "computer": "computer", "computer-screen": "computer-screen", "nix-sign-in": "sign-in", "nix-trust": "trust",
           "gateway": "globe", "voice": "sound", "voz": "sound"}
# The page of Iris that is what a plugin does.
PAGES = {"agent": "chat", "artifacts": "artifacts", "nix-marketplace": "store", "memory": "memory", "iris": "iris",
         "notificaciones": "tell", "orbit": "orbit", "accesos": "permits", "nix-ui": "look", "nix-support": "help", "guide": "guides",
         "energy": "energy", "nix-mcp": "mcp", "plugin-maker": "maker", "system-events": "activity", "nix-guard": "security",
         "own-domain": "net", "nix-publish": "publishing", "nix-tunnel": "net"}


def of_plugin(name: str) -> str:
    return PLUGINS.get(name, "")
