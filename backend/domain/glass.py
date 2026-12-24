"""The round glass, and its picture as the device sends it: every pixel of 16 bits, equal ones in a row told once
([how many - 1, low byte, high byte]). Here it becomes a PNG, with everything outside the circle transparent."""

from __future__ import annotations

import struct
import zlib

from . import png

SIDE = 466


def picture(data: bytes, wide: int) -> bytes | None:
    """None: it is not a square of `wide` pixels."""
    if len(data) % 3 or not 16 <= wide <= SIDE:
        return None
    if sum(data[::3]) + len(data) // 3 != wide * wide:  # counted before it is unfolded: a few bytes can say a lot
        return None
    pixels = b"".join(data[i + 1:i + 3] * (data[i] + 1) for i in range(0, len(data), 3))
    colours: dict[int, bytes] = {}
    rows = []
    middle = (wide - 1) / 2
    for y, row in enumerate(struct.iter_unpack(f"<{wide}H", pixels)):
        half = max(wide * wide / 4 - (y - middle) ** 2, 0) ** 0.5
        left = max(round(middle - half), 0)
        line = bytearray(b"\x00" + bytes(4 * wide))
        for x in range(left, wide - left):
            c = row[x]
            made = colours.get(c)
            if made is None:
                r, g, b = c >> 11, c >> 5 & 63, c & 31
                made = colours[c] = bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2, 255))
            line[1 + 4 * x:5 + 4 * x] = made
        rows.append(bytes(line))
    return png.file((wide, wide), 8, png.RGBA, zlib.compress(b"".join(rows), 6))
