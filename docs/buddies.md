# The buddy character

A small orange pixel-art blob on the Tufty that shows what Claude is
doing, animated on USB power and still on battery (except when dizzy
after a shake). Anthropic's
reference device shows an animated pet; this is the badge's own take
on that. **The Badger has
no buddy** (see [Not on the Badger](#not-on-the-badger)).

**Status:** the app shows the buddy on the Tufty's connected screens
(see [In the app](#in-the-app)). It was checked on a Tufty 2350: the
pictures with the gallery tool on 2026-11-23, the app on 2026-11-24
(see [Results](#results)). On 2026-11-29 the pictures were replaced by
the Core2 Buddy's pixel-art blob, and it was animated; that was
checked in the app on a Tufty the same day. On 2026-12-08 a shake
started to make it dizzy, with the optional Multi-Sensor Stick (see
[Shake](#shake)): tried on a Tufty on USB power that day, and on
battery a few days later (before 2026-12-14).

## The character

The "blob" pet of the Core2 Buddy in
[moremas/build-with-claude](https://github.com/moremas/build-with-claude)
(`buddy/device-core2/pet_art/blob/`): a round Claude-orange critter
with an antenna spark, drawn as 32×32 pixel art for animation. It is
an original character, not Anthropic's mascot or any of
claude-desktop-buddy's pets. The badge uses the Core2 animations as
they are, with their frame times; the body keeps the same width in
every frame:

| State     | Core2 animation | Frames | Frame time | What it does                                |
| --------- | --------------- | ------ | ---------- | ------------------------------------------- |
| sleep     | `sleep`         | 3      | 650 ms     | Eyes closed, breathing, a `z` drifting up   |
| idle      | `idle`          | 5      | 220 ms     | Round eyes, small smile; blinks and glances |
| busy      | `busy`          | 4      | 150 ms     | A sweat drop, the antenna spark flickering  |
| attention | `attention`     | 2      | 200 ms     | Wide eyes, "o" mouth, a yellow `!` bouncing |
| celebrate | `heart`         | 3      | 240 ms     | Happy eyes, a grin, hearts rising           |
| dizzy     | `dizzy`         | 4      | 110 ms     | X eyes, wavy mouth, swaying, stars circling |

A deny shows idle. A neutral "denied" picture (flat eyes, an `x`) was
added on 2026-11-24 and dropped on 2026-11-29: the answered screen
never lasts long enough to see it.

Upstream also has dizzy (shaking the M5Stick) and heart (petting it,
or approving within 5 s). The badges have no touch sensor, so heart is
used for any approval. They have no motion sensor either, but
Pimoroni's Multi-Sensor Stick adds one, and with it a shake makes the
Tufty's buddy dizzy (see [Shake](#shake)).

Before 2026-11-29 the Tufty had its own blob, drawn from shapes and
antialiased: gears for busy, `!?` for attention and a party hat for
celebrate. The Core2 art replaced it because it has more detail and
is shared with the Core2 Buddy. The shape-drawn version is in git
history (pull request #20).

## The pictures

The Core2 frames are copied unchanged into
`tools/buddy_art_src/blob/`, with their `manifest.json` (palette and
animation timing). They are by this repo's author, who holds their
copyright, and are under this repo's MIT licence here
(build-with-claude itself is Apache-2.0).

`tools/make_buddy_art.py` writes, for each state, its frames side by
side at 32 px as one strip,
`apps/claude_buddy/buddy_art/tufty_<state>.png`, and every state's
frame count, frame time and playback order (from the Core2
`manifest.json`) to `tufty.json`. Standard library only. `--sheet DIR`
also writes preview sheets at the size they are drawn, and `--check`
(and a unit test) fails if the files are out of date. To change the
art, redraw the Core2 frames in build-with-claude (its
`draw_blob_pet.py`), copy them over and run the tool again.

The app scales the frames up 3× as it draws them, to 96 px, with
antialiasing off, so every source pixel is a solid 3×3 block. Tried on
the Tufty on 2026-11-29 beside the earlier pictures that were scaled
3× on the Mac: they look the same, with antialiasing off or at X4.
A 32 px frame takes about 4 KB of RAM decoded, so a whole state's strip
(at most 5 frames, 20 KB) is less than one 96 px picture (37 KB). The
app keeps only the state on screen loaded. Each frame takes about
0.75 ms to draw.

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
   README). The pictures go with it.
2. With the Tufty back in normal mode, run:

   ```bash
   python3 tools/buddy_gallery.py
   ```

   It stops whatever the Tufty was running and shows:
   - **page 1:** all six states side by side, first frame, at half
     size;
   - **pages 2–7:** each state at full size on the right, animated,
     beside a title and sample text, roughly as the app would lay it
     out. The gallery animates on battery too.

   **DOWN** / **UP** turn pages and **C** stops; the Tufty then
   restarts. The terminal shows the RAM the frames take.

## Results

**Tufty 2350, 2026-11-23** (firmware v3.1.1): the 96 px pictures look
right beside the text, and the states read clearly. Two rounds of
changes came from seeing them on the screen: smaller (from 128 px) and
bigger feet.

**Tufty 2350, 2026-11-24**, the app connected to Claude Desktop: the
buddy and the text beside it look right. The denied picture was added
that day, approved from a preview sheet on the Mac, then installed
with the app.

**Tufty 2350, 2026-11-29**, a test script (not the app): the Core2
frames drawn 3× from 32 px look the same as pictures scaled on the
Mac, with antialiasing off or at X4. All 17 frames together took
69 KB of RAM; drawing one 96 px frame takes about 0.75 ms, and sending
the screen to the LCD 7.4 ms (which Badgeware does every loop anyway).

**Tufty 2350, 2026-11-29**, the app on USB power, connected to Claude
Desktop: the animations look good.

Not measured: the power the animation costs on USB (none is spent on
battery, where it stays still), and whether loading a state's frames
adds a noticeable delay.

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
| Answered: denied                          | idle      |
| Shaken (Multi-Sensor Stick)               | dizzy     |
| Pair with Claude / Disconnected (framed)  | no buddy  |

Busy starts at 1 running session, not upstream's 3, because the
title already changes from "Idle" to "Working" there and the counts
are part of the screen's change key. The state rides at the end of
the screen tuple (`S_MOOD`) as a passenger; a test checks it never
changes while the key stays the same. Only the state on screen is
loaded (at most 20 KB of RAM), when the state changes.

### Animation

While the refresh is live: the Tufty on USB power (`LIVE_REFRESH`).
On battery, only while the buddy is dizzy after a shake (3 s at most,
see [Shake](#shake)). The painter decides in `_animating`, and on
each pass where it has nothing to repaint it asks the view for the
buddy's next frame (`BuddyView.animate`). When one is due, the view
clears and redraws only the buddy's 96 px square, never the text, and
the painter pushes the framebuffer. A frame that repeats in the
playback order isn't redrawn. A frame never counts as a repaint, so
it doesn't change what the painter thinks is on screen.

On battery the buddy otherwise shows each state's first frame and
stays still: unplugging is urgent, so the repaint it causes puts the
first frame back. The Badger never has a live refresh (and has no
buddy).

A new state starts at its first frame. A status repaint mid-animation
keeps the frame on screen, so text updates don't make the buddy jump.

### Shake

With Pimoroni's Multi-Sensor Stick in the Tufty's I2C (Qw/ST) port, a
shake makes the buddy dizzy, over whatever state the screen would
show, on every connected screen. It stays dizzy until the badge has
been held still for 0.3 s, or for 3 s at most, then goes back to the
screen's own state. Only the picture changes: the text stays.

`apps/claude_buddy/buddy_shake.py` copies the Dice Roller's shake
rules and numbers
([dice-badgeware](https://github.com/freemansoft/dice-badgeware)
`game/shake.py`, `devices/motion.py`), so a shake feels the same in
both apps; there it rolls the dice, here the buddy's dizzy lasts as
long as the dice's tumble:

- the stick's LSM6DS3 at I2C address `0x6A`: the accelerometer at 104
  readings a second in high-performance mode, ±8 g, read once per loop
  pass; the gyro is turned off;
- a shake is 3 swings of 2 g or more within 600 ms, after 300 ms
  still (within 0.3 g of 1 g); one long shove is one swing;
- after a shake, the next needs the same stillness first;
- a drop (under 0.3 g for 80 ms) blocks swings until 1 s after it, so
  the landing and bounces can't fake a shake.

The stick is optional. The app looks for it once, at start-up, only on
a badge whose profile sets `shake` (the Tufty: the Badger has no
buddy). No stick, no I2C or another chip at the address means no
shaking, and the app runs as before. If the stick stops answering (it
was unplugged), the app stops reading it until it next opens.

Dizzy is a field of the screen key (`S_DIZZY`) and an urgent change,
so going dizzy and coming out of it repaint within the settle delay on
both power sources (at once on USB, 300 ms on battery), and wake a
dimmed backlight. Not on the pairing screens, which have no buddy.

**On battery** the stick is read in full only while the badge moves:

- after 1 s still (and not dizzy), the app turns the accelerometer
  down to 26 readings a second in low-power mode, and turns on the
  chip's own wake-up detection: a change of 0.5 g or more between two
  of its readings, on any axis, sets a flag that stays set until read;
- the app then reads only that flag, one byte every 100 ms;
- once it is set, the app turns the accelerometer back to 104 readings
  a second and reads it every pass again;
- the stillness before watching still counts, so a shake right after
  waking is recognised; but the swing that woke the chip can be over
  before the first full reading, so a shake on battery can take one
  more swing than on USB.

On USB the stick is always read every pass, exactly as the dice do.
The wake-up settings (`CTRL6_C`, `TAP_CFG`, `WAKE_UP_THS`,
`WAKE_UP_DUR`, `WAKE_UP_SRC`) come from ST's LSM6DS3 and LSM6DS3TR-C
datasheets; the register addresses match Pimoroni's driver in
`vendor/tufty2350/modules/common/lsm6ds3.py`. The stick tried on
2026-12-08 has the LSM6DS3TR-C (`WHO_AM_I` `0x6A`).

How long dizzy lasts is the dice's tumble, not the Core2 Buddy's
own timing, which wasn't checked.

**Tried on a Tufty, 2026-12-08:**

- **The app on USB power:** a shake made the buddy dizzy.
- **Battery watching**, in a test script that ran `buddy_shake` as if
  on battery (on USB, so it could log): it went to watching about 1 s
  after the badge was set down, and the chip's wake-up flag worked
  without its interrupt pin connected. In four rounds of shaking it
  woke every time and recognised the shake 0.2–1.3 s after waking, then
  went back to watching about 0.7 s after dizzy ended. Dizzy lasted
  0.7–2 s, ending when the badge was held still.

**Tried on a Tufty on battery, a few days later (before 2026-12-14):**
the app itself, unplugged. A shake made the buddy dizzy and it
animated, then it went back to its own state once the badge was held
still. A shake also woke a dimmed backlight. No shake seemed to need
an extra swing compared with USB.

Not yet measured: the power the battery watching saves. The host
tests feed the rules made-up readings and a fake I2C bus.
