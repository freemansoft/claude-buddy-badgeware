"""Host tests for tools/make_buddy_art.py and the frame strips and
timing it writes to apps/claude_buddy/buddy_art/."""

import json
import unittest

import support  # noqa: F401 - puts tools/ on sys.path

import make_buddy_art as art

OUTLINE = (0x6E, 0x2F, 0x1E, 255)  # the Core2 pet's outline colour


def decode(data):
    """Rows of (r, g, b, a) from an RGBA PNG."""
    return art.read_png(data)


def columns(rows, colour):
    """(first, last) column with any pixel of ``colour``."""
    cols = [x for x in range(len(rows[0])) if any(row[x] == colour for row in rows)]
    return cols[0], cols[-1]


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = art.build()
        cls.timing = json.loads(cls.files[art.timing_name("tufty")])

    def strip(self, state):
        return decode(self.files[art.filename("tufty", state)])

    def test_one_strip_per_state_and_a_timing_file(self):
        self.assertEqual(sorted(self.files),
                         sorted([art.filename("tufty", state) for state in art.STATES] + [art.timing_name("tufty")]))
        for state in art.STATES:
            rows = self.strip(state)
            frames = self.timing[state]["frames"]
            self.assertEqual((len(rows[0]), len(rows)), (frames * art.SOURCE, art.SOURCE), state)

    def test_timing_follows_the_core2_manifest(self):
        states = art.manifest()["states"]
        for state in art.STATES:
            spec = states[art.ANIMATIONS[state]]
            self.assertEqual(self.timing[state],
                             {"frames": len(spec["frames"]), "ms": spec["frame_ms"], "seq": spec["seq"]})
            self.assertTrue(all(0 <= i < self.timing[state]["frames"] for i in self.timing[state]["seq"]))

    def test_frames_are_the_core2_frames_unchanged(self):
        for state in art.STATES:
            rows = self.strip(state)
            names = art.manifest()["states"][art.ANIMATIONS[state]]["frames"]
            for i, name in enumerate(names):
                frame = [row[i * art.SOURCE:(i + 1) * art.SOURCE] for row in rows]
                self.assertEqual(frame, art.source(name), (state, name))

    def test_every_frame_has_the_same_body(self):
        # The marks (z, the sweat drop, !, hearts) move about and the
        # body may bob, but it never changes width, so the buddy keeps
        # the same room on screen.
        widths = set()
        for state in art.STATES:
            for i in range(self.timing[state]["frames"]):
                first, last = columns(art.frame(state, i), OUTLINE)
                widths.add(last - first)
        self.assertEqual(len(widths), 1, widths)

    def test_drawn_size_is_a_whole_multiple(self):
        # The app scales 32 px frames to this size; a whole multiple
        # keeps every pixel square.
        for spec in art.BADGES.values():
            self.assertEqual(spec["size"] % art.SOURCE, 0)

    def test_preview_scales_pixel_for_pixel(self):
        k = art.BADGES["tufty"]["size"] // art.SOURCE
        rows, small = art.render("idle", "tufty"), art.frame("idle")
        for y, row in enumerate(rows):
            for x, pixel in enumerate(row):
                self.assertEqual(pixel, small[y // k][x // k], (x, y))

    def test_only_the_tufty_has_a_buddy(self):
        # The Badger's e-ink has none (docs/buddies.md).
        self.assertEqual(list(art.BADGES), ["tufty"])
        self.assertEqual(sorted(p.name for p in art.OUT.iterdir()), sorted(self.files))

    def test_background_is_transparent(self):
        for state in art.STATES:
            rows = self.strip(state)
            self.assertEqual(rows[-1][0][3], 0, state)
            self.assertEqual(rows[-1][-1][3], 0, state)

    def test_source_frames_are_in_the_repo(self):
        for state in art.STATES:
            for name in art.manifest()["states"][art.ANIMATIONS[state]]["frames"]:
                self.assertTrue((art.SRC / name).is_file(), name)

    def test_dizzy_is_drawn_for_later(self):
        # No motion sensor yet, so the app never shows it; kept for an
        # accelerometer demo.
        self.assertIn("dizzy", art.STATES)
        self.assertEqual(self.timing["dizzy"]["frames"], 4)

    def test_unknown_state_is_an_error(self):
        with self.assertRaises(ValueError):
            art.frames("wobbly")

    def test_app_files_are_up_to_date(self):
        for name, data in self.files.items():
            self.assertEqual((art.OUT / name).read_bytes(), data, "run python3 tools/make_buddy_art.py")


if __name__ == "__main__":
    unittest.main()
