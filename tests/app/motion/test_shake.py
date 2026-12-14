"""Host tests for shaking the buddy dizzy (buddy_shake): the shake rules,
fed made-up readings, and the Multi-Sensor Stick on a fake I2C bus.

The rules and their tests are the Dice Roller's (dice-badgeware,
tests/app/test_shake.py and test_motion.py). Readings are the size of
the badge's acceleration in g (1.0 at rest), one every 10 ms.
"""

import math
import struct
import unittest

import support  # noqa: F401 - puts apps/claude_buddy on sys.path

import buddy_shake as bs
from buddy_shake import ShakeDetector

STEP = 10


def still(t0, t1, g=1.0):
    return [(t, g) for t in range(t0, t1, STEP)]


def swing(t):
    """One hard swing: a single 2.5 g reading between resting ones."""
    return [(t - STEP, 1.0), (t, 2.5), (t + STEP, 1.0)]


def restless(t0, t1):
    return [(t, 1.4) for t in range(t0, t1, STEP)]


def shakes(*parts, detector=None):
    """Feed the readings in time order; the times a shake was recognised."""
    detector = detector or ShakeDetector()
    readings = sorted({t: g for part in parts for t, g in part}.items())
    return [t for t, g in readings if detector.feed(g, t)]


def drop():
    """Still, then falling (about 0 g) for 200 ms, then the landing and
    two bounces, then resting."""
    return [still(0, 400), still(400, 600, g=0.1), swing(620), swing(700), swing(780), still(800, 1000)]


class ShakeRulesTest(unittest.TestCase):
    def shaken_at_800(self):
        detector = ShakeDetector()
        self.assertEqual(shakes(still(0, 400), swing(500), swing(650), swing(800), detector=detector), [800])
        return detector

    def test_same_numbers_as_the_dice(self):
        self.assertEqual(
            (bs.SWING_G, bs.SWING_END_G, bs.SWINGS, bs.WINDOW_MS, bs.STILL_TOL_G, bs.STILL_MS,
             bs.FALL_G, bs.FALL_MIN_MS, bs.FALL_BLOCK_MS, bs.DIZZY_MAX_MS),
            (2.0, 1.5, 3, 600, 0.3, 300, 0.3, 80, 1000, 3000),
        )

    def test_three_swings_after_stillness_shake_once(self):
        self.assertEqual(shakes(still(0, 400), swing(500), swing(650), swing(800)), [800])

    def test_two_swings_do_not_shake(self):
        self.assertEqual(shakes(still(0, 400), swing(500), swing(650)), [])

    def test_swings_too_far_apart_do_not_shake(self):
        self.assertEqual(shakes(still(0, 400), swing(500), swing(900), swing(1300)), [])

    def test_one_long_push_is_one_swing(self):
        push = still(500, 610, g=2.5)
        self.assertEqual(shakes(still(0, 400), push, swing(700), swing(800)), [800])

    def test_no_shake_before_the_badge_was_still(self):
        self.assertEqual(shakes(swing(0), swing(150), swing(300)), [])

    def test_second_shake_needs_stillness_first(self):
        detector = self.shaken_at_800()
        hard = (900, 1050, 1200)  # swings with no stillness between
        second = shakes([(t, 2.5 if t in hard else g) for t, g in restless(820, 1300)], detector=detector)
        third = shakes(still(1300, 1700), swing(1800), swing(1950), swing(2100), detector=detector)
        self.assertEqual((second, third), ([], [2100]))

    def test_a_drop_and_its_bounces_do_not_shake(self):
        self.assertEqual(shakes(*drop()), [])

    def test_shaking_works_again_after_a_drop(self):
        got = shakes(*drop(), still(1000, 2000), swing(2100), swing(2250), swing(2400))
        self.assertEqual(got, [2400])

    def test_an_up_and_down_shake_counts(self):
        # Shaken along gravity the size is |1 + a|, which passes close to
        # 0 g for a few readings on every stroke; that is not a drop.
        shake = [(t, abs(1 + 2 * math.sin(2 * math.pi * 4 * (t - 400) / 1000))) for t in range(400, 1200, STEP)]
        self.assertGreaterEqual(len(shakes(still(0, 400), shake)), 1)

    def test_not_dizzy_before_a_shake(self):
        self.assertFalse(ShakeDetector().dizzy(0))

    def test_dizzy_until_the_badge_is_still(self):
        detector = self.shaken_at_800()
        self.assertTrue(detector.dizzy(800))
        shakes(restless(820, 1200), detector=detector)
        self.assertTrue(detector.dizzy(1190))
        shakes(still(1200, 1600), detector=detector)  # still for 300 ms by 1500
        self.assertFalse(detector.dizzy(1590))

    def test_dizzy_stops_after_three_seconds(self):
        detector = self.shaken_at_800()
        shakes(restless(820, 3900), detector=detector)
        self.assertTrue(detector.dizzy(3799))
        self.assertFalse(detector.dizzy(3800))


