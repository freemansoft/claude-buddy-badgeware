"""Host-side tests for the repaint policy and paging (buddy_painter)."""

import json
import unittest

import support  # noqa: F401 - puts apps/claude_buddy on sys.path

import buddy_model as bm
from buddy_painter import Painter

SETTLE = 300
INTERVAL = 15000


class FakeView:
    def __init__(self, pages=1):
        self.pages = pages
        self.draws = []
        self.animating = False  # set by the painter
        self.frame_due = False  # what animate() answers
        self.animate_calls = []

    def page_count(self, scr):
        return self.pages

    def draw(self, scr, page):
        self.draws.append((scr, page))

    def animate(self, now):
        self.animate_calls.append(now)
        return self.frame_due


def line(obj):
    return (json.dumps(obj) + "\n").encode()


class PainterTest(unittest.TestCase):
    def setUp(self):
        self.view = FakeView()
        self.busy = False
        self.presented = 0
        self.painter = Painter(self.view, present=self.present, busy=lambda: self.busy,
                               settle_ms=SETTLE, status_interval_ms=INTERVAL)
        self.model = bm.BuddyModel("Claude_X")
        self.model.on_connect(0)
        self.model.handle_line(line({"total": 1, "running": 1, "waiting": 0, "msg": "a"}), 0)

    def present(self):
        self.presented += 1

    def tick(self, now):
        return self.painter.tick(self.model.screen(now), now)

    def heartbeat(self, now, **fields):
        base = {"total": 1, "running": 1, "waiting": 0, "msg": "a"}
        base.update(fields)
        self.model.handle_line(line(base), now)

    def test_first_paint_after_settle(self):
        self.assertFalse(self.tick(0))
        self.assertFalse(self.tick(SETTLE - 1))
        self.assertTrue(self.tick(SETTLE))
        self.assertEqual(self.presented, 1)

    def test_eink_never_animates(self):
        from buddy_profile import BADGER

        for usb in (False, True):
            self.painter.set_refresh(BADGER.refresh(usb))
            self.assertFalse(self.view.animating)
        self.view.frame_due = True
        for t in range(0, 20000, 100):
            self.tick(t)
        self.assertEqual(self.view.animate_calls, [])

    def test_dizzy_on_battery_repaints_after_settle_and_animates(self):
        # The Tufty on battery (e-ink timings): a shake repaints at once,
        # not after the status throttle, and the dizzy buddy moves until
        # it is over; then nothing animates again.
        self.tick(0)
        self.assertTrue(self.tick(SETTLE))
        self.assertFalse(self.view.animating)
        self.model.dizzy = True
        self.assertFalse(self.tick(1000))  # settling
        self.assertTrue(self.tick(1000 + SETTLE))  # long before INTERVAL
        self.assertTrue(self.view.animating)
        self.view.frame_due = True
        presented = self.presented
        self.assertFalse(self.tick(1400))
        self.assertEqual(self.presented, presented + 1)  # a frame was shown
        self.model.dizzy = False
        self.tick(2000)
        self.assertTrue(self.tick(2000 + SETTLE))
        self.assertFalse(self.view.animating)
        calls = len(self.view.animate_calls)
        for t in range(2400, 6000, 100):
            self.tick(t)
        self.assertEqual(len(self.view.animate_calls), calls)

    def test_no_repaint_without_change(self):
        self.tick(0)
        self.tick(SETTLE)
        for t in range(SETTLE, 60000, 1000):
            self.heartbeat(t)
            self.assertFalse(self.tick(t))
        self.assertEqual(self.presented, 1)

    def test_status_change_is_throttled(self):
        self.tick(0)
        self.tick(SETTLE)
        self.heartbeat(1000, msg="b")
        self.assertFalse(self.tick(1000 + SETTLE))
        self.assertFalse(self.tick(SETTLE + INTERVAL - 1))
        self.assertTrue(self.tick(SETTLE + INTERVAL))

    def test_prompt_is_not_throttled(self):
        self.tick(0)
        self.tick(SETTLE)
        self.heartbeat(1000, waiting=1, prompt={"id": "r1", "tool": "Bash", "hint": "ls"})
        self.tick(1000)
        self.assertTrue(self.tick(1000 + SETTLE))

    def test_waits_while_display_busy(self):
        self.tick(0)
        self.busy = True
        self.assertFalse(self.tick(SETTLE))
        self.busy = False
        self.assertTrue(self.tick(SETTLE + 20))

    def test_hold_delays_paint(self):
        self.tick(0)
        self.tick(SETTLE)
        self.heartbeat(1000, waiting=1, prompt={"id": "r1", "tool": "Bash", "hint": "ls"})
        self.painter.hold(1000, 1000)
        self.assertFalse(self.tick(1500))
        self.tick(2000)
        self.assertTrue(self.tick(2000 + SETTLE))

    def test_usb_change_repaints_after_settle_not_throttle(self):
        self.tick(0)
        self.tick(SETTLE)
        self.model.set_usb(True)
        self.tick(1000)
        self.assertTrue(self.tick(1000 + SETTLE))
        self.assertEqual(self.presented, 2)

    def test_answerable_doc_only_once_prompt_is_on_panel(self):
        r1 = {"id": "r1", "tool": "Bash", "hint": "ls"}
        self.tick(0)
        self.tick(SETTLE)
        self.assertIsNone(self.painter.answerable_doc())  # status screen
        self.heartbeat(1000, waiting=1, prompt=r1)
        self.tick(1000)
        self.assertIsNone(self.painter.answerable_doc())  # not drawn yet
        self.tick(1000 + SETTLE)
        self.assertEqual(self.painter.answerable_doc(), "p:r1")
        self.busy = True
        self.assertIsNone(self.painter.answerable_doc())  # mid-refresh
        self.busy = False
        # A newer prompt arrives: the panel still shows r1, so A/B
        # can't answer r2 until it's drawn (BuddyModel refuses).
        self.heartbeat(2000, waiting=1, prompt=dict(r1, id="r2"))
        self.assertEqual(self.painter.answerable_doc(), "p:r1")
        self.assertIsNone(
            self.model.permission_message(True, 2000, self.painter.answerable_doc())
        )

    def test_no_throttle_after_ticks_wrap(self):
        self.tick(0)
        self.tick(SETTLE)
        # After ~6 days without a paint, ticks_diff(now, last) goes
        # negative on MicroPython; that must not defer the repaint.
        self.painter.last_paint_ms = 10**9
        self.heartbeat(1000, msg="b")
        self.tick(1000)
        self.assertTrue(self.tick(1000 + SETTLE))

    def test_battery_and_tokens_ride_along(self):
        self.tick(0)
        self.tick(SETTLE)
        self.model.set_battery(40, usb=False)
        self.heartbeat(1000, tokens_today=12345)
        # Past both the throttle and the settle delay: a real change would
        # have painted by now.
        for t in (1000, 1000 + INTERVAL, 1000 + INTERVAL + SETTLE, 1000 + 2 * INTERVAL):
            self.assertFalse(self.tick(t), t)
        self.assertEqual(self.presented, 1)


