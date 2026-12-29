"""What the device does by itself when asked (the page's `device.do` and the AI's `iris__control`)."""

from __future__ import annotations

DOES = ("lit", "dark", "restart", "tap", "slide", "lower", "upper", "shake", "sound", "look")
WAYS = ("left", "right", "up", "down")
# After these the device sends a new picture of its glass: they change what it shows.
LOOK_AFTER = ("tap", "slide", "lower", "upper", "lit")
