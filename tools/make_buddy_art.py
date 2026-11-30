#!/usr/bin/env python3
"""Make the buddy's pictures: one still PNG per state, for the Tufty.

    python3 tools/make_buddy_art.py            write apps/claude_buddy/buddy_art/
    python3 tools/make_buddy_art.py --check    fail if those files are out of date
    python3 tools/make_buddy_art.py --sheet DIR
                                               also write sheet_<badge>.png previews

The buddy is the Core2 Buddy's "blob" pet from
moremas/build-with-claude, by this repo's author: 32x32 pixel-art
frames, copied unchanged into tools/buddy_art_src/blob/ and under this repo's MIT licence. This
picks one frame per state and scales it up 3x, pixel for pixel, to the
Tufty's 96 px:

    sleep      sleep_0     eyes closed, "z" above
    idle       idle_0      round eyes, small smile
    busy       busy_0      a sweat drop, the antenna spark bright
    attention  attention_0 wide eyes, "o" mouth, "!" beside
    celebrate  heart_1     happy eyes, grin, hearts
    denied     (new)       flat eyes, straight mouth, an "x" beside:
                           noted, not sad

The Core2 pet has no denied frame; it is drawn here from idle_2 (whose
eyes are already flat lines), in the pet's own palette.

Only the Tufty has a buddy (BADGES). The Badger's e-ink has none; see
docs/buddies.md for why. Pixels outside the blob stay transparent, so
the pictures sit on the screen's background.

Standard library only (zlib + struct), like tools/make_icon.py.
"""

import argparse
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "buddy_art_src" / "blob"
OUT = ROOT / "apps" / "claude_buddy" / "buddy_art"
STATES = ("sleep", "idle", "busy", "attention", "celebrate", "denied")
SOURCE = 32  # the Core2 frames' size

# The Core2 frame for each state; denied is drawn by denied().
FRAMES = {
    "sleep": "sleep_0.png",
    "idle": "idle_0.png",
    "busy": "busy_0.png",
    "attention": "attention_0.png",
    "celebrate": "heart_1.png",
}

# Per badge with a buddy: picture size in pixels, a whole multiple of
# SOURCE. The Badger has none (docs/buddies.md).
BADGES = {"tufty": {"size": 96}}

# Colours from the Core2 pet's palette (its manifest.json).
OUTLINE = (0x6E, 0x2F, 0x1E, 255)
BODY = (0xD9, 0x77, 0x57, 255)
INK = (0x1A, 0x11, 0x10, 255)  # eyes and mouth
SOFT = (0xC9, 0xD6, 0xFF, 255)  # its sleep "z"; neutral for the "x"


# -- PNG ---------------------------------------------------------------------------


def read_png(data):
    """Rows of (r, g, b, a) from an 8-bit RGBA PNG, any filter."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    width, height, depth, kind = struct.unpack(">IIBB", data[16:26])
    if (depth, kind) != (8, 6):
        raise ValueError("only 8-bit RGBA PNGs are supported")
    idat, i = b"", 8
    while i < len(data):
        (length,) = struct.unpack(">I", data[i:i + 4])
        if data[i + 4:i + 8] == b"IDAT":
            idat += data[i + 8:i + 8 + length]
        i += 12 + length
    raw = zlib.decompress(idat)
    stride = 4 * width
    prev = bytearray(stride)
    rows = []
    for y in range(height):
        start = y * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for x in range(stride):
            a = line[x - 4] if x >= 4 else 0
            b = prev[x]
            c = prev[x - 4] if x >= 4 else 0
            if kind == 1:
                line[x] = (line[x] + a) & 255
            elif kind == 2:
                line[x] = (line[x] + b) & 255
            elif kind == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif kind == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append([tuple(line[4 * x:4 * x + 4]) for x in range(width)])
        prev = line
    return rows


def png(rows):
    """An RGBA PNG of ``rows`` (as tools/make_icon.py writes)."""
    height, width = len(rows), len(rows[0])
    raw = bytearray()
    for row in rows:
        raw.append(0)  # filter: none
        for pixel in row:
            raw.extend(pixel)

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# -- the buddy -------------------------------------------------------------------


def source(name):
    return read_png((SRC / name).read_bytes())


def denied():
    """idle_2 (flat eyes) with a straight mouth and an "x" where
    attention's "!" is."""
    rows = [list(row) for row in source("idle_2.png")]
    for x, y in ((14, 22), (17, 22), (15, 23), (16, 23)):  # the smile
        rows[y][x] = BODY
    for x in range(14, 18):
        rows[22][x] = INK
    for i in range(5):
        rows[3 + i][2 + i] = SOFT
        rows[3 + i][6 - i] = SOFT
    return rows


def frame(state):
    """The 32x32 frame for ``state``."""
    if state == "denied":
        return denied()
    if state not in FRAMES:
        raise ValueError("unknown state: {}".format(state))
    return source(FRAMES[state])


def scale(rows, k):
    """Each pixel as a k x k block: crisp pixel art, no blur."""
    return [[pixel for pixel in row for _ in range(k)] for row in rows for _ in range(k)]


def render(state, badge):
    """Rows of (r, g, b, a) for ``state`` on ``badge``."""
    return scale(frame(state), BADGES[badge]["size"] // SOURCE)


def filename(badge, state):
    return "{}_{}.png".format(badge, state)


def sheet(images, background, gap=16):
    """The images side by side on ``background``, for previews."""
    height = max(len(i) for i in images) + 2 * gap
    width = sum(len(i[0]) for i in images) + gap * (len(images) + 1)
    out = [[background + (255,)] * width for _ in range(height)]
    x = gap
    for image in images:
        for y, row in enumerate(image):
            for dx, (r, g, b, a) in enumerate(row):
                if a:
                    k = a / 255
                    mixed = (int(c * k + bg * (1 - k)) for c, bg in zip((r, g, b), background, strict=True))
                    out[gap + y][x + dx] = (*mixed, 255)
        x += len(image[0]) + gap
    return out


def build():
    """{file name: PNG bytes} for every badge and state."""
    return {filename(badge, state): png(render(state, badge)) for badge in BADGES for state in STATES}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if the PNGs in the app are out of date")
    parser.add_argument("--sheet", metavar="DIR", help="also write preview sheets to DIR")
    args = parser.parse_args()

    files = build()
    if args.check:
        stale = [name for name, data in files.items()
                 if not (OUT / name).is_file() or (OUT / name).read_bytes() != data]
        if stale:
            sys.exit("Out of date: {}. Run python3 tools/make_buddy_art.py".format(", ".join(stale)))
        print("The buddy art matches tools/make_buddy_art.py.")
        return
    OUT.mkdir(exist_ok=True)
    for name, data in files.items():
        (OUT / name).write_bytes(data)
    print("Wrote {} images to {}".format(len(files), OUT.relative_to(ROOT)))
    if args.sheet:
        folder = Path(args.sheet)
        folder.mkdir(parents=True, exist_ok=True)
        for badge, background in (("tufty", (0x14, 0x1E, 0x28)),):  # the Tufty's background
            images = [render(state, badge) for state in STATES]
            (folder / "sheet_{}.png".format(badge)).write_bytes(png(sheet(images, background)))
        print("Wrote preview sheets to", folder)


if __name__ == "__main__":
    main()