class FakeI2C:
    """The stick on the I2C bus: who it says it is, accelerometer readings
    (x, y, z counts, 4096 to 1 g), and the latched wake-up flag."""

    def __init__(self, who_am_i=0x6A, readings=((0, 0, 4096),), fail=False):
        self.who_am_i = who_am_i
        self.readings = list(readings)
        self.fail = fail
        self.writes = []
        self.reads = 0  # accelerometer reads
        self.wake_reads = 0
        self.woke = False  # the chip saw movement; cleared when read

    def readfrom_mem(self, address, register, size):
        if self.fail:
            raise OSError(5)  # EIO: nothing answered at the address
        assert address == bs.ADDRESS
        if register == 0x0F:
            return bytes([self.who_am_i])
        if register == 0x1B:
            self.wake_reads += 1
            flag, self.woke = self.woke, False
            return bytes([0x08 if flag else 0])
        assert (register, size) == (0x28, 6)
        self.reads += 1
        reading = self.readings.pop(0) if len(self.readings) > 1 else self.readings[0]
        return struct.pack("<hhh", *reading)

    def writeto_mem(self, address, register, data):
        if self.fail:
            raise OSError(5)
        self.writes.append((address, register, bytes(data)))

    def last(self, register):
        """The last value written to ``register``."""
        return [d for _, r, d in self.writes if r == register][-1]


REST = (0, 0, 4096)
HARD = (0, 0, 4096 * 3)


def shaken_once(on_usb=True):
    """A shaker fed 400 ms of rest then three 3 g swings, one reading
    every 10 ms: the shake is recognised at 440. Returns (i2c, shaker,
    results)."""
    i2c = FakeI2C(readings=[REST] * 40 + [HARD, REST] * 3 + [REST])
    shaker = bs.open_shaker(i2c)
    return i2c, shaker, [shaker.poll(t, on_usb) for t in range(0, 460, 10)]


class StickTest(unittest.TestCase):
    def test_the_sticks_address(self):
        self.assertEqual(bs.ADDRESS, 0x6A)

    def test_no_stick_means_no_shaker(self):
        self.assertIsNone(bs.open_shaker(FakeI2C(fail=True)))

    def test_no_i2c_means_no_shaker(self):
        # No machine.I2C on the host (or only test_ble's stand-in): no error.
        self.assertIsNone(bs.open_shaker())

    def test_another_chip_at_the_address_is_not_a_stick(self):
        self.assertIsNone(bs.open_shaker(FakeI2C(who_am_i=0x33)))

    def test_opening_sets_up_the_accelerometer_and_wake_up(self):
        for who_am_i in (0x69, 0x6A):  # LSM6DS3, LSM6DS3TR-C
            with self.subTest(who_am_i=hex(who_am_i)):
                i2c = FakeI2C(who_am_i=who_am_i)
                self.assertIsNotNone(bs.open_shaker(i2c))
                self.assertEqual(i2c.last(0x11), b"\x00")  # gyro off
                self.assertEqual(i2c.last(0x15), b"\x00")  # high-performance
                self.assertEqual(i2c.last(0x10), b"\x4c")  # accelerometer 104 Hz, +/-8 g
                self.assertEqual(i2c.last(0x5B), b"\x04")  # wake at 0.5 g
                self.assertEqual(i2c.last(0x5C), b"\x00")  # at once
                self.assertEqual(i2c.last(0x58), b"\x81")  # latched

    def test_wake_threshold_is_half_a_g(self):
        self.assertEqual(bs.WAKE_G, 0.5)

    def test_reading_is_size_in_g(self):
        shaker = bs.open_shaker(FakeI2C(readings=[(0, 0, 4096), (4096, 0, -4096)]))
        self.assertAlmostEqual(shaker.read_g(), 1.0)
        self.assertAlmostEqual(shaker.read_g(), 2 ** 0.5)

    def test_poll_feeds_the_detector(self):
        _, shaker, got = shaken_once()
        self.assertEqual(got.count(True), 1)
        self.assertIs(got[-2], True)
        self.assertTrue(shaker.dizzy(450))

    def test_read_error_stops_reading(self):
        i2c = FakeI2C()
        shaker = bs.open_shaker(i2c)
        i2c.fail = True  # the stick was unplugged
        self.assertFalse(shaker.poll(1000, True))
        i2c.fail = False
        self.assertFalse(shaker.poll(1010, True))
        self.assertEqual(i2c.reads, 0)  # gave up after the error

    def test_unplugged_mid_dizzy_stops_dizzy(self):
        i2c, shaker, _ = shaken_once()
        self.assertTrue(shaker.dizzy(450))
        i2c.fail = True
        shaker.poll(460, True)
        self.assertFalse(shaker.dizzy(470))


