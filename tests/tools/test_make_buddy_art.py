"""Host tests for tools/make_buddy_art.py and the images it writes to
apps/claude_buddy/buddy_art/."""

import unittest

import support  # noqa: F401 - puts tools/ on sys.path

import make_buddy_art as art


def decode(data):
    """Rows of (r, g, b, a) from an RGBA PNG."""
    return art.read_png(data)


def columns(rows, colour=None):
    """(first, last) column with any visible pixel, or any pixel of
    ``colour``."""
    cols = [x for x in range(len(rows[0]))
            if any(row[x] == colour if colour else row[x][3] for row in rows)]
    return cols[0], cols[-1]


class ArtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = art.build()  # about 2 s: render once for all the tests

    def test_one_image_per_badge_and_state(self):
        self.assertEqual(len(self.files), len(art.BADGES) * len(art.STATES))
        for badge, spec in art.BADGES.items():
            for state in art.STATES:
                rows = decode(self.files[art.filename(badge, state)])
                self.assertEqual((len(rows[0]), len(rows)), (spec["size"], spec["size"]))

    def test_every_state_has_the_same_body(self):
        # The marks (z, the sweat drop, !, hearts, x) move about, but the
        # blob itself stays put, so the buddy doesn't jump between states.
        for badge in art.BADGES:
            bodies = {state: columns(decode(self.files[art.filename(badge, state)]), art.OUTLINE)
                      for state in art.STATES}
            self.assertEqual(len(set(bodies.values())), 1, (badge, bodies))

    def test_pixel_art_is_scaled_up_whole(self):
        # Each source pixel is a solid k x k block: no blur from scaling.
        for badge, spec in art.BADGES.items():
            k = spec["size"] // art.SOURCE
            self.assertEqual(k * art.SOURCE, spec["size"])
            for state in art.STATES:
                rows = decode(self.files[art.filename(badge, state)])
                small = art.frame(state)
                for y, row in enumerate(rows):
                    for x, pixel in enumerate(row):
                        self.assertEqual(pixel, small[y // k][x // k], (state, x, y))

    def test_source_keeps_its_licence(self):
        # The frames come from build-with-claude under Apache-2.0.
        self.assertIn("Apache License", (art.SRC / "LICENSE").read_text())
        self.assertIn("MAS Event + Design", (art.SRC / "NOTICE").read_text())
        for name in art.FRAMES.values():
            self.assertTrue((art.SRC / name).is_file(), name)

    def test_denied_is_drawn_from_idle(self):
        denied, idle = art.frame("denied"), art.source("idle_2.png")
        self.assertNotEqual(denied, idle)
        self.assertEqual(denied[25:], idle[25:])  # the same body and feet

    def test_only_the_tufty_has_a_buddy(self):
        # The Badger's e-ink has none (docs/buddies.md).
        self.assertEqual(list(art.BADGES), ["tufty"])
        self.assertEqual(sorted(p.name for p in art.OUT.iterdir()),
                         sorted(art.filename("tufty", state) for state in art.STATES))

    def test_background_is_transparent(self):
        for name, data in self.files.items():
            rows = decode(data)
            self.assertEqual(rows[0][0][3], 0, name)
            self.assertEqual(rows[-1][-1][3], 0, name)

    def test_states_differ(self):
        for badge in art.BADGES:
            images = {self.files[art.filename(badge, state)] for state in art.STATES}
            self.assertEqual(len(images), len(art.STATES))

    def test_unknown_state_is_an_error(self):
        with self.assertRaises(ValueError):
            art.frame("dizzy")

    def test_app_images_are_up_to_date(self):
        for name, data in self.files.items():
            self.assertEqual((art.OUT / name).read_bytes(), data, "run python3 tools/make_buddy_art.py")


if __name__ == "__main__":
    unittest.main()
