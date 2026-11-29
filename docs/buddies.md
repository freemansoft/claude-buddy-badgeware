# The buddy character

A small orange pixel-art blob on the Tufty that shows what Claude is
doing: one still picture per state. Anthropic's reference device shows
an animated pet; this is the badge's own take on that. **The Badger has
no buddy** (see [Not on the Badger](#not-on-the-badger)).

**Status:** the app shows the buddy on the Tufty's connected screens
(see [In the app](#in-the-app)). It was checked on a Tufty 2350: the
pictures with the gallery tool on 2026-11-23, the app on 2026-11-24
(see [Results](#results)). On 2026-11-29 the pictures were replaced by
the Core2 Buddy's pixel-art blob; those haven't been seen on a Tufty
yet.

## The character

The "blob" pet of the Core2 Buddy in
[moremas/build-with-claude](https://github.com/moremas/build-with-claude)
(`buddy/device-core2/pet_art/blob/`): a round Claude-orange critter
with an antenna spark, drawn as 32×32 pixel art for animation. It is
an original character, not Anthropic's mascot or any of
claude-desktop-buddy's pets. The badge shows one frame per state, and
the body stays in the same place in every one:

| State     | Core2 frame   | Picture                                   |
| --------- | ------------- | ----------------------------------------- |
| sleep     | `sleep_0`     | Eyes closed, a `z` above                  |
| idle      | `idle_0`      | Round eyes, small smile                   |
| busy      | `busy_0`      | A sweat drop, the antenna spark bright    |
| attention | `attention_0` | Wide eyes, "o" mouth, a yellow `!` beside |
| celebrate | `heart_1`     | Happy eyes, a grin, hearts                |
| denied    | none (new)    | Flat eyes, straight mouth, an `x` beside  |

Denied is neutral on purpose, not sad: denying is often the right
call, and the buddy shouldn't make you feel bad for it. Upstream has
no state for a denial; this one was added so the buddy visibly
answers a deny the way it answers an approval. The Core2 pet has no
denied frame, so `tools/make_buddy_art.py` draws one from `idle_2`
(whose eyes are already flat), in the pet's own colours.

Upstream also has dizzy (shaking the M5Stick) and heart (petting it,
or approving within 5 s). The badges have no motion or touch sensor,
so dizzy isn't used, and heart is used for any approval.

Before 2026-11-29 the Tufty had its own blob, drawn from shapes and
antialiased: gears for busy, `!?` for attention and a party hat for
celebrate. The Core2 art replaced it because it has more detail and
is shared with the Core2 Buddy. The shape-drawn version is in git
history (pull request #20).

## The pictures

The Core2 frames are copied unchanged into
`tools/buddy_art_src/blob/`, with their `manifest.json` (palette and
animation timing). They are under the Apache License 2.0, not this
repo's MIT licence: the folder keeps a copy of that licence and a
`NOTICE` saying where they came from and what is changed. Keep both
if you copy the frames again.

`tools/make_buddy_art.py` picks one frame per state, draws the denied
frame, scales each up 3× pixel for pixel (each source pixel becomes a
solid 3×3 block, no blur) and writes
`apps/claude_buddy/buddy_art/tufty_<state>.png`. Standard library
only. `--sheet DIR` also writes a preview sheet, and `--check` (and a
unit test) fails if the PNGs are out of date. To change the art,
redraw the Core2 frames in build-with-claude (its
`draw_blob_pet.py`), copy them over and run the tool again.

The pictures are 96 px square on a transparent background. The files
are under 0.5 KB each, but each takes about 37 KB of RAM once decoded,
so the app loads only the picture it is showing.

The size was chosen on the Tufty with the earlier art: 128 px looked
too big beside the text, and half that too small. 96 px is also an
exact 3× of the Core2's 32 px.

## Not on the Badger

The Badger's e-ink gets no buddy. Decided on 2026-11-23, after trying
two black-and-white versions at 72 px (previewed on the Mac, never on
a Badger):

- **Solid black body, white face:** read as a figure painted black
  with only its eyes showing, which could offend.
- **Outlined, white body with a black edge:** with no antialiasing,
  thin lines broke up; thickened, they pushed into the marks above the
  head and cut the party hat apart. It never looked as good as the
  colour version.

The Badger keeps its text-only screens, and this work must leave it
**unchanged**: its screens, layout, refreshes and power behaviour.
The only Badger-side changes allowed are in files both badges share
(for example a profile field the Badger sets to "no buddy"). The
Tufty's pictures are copied onto a Badger with the rest of the app
folder (about 5 KB) but never read there. Reopening this is a new
decision, not a bug fix.

## Viewing them on a Tufty

1. Install the app as usual (`python3 tools/install.py`, see the
   README). The pictures go with it; the app doesn't use them yet.
2. With the Tufty back in normal mode, run:

   ```bash
   python3 tools/buddy_gallery.py
   ```

   It stops whatever the Tufty was running and shows:
   - **page 1:** all six states side by side, at half size;
   - **pages 2–7:** each state at full size on the right, beside a
     title and sample text, roughly as the app would lay it out.

   **DOWN** / **UP** turn pages and **C** stops; the Tufty then
   restarts. The terminal shows the pictures' size and RAM.

## Results

**Tufty 2350, 2026-11-23** (firmware v3.1.1): the 96 px pictures look
right beside the text, and the states read clearly. Two rounds of
changes came from seeing them on the screen: smaller (from 128 px) and
bigger feet.

**Tufty 2350, 2026-11-24**, the app connected to Claude Desktop: the
buddy and the text beside it look right. The denied picture was added
that day, approved from a preview sheet on the Mac, then installed
with the app.

Not measured: whether loading a picture when the state changes adds a
noticeable delay or any power draw.

## Why not claude-desktop-buddy's ASCII pets

They were tried first: the 18 pets from
[anthropics/claude-desktop-buddy](https://github.com/anthropics/claude-desktop-buddy)
(MIT), one still pose per state, drawn as text. On a Tufty they were
too hard to read in any font that leaves room for text beside them.
What was learned:

- **The badge fonts are proportional**, so ASCII art only lines up if
  each character is drawn in its own fixed-width cell.
- **Font cells measured on a Tufty:** `sins` and `teatime` 8×12 px,
  `nope` 11×13, MonaSans 12/14/16 px 11×12, 13×14 and 14×16. The pixel
  fonts measure 1 px wider than their `.ppf` files say.
- **Upstream centres each line** on the M5Stick's home screen; keeping
  its padded columns instead put the feet too far left.
- **The firmware's `measure_text` returns floats** (`8.0`).

The work is in closed pull request #19.

## In the app

On the Tufty only: its profile (`buddy_profile.TUFTY.buddy`) names the
pictures and their size, and the Badger's profile has none, so the
Badger's screens are drawn exactly as before. The buddy sits on the
right of the body on connected screens, centred above the bottom row;
the title and text wrap in the space left of it, and the bottom row
(counts, tokens, page marker) keeps the full width. Its state comes
from what the screen already shows (`BuddyModel.buddy_mood`), so it
adds no repaints of its own:

| Screen                                    | State     |
| ----------------------------------------- | --------- |
| No sessions                               | sleep     |
| Connected, or status with nothing running | idle      |
| Status with sessions running              | busy      |
| A prompt, or waiting without one          | attention |
| Answered: approved                        | celebrate |
| Answered: denied                          | denied    |
| Pair with Claude / Disconnected (framed)  | no buddy  |

Busy starts at 1 running session, not upstream's 3, because the
title already changes from "Idle" to "Working" there and the counts
are part of the screen's change key. The state rides at the end of
the screen tuple (`S_MOOD`) as a passenger; a test checks it never
changes while the key stays the same. Only the picture on screen is
loaded (about 37 KB of RAM), when the state changes. Nothing animates.
