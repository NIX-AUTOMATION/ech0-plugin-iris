"""A PNG file, put together with the standard library alone."""

from __future__ import annotations

import struct
import zlib

HEAD = b"\x89PNG\r\n\x1a\n"
PALETTE, RGB, RGBA = 3, 2, 6  # how each pixel says its colour


def part(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def file(size: tuple[int, int], bits: int, colour: int, pressed: bytes, *between: bytes) -> bytes:
    """`pressed`: its lines, already compressed. `between`: the parts that go before them."""
    return (HEAD + part(b"IHDR", struct.pack(">IIBBBBB", *size, bits, colour, 0, 0, 0)) + b"".join(between)
            + part(b"IDAT", pressed) + part(b"IEND", b""))


def size_of(data: bytes) -> tuple[int, int] | None:
    """How wide and how high, from its first part. None: it is no PNG."""
    if len(data) < 33 or data[:8] != HEAD or data[12:16] != b"IHDR":
        return None
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
