"""Shake the Tufty to make the buddy dizzy, with Pimoroni's Multi-Sensor
Stick, on USB power or battery.

The stick is optional. It plugs into the I2C (Qw/ST) port on the back
of the badge, the same bus as the badge's clock chip. Its LSM6DS3 holds
an accelerometer and a gyro; only the accelerometer is used, so the gyro
is turned off. open_shaker() returns a Shaker when it finds the chip at
the stick's address, or None: no stick, another chip at the address, or
no I2C at all (the host tests). The app then runs as it would without
a stick.

The rules and their numbers are the Dice Roller's (dice-badgeware,
apps/dice_roller/game/shake.py and devices/motion.py), so a shake feels
the same in both apps; only the times go through ticks_diff here,
because the app's clock is time.ticks_ms(), which wraps.

ShakeDetector is plain Python: the app reads the sensor once per loop
pass and feeds the size of the badge's acceleration in g (about 1.0 at
rest, whichever way up it is).

A swing is a reading of SWING_G or more; it lasts until the reading
drops below SWING_END_G, so one long shove counts once. A shake is
SWINGS swings within WINDOW_MS. A single bump (setting the badge down,
knocking it) is one swing, so it doesn't count.

One shake at a time: after a shake, the next counts only once the badge
has been still (within STILL_TOL_G of 1 g) for STILL_MS. The same
stillness is needed before the first shake.

A drop isn't a shake: a falling badge reads close to 0 g. Once readings
have stayed under FALL_G for FALL_MIN_MS, swings aren't counted until
FALL_BLOCK_MS after the last such reading, so the landing and bounces
can't fake a shake. A shake up and down also passes close to 0 g on
every stroke, but only for a reading or two, so it isn't taken for a
fall.

After a shake the buddy stays dizzy (dizzy()) until the badge has been
still for STILL_MS, the same stillness that lets the next shake count,
or for DIZZY_MAX_MS at most (the dice's tumble), so a badge worn while
walking doesn't stay dizzy.

Reading the stick (Shaker.poll):

- On USB power, every loop pass, as the dice do: the accelerometer at
  104 readings a second in high-performance mode.
- On battery, only while the badge moves. Once it has been still for
  WATCH_AFTER_MS, the accelerometer drops to 26 readings a second in
  low-power mode and the chip's own wake-up detection watches for
  movement: a change of WAKE_G or more between two of its readings on
  any axis sets a flag that stays set until read. The app reads that
  one byte every WATCH_POLL_MS and, once set, goes back to full-rate
  reading. The swing that wakes it may be over before the first
  full-rate reading, so on battery a shake can take one more swing.

The register values are from ST's LSM6DS3/LSM6DS3TR-C datasheets; the
addresses match Pimoroni's driver (vendor/tufty2350/modules/common/
lsm6ds3.py).
"""

import math
import struct

try:  # MicroPython
    from time import ticks_add, ticks_diff
except ImportError:  # CPython (tests)

    def ticks_add(a, b):
        return a + b

    def ticks_diff(a, b):
        return a - b


# -- when readings are a shake (the Dice Roller's numbers) --------------------

SWING_G = 2.0
SWING_END_G = 1.5
SWINGS = 3
WINDOW_MS = 600
STILL_TOL_G = 0.3
STILL_MS = 300
FALL_G = 0.3
FALL_MIN_MS = 80
FALL_BLOCK_MS = 1000
DIZZY_MAX_MS = 3000  # the dice's TUMBLE_MAX_MS


class ShakeDetector:
    def __init__(self):
        self.swings = []  # start times of recent swings
        self.in_swing = False
        self.still_since = None
        self.armed = False  # still long enough for a shake to count
        self.blocked_until = None
        self.low_since = None  # when readings went under FALL_G
        self.shook_at = None  # when the last shake was recognised

    def dizzy(self, now):
        """True from a shake until the badge is still, or DIZZY_MAX_MS."""
        return (
            self.shook_at is not None
            and not self.armed
            and ticks_diff(now, self.shook_at) < DIZZY_MAX_MS
        )

    def feed(self, g, now):
        """Take one reading; True on the reading that completes a shake."""
        if g >= FALL_G:
            self.low_since = None
        elif self.low_since is None:
            self.low_since = now
        if self.low_since is not None and ticks_diff(now, self.low_since) >= FALL_MIN_MS:
            self.blocked_until = ticks_add(now, FALL_BLOCK_MS)
            self.swings = []
            self.in_swing = False
            self.still_since = None
            return False

        if abs(g - 1.0) <= STILL_TOL_G:
            if self.still_since is None:
                self.still_since = now
            if ticks_diff(now, self.still_since) >= STILL_MS:
                self.armed = True
        else:
            self.still_since = None

        blocked = self.blocked_until is not None and ticks_diff(now, self.blocked_until) < 0
        if self.in_swing:
            if g < SWING_END_G:
                self.in_swing = False
        elif g >= SWING_G:
            self.in_swing = True
            if not blocked:
                self.swings.append(now)

        self.swings = [t for t in self.swings if ticks_diff(now, t) <= WINDOW_MS]
        if self.armed and not blocked and len(self.swings) >= SWINGS:
            self.armed = False
            self.swings = []
            self.shook_at = now
            return True
        return False


# -- the Multi-Sensor Stick's accelerometer -----------------------------------

