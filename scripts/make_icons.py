#!/usr/bin/env python3
"""make_icons.py -- generate extension/icons/{16,48,128}.png with stdlib only.

Draws a rounded blue square with a white "中" glyph rendered from a tiny
bitmap (so no font/PIL dependency). Run: python scripts/make_icons.py
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "extension" / "icons"

# 12x12 bitmap of "中" (1 = white stroke)
GLYPH = [
    "000000000000",
    "000000000000",
    "000001111100",  # placeholder, replaced below
]
# hand-drawn 12x12 "中": outer box rows 2..9, vertical bar col 5-6
GLYPH = [
    "000000000000",
    "000000000000",
    "000111111000",
    "000100001000",
    "000100001000",
    "000100001000",
    "000100001000",
    "000100001000",
    "000111111000",
    "000000001000",  # tail of the vertical bar
    "000000000000",
    "000000000000",
]
# a vertical stroke through the box center: cols 5..6 from row 1 to row 11
for _r in range(0, 12):
    row = list(GLYPH[_r])
    row[5] = "1"
    row[6] = "1"
    GLYPH[_r] = "".join(row)


def png_bytes(size: int) -> bytes:
    """Rasterize at `size` px: rounded blue bg + scaled glyph."""
    bg = (9, 105, 218)      # GitHub accent blue
    fg = (255, 255, 255)
    radius = max(2.0, size * 0.18)

    def in_rounded(x: float, y: float, s: float) -> bool:
        if x < 0 or y < 0 or x >= s or y >= s:
            return False
        cx = min(max(x, radius), s - radius)
        cy = min(max(y, radius), s - radius)
        return (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius

    gw = len(GLYPH[0])
    gh = len(GLYPH)
    # glyph occupies 62% of the icon, centered
    gscale = (size * 0.62) / max(gw, gh)
    gx0 = (size - gw * gscale) / 2
    gy0 = (size - gh * gscale) / 2

    rows = bytearray()
    for y in range(size):
        rows.append(0)  # filter type 0
        for x in range(size):
            px = (0, 0, 0, 0)
            if in_rounded(x + 0.5, y + 0.5, size):
                px = bg + (255,)
                # sample glyph (supersample 2x2 for smooth edges)
                hits = 0
                for sy in (0.25, 0.75):
                    for sx in (0.25, 0.75):
                        gx = int((x + sx - gx0) / gscale)
                        gy = int((y + sy - gy0) / gscale)
                        if 0 <= gy < gh and 0 <= gx < gw and GLYPH[gy][gx] == "1":
                            hits += 1
                if hits == 4:
                    px = fg + (255,)
                elif hits > 0:
                    a = hits / 4.0
                    px = (
                        int(fg[0] * a + bg[0] * (1 - a)),
                        int(fg[1] * a + bg[1] * (1 - a)),
                        int(fg[2] * a + bg[2] * (1 - a)),
                        255,
                    )
            rows.extend(px)

    def chunk(tag: bytes, data: bytes) -> bytes:
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    out = b"\x89PNG\r\n\x1a\n"
    out += chunk(b"IHDR", ihdr)
    out += chunk(b"IDAT", zlib.compress(bytes(rows), 9))
    out += chunk(b"IEND", b"")
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for size in (16, 48, 128):
        data = png_bytes(size)
        p = OUT / f"{size}.png"
        p.write_bytes(data)
        print(f"wrote {p.relative_to(ROOT)} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
