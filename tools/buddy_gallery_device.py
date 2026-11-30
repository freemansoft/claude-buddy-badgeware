"""Runs on the badge (tools/buddy_gallery.py sends it with mpremote):
shows the buddy on the real screen, to judge it by eye.

    page 1      all six states side by side, first frame, at half size
    pages 2-7   one state at full size, animated, beside sample text,
                roughly where the app would put it
    DOWN / UP   next / previous page
    C           stop; tools/buddy_gallery.py then restarts the badge

Reads what the app ships, /system/apps/claude_buddy/buddy_art/
(<model>_<state>.png frame strips and <model>.json timing), so install
the app first. Prints a GALLERY line with the RAM the frames take.
Only the Tufty has a buddy; on a Badger it says so and stops. The
pages animate whatever the power source: this is for looking, not for
battery life.
"""

import gc
import json
import os
import sys
import time

import badgeware  # noqa: F401 - sets up badge, screen, display, font, color, image

APP_DIR = "/system/apps/claude_buddy"
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from buddy_profile import PROFILES  # noqa: E402
from buddy_view import _color, _face  # noqa: E402

STATES = ("sleep", "idle", "busy", "attention", "celebrate", "dizzy")
TITLES = {"sleep": "No sessions", "idle": "Idle", "busy": "Working", "attention": "Allow Bash?",
          "celebrate": "Approved Bash", "dizzy": "Shaken"}
SAMPLE = ("Claude's latest reply, wrapped", "beside the buddy so you can", "judge the balance.")
PAD = 4

profile = PROFILES[badge.model]
badge.mode(profile.mode())
fg = _color(profile.theme["fg"])
bg = _color(profile.theme["bg"])
title_pen = _color(profile.theme["title"])
body_face = _face(profile.fonts[2])
title_face = _face(profile.fonts[1])


def _has_art():
    try:
        os.stat("{}/buddy_art/{}.json".format(APP_DIR, badge.model))
        return True
    except OSError:
        return False


art = {}
timing = {}
size = 0


def load_art():
    global size
    gc.collect()
    free = gc.mem_free()
    with open("{}/buddy_art/{}.json".format(APP_DIR, badge.model)) as f:
        timing.update(json.load(f))
    for state in STATES:
        art[state] = image.load("{}/buddy_art/{}_{}.png".format(APP_DIR, badge.model, state)).spritesheet(
            timing[state]["frames"], 1)
    gc.collect()
    size = profile.buddy.size
    print("GALLERY {} states, {} frames, drawn at {} px, {} bytes of RAM".format(
        len(art), sum(timing[s]["frames"] for s in STATES), size, free - gc.mem_free()))


def text(face, s, x, y):
    screen.font = face.font
    if face.size:
        screen.text(s, int(x), int(y), font_size=face.size)
    else:
        screen.text(s, int(x), int(y))


def overview():
    """All six, scaled to half size or smaller so they fit in a row
    with gaps between. Every other label sits a line lower, so long
    names don't run into each other."""
    n = len(STATES)
    thumb = min(size // 2, (screen.width - (n + 1) * PAD) // n)
    gap = (screen.width - thumb * n) // (n + 1)
    y = (screen.height - thumb) // 2
    for i, state in enumerate(STATES):
        x = gap + i * (thumb + gap)
        screen.blit(art[state].sprite(timing[state]["seq"][0], 0), rect(x, y, thumb, thumb))
        screen.pen = fg
        text(body_face, state, x, y + thumb + PAD + (i % 2) * body_face.height)


def one(state):
    """A title and sample text on the left, the buddy at full size on
    the right, as the app might lay out a status screen."""
    screen.pen = title_pen
    text(title_face, TITLES[state], PAD, PAD)
    screen.pen = fg
    for i, line in enumerate(SAMPLE):
        text(body_face, line, PAD, PAD + title_face.height + 6 + i * body_face.height)
    text(body_face, state, PAD, screen.height - body_face.height - PAD)
    buddy(state, 0)


def buddy(state, step):
    """Frame ``step`` of the state's playback order, at full size."""
    x = screen.width - size - PAD
    y = (screen.height - size) // 2
    seq = timing[state]["seq"]
    screen.pen = bg
    screen.rectangle(x, y, size, size)
    screen.blit(art[state].sprite(seq[step % len(seq)], 0), rect(x, y, size, size))


def draw(page):
    screen.antialias = image.OFF  # square pixels, as the app draws them
    screen.pen = bg
    screen.clear()
    if page == 0:
        overview()
    else:
        one(STATES[page - 1])
    display.update()
    busy = getattr(display, "busy", None)
    while callable(busy) and busy():
        time.sleep_ms(10)


def main():
    if not _has_art():
        print("GALLERY no buddy pictures for the {} (only the Tufty has a buddy)".format(badge.model))
        return
    load_art()
    page = 0
    pages = 1 + len(STATES)
    draw(page)
    step, due = 0, None
    while True:
        badge.poll()
        if badge.pressed(BUTTON_C):
            print("GALLERY done")
            return
        move = 1 if badge.pressed(BUTTON_DOWN) else -1 if badge.pressed(BUTTON_UP) else 0
        if move:
            page = (page + move) % pages
            draw(page)
            step, due = 0, None
        elif page and timing[STATES[page - 1]]["ms"]:
            state = STATES[page - 1]
            now = time.ticks_ms()
            if due is None:
                due = time.ticks_add(now, timing[state]["ms"])
            elif time.ticks_diff(now, due) >= 0:
                step += 1
                due = time.ticks_add(now, timing[state]["ms"])
                buddy(state, step)
                display.update()
            time.sleep_ms(10)
        else:
            time.sleep_ms(20)


main()