class LivePainterTest(unittest.TestCase):
    """The Tufty on USB power: every change paints at once, passengers
    included. Uses PainterTest's set-up and helpers."""

    setUp_eink = PainterTest.setUp
    present = PainterTest.present
    tick = PainterTest.tick
    heartbeat = PainterTest.heartbeat

    def setUp(self):
        from buddy_profile import LIVE_REFRESH

        self.setUp_eink()
        self.model.set_battery(80, usb=True)
        self.painter.set_refresh(LIVE_REFRESH)

    def test_buddy_animates_only_while_live(self):
        from buddy_profile import EINK_REFRESH

        self.assertTrue(self.view.animating)
        self.assertTrue(self.tick(0))  # the screen itself
        self.view.frame_due = True
        for t in (100, 200, 300):
            self.assertFalse(self.tick(t), t)  # a frame isn't a repaint
        self.assertEqual(self.presented, 4)  # but it is pushed to the screen
        self.assertEqual(len(self.view.draws), 1)  # the text wasn't redrawn
        # Unplugged: no more frames, whatever the view would draw.
        self.model.set_battery(80, usb=False)
        self.painter.set_refresh(EINK_REFRESH)
        self.assertFalse(self.view.animating)
        calls = len(self.view.animate_calls)
        for t in range(400, 5000, 100):
            self.tick(t)
        self.assertEqual(len(self.view.animate_calls), calls)

    def test_no_frame_before_the_first_paint(self):
        self.view.frame_due = True
        self.painter.hold(0, 1000)  # nothing painted yet
        self.assertFalse(self.tick(0))
        self.assertEqual(self.view.animate_calls, [])

    def test_first_paint_is_immediate(self):
        self.assertTrue(self.tick(0))

    def test_status_change_paints_at_once(self):
        self.tick(0)
        self.heartbeat(1000, msg="b")
        self.assertTrue(self.tick(1000))

    def test_tokens_paint_at_once(self):
        self.tick(0)
        self.heartbeat(1000, tokens_today=12345)
        self.assertTrue(self.tick(1000))

    def test_identical_heartbeats_still_paint_nothing(self):
        self.tick(0)
        for t in range(100, 10000, 100):  # Desktop's ~100 ms heartbeats
            self.heartbeat(t)
            self.assertFalse(self.tick(t), t)
        self.assertEqual(self.presented, 1)

    def test_unplugged_passengers_ride_along_again(self):
        from buddy_profile import EINK_REFRESH

        self.tick(0)
        # Unplugging is urgent: one repaint after the e-ink settle delay.
        self.model.set_battery(80, usb=False)
        self.painter.set_refresh(EINK_REFRESH)
        self.tick(1000)
        self.assertTrue(self.tick(1000 + SETTLE))
        presented = self.presented
        # Now tokens ride along, as on the Badger.
        self.heartbeat(2000, tokens_today=999)
        for t in (2000, 2000 + SETTLE, 2000 + INTERVAL + SETTLE):
            self.assertFalse(self.tick(t), t)
        self.assertEqual(self.presented, presented)


