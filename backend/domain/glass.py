"""What shows on the glass, as the device sends it: every pixel of 16 bits, equal ones in a row told once ([how many - 1,
low byte, high byte]). Here it becomes a PNG, with everything outside the round glass transparent."""

from __future__ import annotations

import struct
import zlib


def png(data: bytes, wide: int) -> bytes | None:
    """None: it is not a square of `wide` pixels."""
    if len(data) % 3 or not 16 <= wide <= 466:
        return None
    pixels = b"".join(data[i + 1:i + 3] * (data[i] + 1) for i in range(0, len(data), 3))
    if len(pixels) != wide * wide * 2:
        return None
    colors: dict[int, bytes] = {}
    rows = []
    middle = (wide - 1) / 2
    for y, row in enumerate(struct.iter_unpack(f"<{wide}H", pixels)):
        half = max(wide * wide / 4 - (y - middle) ** 2, 0) ** 0.5
        left = max(round(middle - half), 0)
        line = bytearray(b"\x00" + bytes(4 * wide))
        for x in range(left, wide - left):
            c = row[x]
            made = colors.get(c)
            if made is None:
                r, g, b = c >> 11, c >> 5 & 63, c & 31
                made = colors[c] = bytes((r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2, 255))
            line[1 + 4 * x:5 + 4 * x] = made
        rows.append(bytes(line))

    def block(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", struct.pack(">IIBBBBB", wide, wide, 8, 6, 0, 0, 0))
            + block(b"IDAT", zlib.compress(b"".join(rows), 6)) + block(b"IEND", b""))