class BatteryTest(unittest.TestCase):
    """On battery the stick is read only while the badge moves."""

    def setUp(self):
        self.i2c = FakeI2C(readings=[REST])
        self.shaker = bs.open_shaker(self.i2c)

    def run_for(self, t0, t1, on_usb=False):
        for t in range(t0, t1, STEP):
            self.shaker.poll(t, on_usb)

    def test_usb_reads_every_pass_and_never_watches(self):
        self.run_for(0, 5000, on_usb=True)
        self.assertFalse(self.shaker.watching)
        self.assertEqual(self.i2c.reads, 500)

    def test_still_on_battery_drops_to_watching(self):
        self.run_for(0, 990)
        self.assertFalse(self.shaker.watching)
        self.run_for(990, 1100)
        self.assertTrue(self.shaker.watching)
        self.assertEqual(self.i2c.last(0x15), b"\x10")  # low-power
        self.assertEqual(self.i2c.last(0x10), b"\x2c")  # 26 Hz, +/-8 g

    def test_watching_reads_only_the_wake_flag_ten_times_a_second(self):
        self.run_for(0, 1100)
        reads, wake_reads = self.i2c.reads, self.i2c.wake_reads
        self.run_for(1100, 11100)  # 10 s, 1000 passes
        self.assertEqual(self.i2c.reads, reads)
        self.assertEqual(self.i2c.wake_reads - wake_reads, 100)

    def test_movement_goes_back_to_full_rate(self):
        self.run_for(0, 1100)
        self.i2c.woke = True
        self.run_for(1100, 1200)
        self.assertFalse(self.shaker.watching)
        self.assertEqual(self.i2c.last(0x15), b"\x00")  # high-performance
        self.assertEqual(self.i2c.last(0x10), b"\x4c")  # 104 Hz
        self.assertGreater(self.i2c.reads, 110)

    def test_plugging_in_goes_back_to_full_rate(self):
        self.run_for(0, 1100)
        self.shaker.poll(1100, True)
        self.assertFalse(self.shaker.watching)

    def test_a_shake_on_battery_makes_it_dizzy(self):
        self.run_for(0, 1100)
        self.assertTrue(self.shaker.watching)
        # The first swing wakes the chip but is over before the next read.
        self.i2c.woke = True
        self.i2c.readings = [REST] * 10 + [HARD, REST] * 3 + [REST]
        shook = [t for t in range(1100, 1400, STEP) if self.shaker.poll(t, False)]
        self.assertEqual(len(shook), 1)
        self.assertTrue(self.shaker.dizzy(shook[0] + 10))

    def test_dizzy_ends_before_watching_again(self):
        self.test_a_shake_on_battery_makes_it_dizzy()
        self.i2c.readings = [REST]
        self.run_for(1400, 3000)
        self.assertFalse(self.shaker.dizzy(3000))
        self.assertTrue(self.shaker.watching)


if __name__ == "__main__":
    unittest.main()