ADDRESS = 0x6A
WHO_AM_I = 0x0F
CHIP_IDS = (0x69, 0x6A)  # LSM6DS3, LSM6DS3TR-C
CTRL1_XL = 0x10
CTRL2_G = 0x11
OUTX_L_XL = 0x28
ACCEL_104HZ_8G = 0x4C  # 104 readings a second, up to +/-8 g
ACCEL_26HZ_8G = 0x2C  # 26 readings a second, up to +/-8 g (watching)
GYRO_OFF = 0x00
COUNTS_PER_G = 4096  # at +/-8 g
CTRL6_C = 0x15
XL_HIGH_PERFORMANCE = 0x00  # XL_HM_MODE = 0: high-performance (the dice's)
XL_LOW_POWER = 0x10  # XL_HM_MODE = 1: low-power at 26 Hz
TAP_CFG = 0x58
WAKE_LATCHED = 0x81  # INTERRUPTS_ENABLE, LIR: the wake flag stays set until read
WAKE_UP_THS = 0x5B
WAKE_UP_DUR = 0x5C
WAKE_UP_SRC = 0x1B
WU_IA = 0x08  # WAKE_UP_SRC: a wake-up event
WAKE_STEPS = 4  # WAKE_G in the threshold's steps of full scale / 64 (0.125 g)
WAKE_G = WAKE_STEPS * 8 / 64

# Battery: back to watching after this long still, and how often the
# wake flag is checked while watching.
WATCH_AFTER_MS = 1000
WATCH_POLL_MS = 100


class Shaker:
    """The stick's accelerometer and a ShakeDetector. The app calls
    poll() once per loop pass and asks dizzy() for the buddy's state."""

    def __init__(self, i2c):
        self.i2c = i2c
        self.detector = ShakeDetector()
        self.failed = False
        self.watching = False  # battery, still: only the wake flag is read
        self.next_watch_ms = None

    def read_g(self):
        """The size of the badge's acceleration, in g (about 1 at rest)."""
        x, y, z = struct.unpack("<hhh", self.i2c.readfrom_mem(ADDRESS, OUTX_L_XL, 6))
        return math.sqrt(x * x + y * y + z * z) / COUNTS_PER_G

    def poll(self, now, on_usb):
        """Once per loop pass; True on the reading that completes a shake.

        On USB it reads the accelerometer every pass. On battery it reads
        only the wake flag, every WATCH_POLL_MS, while the badge is still
        (see the module docstring). After a read error (the stick was
        unplugged) it stops reading for good."""
        if self.failed:
            return False
        try:
            if self.watching:
                if not on_usb:
                    if self.next_watch_ms is not None and ticks_diff(now, self.next_watch_ms) < 0:
                        return False
                    self.next_watch_ms = ticks_add(now, WATCH_POLL_MS)
                    if not self._woke():
                        return False
                self._watch(False, now)
            shook = self.detector.feed(self.read_g(), now)
            if not on_usb and self._settled(now):
                self._watch(True, now)
            return shook
        except OSError:
            self.failed = True
            return False

    def _woke(self):
        """The chip saw movement since the last check (reading clears it)."""
        return bool(self.i2c.readfrom_mem(ADDRESS, WAKE_UP_SRC, 1)[0] & WU_IA)

    def _settled(self, now):
        """Still for WATCH_AFTER_MS, and no longer dizzy."""
        since = self.detector.still_since
        return since is not None and ticks_diff(now, since) >= WATCH_AFTER_MS and not self.detector.dizzy(now)

    def _watch(self, on, now):
        """Switch between watching (26 Hz low-power, wake flag only) and
        reading at the dice's 104 Hz in high-performance mode."""
        if on:
            self.i2c.writeto_mem(ADDRESS, CTRL6_C, bytes([XL_LOW_POWER]))
            self.i2c.writeto_mem(ADDRESS, CTRL1_XL, bytes([ACCEL_26HZ_8G]))
            self._woke()  # clear a flag left from moving
            self.next_watch_ms = ticks_add(now, WATCH_POLL_MS)
        else:
            self.i2c.writeto_mem(ADDRESS, CTRL6_C, bytes([XL_HIGH_PERFORMANCE]))
            self.i2c.writeto_mem(ADDRESS, CTRL1_XL, bytes([ACCEL_104HZ_8G]))
            # It moved, so the stillness counted before watching is over;
            # it still arms the next shake (the detector stays armed).
            self.detector.still_since = None
        self.watching = on

    def dizzy(self, now):
        """True while the buddy should be dizzy after a shake; never once
        the stick has stopped answering."""
        return not self.failed and self.detector.dizzy(now)


def open_shaker(i2c=None):
    """A Shaker if a Multi-Sensor Stick answers on the I2C port, else
    None. Never raises: no stick means no shaking, not no app."""
    try:
        if i2c is None:
            from machine import I2C

            i2c = I2C()
        if i2c.readfrom_mem(ADDRESS, WHO_AM_I, 1)[0] not in CHIP_IDS:
            return None
        i2c.writeto_mem(ADDRESS, CTRL2_G, bytes([GYRO_OFF]))
        i2c.writeto_mem(ADDRESS, CTRL6_C, bytes([XL_HIGH_PERFORMANCE]))
        i2c.writeto_mem(ADDRESS, CTRL1_XL, bytes([ACCEL_104HZ_8G]))
        # Wake-up detection, used while watching on battery: any change of
        # WAKE_G between two readings, at once (no duration), latched.
        i2c.writeto_mem(ADDRESS, WAKE_UP_DUR, bytes([0]))
        i2c.writeto_mem(ADDRESS, WAKE_UP_THS, bytes([WAKE_STEPS]))
        i2c.writeto_mem(ADDRESS, TAP_CFG, bytes([WAKE_LATCHED]))
    except Exception:  # noqa: BLE001 - no stick, no I2C: no shaking
        return None
    return Shaker(i2c)