class PagingPolicyTest(unittest.TestCase):
    def setUp(self):
        self.view = FakeView(pages=3)
        self.painter = Painter(self.view, present=lambda: None, busy=lambda: False,
                               settle_ms=SETTLE, status_interval_ms=INTERVAL)
        self.model = bm.BuddyModel("Claude_X")
        self.model.on_connect(0)
        self.prompt("r1", 0)
        self.paint(0)

    def prompt(self, pid, now, hint="ls"):
        self.model.handle_line(line({"total": 1, "running": 1, "waiting": 1, "msg": "a",
                                     "prompt": {"id": pid, "tool": "Bash", "hint": hint}}), now)

    def paint(self, now):
        scr = self.model.screen(now)
        self.painter.tick(scr, now)
        return self.painter.tick(scr, now + SETTLE)

    def test_turn_pages_and_clamp(self):
        scr = self.model.screen(0)
        self.assertFalse(self.painter.turn(scr, -1))  # already first
        self.assertTrue(self.painter.turn(scr, 1))
        self.assertTrue(self.painter.turn(scr, 1))
        self.assertFalse(self.painter.turn(scr, 1))  # already last
        self.assertEqual(self.painter.page, 2)

    def test_page_turn_repaints_without_throttle(self):
        # A status screen (prompts are always urgent, so they'd repaint
        # anyway): a page turn must still skip the 15 s status throttle.
        self.model.handle_line(line({"total": 1, "running": 1, "waiting": 0, "msg": "a"}), 500)
        self.paint(500)  # status screen on the panel; throttle starts
        scr = self.model.screen(1000)
        self.assertEqual(scr[bm.S_KIND], bm.KIND_STATUS)
        self.painter.turn(scr, 1)
        self.painter.tick(scr, 1000)
        self.assertTrue(self.painter.tick(scr, 1000 + SETTLE))
        self.assertEqual(self.view.draws[-1][1], 1)

    def test_new_prompt_resets_to_first_page(self):
        self.painter.turn(self.model.screen(0), 2)
        self.prompt("r2", 1000)
        self.paint(1000)
        self.assertEqual(self.painter.page, 0)

    def test_status_update_keeps_page(self):
        self.model.handle_line(line({"evt": "turn", "role": "assistant",
                                     "content": [{"type": "text", "text": "long reply"}]}), 0)
        self.model.handle_line(line({"total": 1, "running": 1, "waiting": 0, "msg": "a"}), 0)
        self.paint(0)
        self.painter.turn(self.model.screen(0), 2)
        self.model.handle_line(line({"total": 1, "running": 0, "waiting": 0, "msg": "b",
                                     "entries": ["10:42 git push"]}), 5000)
        self.paint(5000)
        self.assertEqual(self.painter.page, 2)

    def test_page_clamped_when_content_shrinks(self):
        self.painter.turn(self.model.screen(0), 2)
        self.view.pages = 2
        self.paint(1000)
        self.assertEqual(self.painter.page, 1)


if __name__ == "__main__":
    unittest.main()
