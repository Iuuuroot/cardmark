"""Headless tests for the fluid-motion engine (no window is opened).

Covers easing curves, the spring integrator, tween retargeting,
colour/geometry helpers, reduced-motion behaviour and the Animator's
interrupt semantics driven through a fake ``after`` scheduler.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import flashdrill_app as app


class EasingTests(unittest.TestCase):
    def test_endpoints_and_clamping(self):
        for easing in (app.IOS_EASE, app.SPRING_EASE, app.EASE_OUT,
                       app.EASE_IN):
            self.assertEqual(easing(0.0), 0.0)
            self.assertEqual(easing(1.0), 1.0)
            self.assertEqual(easing(-0.5), 0.0)
            self.assertEqual(easing(1.5), 1.0)

    def test_ios_ease_is_monotonic_and_fast_starting(self):
        samples = [app.IOS_EASE(t / 50) for t in range(51)]
        for earlier, later in zip(samples, samples[1:]):
            self.assertLessEqual(earlier, later)
        # cubic-bezier(0.22, 1, 0.36, 1): most travel happens early.
        self.assertGreater(app.IOS_EASE(0.5), 0.85)

    def test_spring_ease_overshoots_then_settles(self):
        samples = [app.SPRING_EASE(t / 100) for t in range(101)]
        self.assertGreater(max(samples), 1.0)       # overshoot exists
        self.assertLess(max(samples), 1.15)         # but stays tasteful
        self.assertAlmostEqual(samples[-1], 1.0)

    def test_custom_bezier_matches_css_reference(self):
        # CSS "ease" = cubic-bezier(0.25, 0.1, 0.25, 1); known value.
        ease = app.cubic_bezier(0.25, 0.1, 0.25, 1.0)
        self.assertAlmostEqual(ease(0.5), 0.8024, places=3)


class SpringTests(unittest.TestCase):
    def run_spring(self, spring, seconds=2.0, dt=1 / 120):
        peak = spring.value
        for _ in range(int(seconds / dt)):
            spring.step(dt)
            peak = max(peak, spring.value)
        return peak

    def test_underdamped_spring_overshoots_and_converges(self):
        spring = app.Spring(0.0, 1.0, stiffness=340.0, damping=23.0)
        self.assertLess(spring.damping_ratio, 1.0)
        peak = self.run_spring(spring)
        self.assertGreater(peak, 1.0)               # UISwitch overshoot
        self.assertTrue(spring.settled(0.001, 0.02))
        self.assertAlmostEqual(spring.value, 1.0, places=3)

    def test_segmented_spring_settles_near_320ms(self):
        spring = app.Spring(0.0, 100.0, stiffness=300.0, damping=31.0)
        settle_time = None
        for frame in range(240):                    # 2 s at 120 Hz
            spring.step(1 / 120)
            if spring.settled(0.05, 1.0):
                settle_time = (frame + 1) / 120
                break
        self.assertIsNotNone(settle_time)
        self.assertGreater(settle_time, 0.15)
        self.assertLess(settle_time, 0.65)

    def test_retarget_preserves_value_and_velocity(self):
        spring = app.Spring(0.0, 100.0, stiffness=300.0, damping=31.0)
        for _ in range(10):
            spring.step(1 / 120)
        value, velocity = spring.value, spring.velocity
        self.assertGreater(velocity, 0.0)
        spring.retarget(0.0)                        # frantic re-tap
        self.assertEqual(spring.value, value)       # no jump
        self.assertEqual(spring.velocity, velocity)  # momentum kept
        self.run_spring(spring)
        self.assertAlmostEqual(spring.value, 0.0, places=2)

    def test_snap(self):
        spring = app.Spring(0.3, 1.0)
        spring.velocity = 5.0
        self.assertEqual(spring.snap(), 1.0)
        self.assertEqual(spring.velocity, 0.0)


class AnimationTests(unittest.TestCase):
    def test_tween_values_and_completion(self):
        anim = app.Animation(0.0, 100.0, 320, app.IOS_EASE, start_time=10.0)
        self.assertEqual(anim.value_at(10.0), 0.0)
        self.assertEqual(anim.value_at(10.32), 100.0)
        self.assertFalse(anim.done_at(10.1))
        self.assertTrue(anim.done_at(10.32))

    def test_retarget_continues_from_current_value(self):
        anim = app.Animation(0.0, 100.0, 320, app.IOS_EASE, start_time=0.0)
        mid = anim.value_at(0.16)
        redirected = anim.retarget(0.0, now=0.16, duration_ms=320)
        self.assertAlmostEqual(redirected.value_at(0.16), mid)
        self.assertEqual(redirected.value_at(0.48), 0.0)

    def test_zero_duration_is_instant(self):
        anim = app.Animation(0.0, 5.0, 0, app.IOS_EASE, start_time=0.0)
        self.assertEqual(anim.value_at(0.0), 5.0)
        self.assertTrue(anim.done_at(0.0))

    def test_reduced_motion_zeroes_duration(self):
        self.assertEqual(app.motion_duration(320, True), 0.0)
        self.assertEqual(app.motion_duration(320, False), 320.0)


class ColourAndGeometryTests(unittest.TestCase):
    def test_lerp_color_endpoints_midpoint_and_clamp(self):
        self.assertEqual(app.lerp_color("#000000", "#ffffff", 0.0),
                         "#000000")
        self.assertEqual(app.lerp_color("#000000", "#ffffff", 1.0),
                         "#ffffff")
        self.assertEqual(app.lerp_color("#000000", "#ffffff", 0.5),
                         "#808080")
        self.assertEqual(app.lerp_color("#000000", "#ffffff", 2.0),
                         "#ffffff")  # overshoot clamps

    def test_segment_rects_tile_the_track(self):
        rects = app.segment_rects(303, 3, pad=3)
        self.assertEqual(len(rects), 3)
        self.assertAlmostEqual(rects[0][0], 3)
        self.assertAlmostEqual(rects[-1][0] + rects[-1][1], 300)
        widths = [w for _x, w in rects]
        self.assertTrue(all(abs(w - widths[0]) < 1e-9 for w in widths))
        self.assertEqual(app.segment_rects(100, 0), [])

    def test_toggle_thumb_travel_and_press_stretch(self):
        x_off, w_off = app.toggle_thumb(0.0)
        x_on, w_on = app.toggle_thumb(1.0)
        self.assertEqual((x_off, w_off), (2.0, 28.0))
        self.assertEqual(x_on + w_on, 50.0)         # flush at the end
        # Press-stretch grows 6 px toward the direction of travel.
        x, w = app.toggle_thumb(0.0, stretch=1.0)
        self.assertEqual((x, w), (2.0, 34.0))
        x, w = app.toggle_thumb(1.0, stretch=1.0)
        self.assertEqual(x + w, 50.0)               # anchored at the end
        self.assertEqual(w, 34.0)

    def test_press_inset_simulates_centre_scale(self):
        self.assertEqual(app.press_inset(1.0, 200, 40), (0.0, 0.0))
        ix, iy = app.press_inset(0.965, 200, 40)
        self.assertAlmostEqual(ix, 3.5)
        self.assertAlmostEqual(iy, 0.7)


class FakeRoot:
    """Records after() callbacks instead of running an event loop."""

    def __init__(self):
        self.pending = {}
        self._next_id = 0

    def after(self, _ms, callback):
        self._next_id += 1
        self.pending[self._next_id] = callback
        return self._next_id

    def after_cancel(self, ident):
        self.pending.pop(ident, None)


class AnimatorTests(unittest.TestCase):
    def setUp(self):
        self.now = [0.0]
        self.root = FakeRoot()
        self.animator = app.Animator(
            self.root, clock=lambda: self.now[0])

    def pump(self, seconds, step=1 / 120):
        end = self.now[0] + seconds
        while self.now[0] < end:
            self.now[0] = min(end, self.now[0] + step)
            callbacks = list(self.root.pending.values())
            self.root.pending.clear()
            for callback in callbacks:
                callback()

    def test_tween_runs_to_target_and_fires_done(self):
        seen, done = [], []
        self.animator.animate("k", 0.0, 100.0, 320, app.IOS_EASE,
                              seen.append, on_done=lambda: done.append(1))
        self.pump(0.4)
        self.assertEqual(seen[-1], 100.0)
        self.assertEqual(done, [1])
        self.assertFalse(self.animator.is_running("k"))

    def test_interrupt_redirects_without_jump_or_queue(self):
        seen = []
        self.animator.animate("k", 0.0, 100.0, 320, app.IOS_EASE,
                              seen.append)
        self.pump(0.1)
        mid = seen[-1]
        self.assertGreater(mid, 0.0)
        # Re-tap: new target mid-flight. Value must continue from mid,
        # and exactly one animation may exist for the key.
        self.animator.animate("k", 999.0, 0.0, 320, app.IOS_EASE,
                              seen.append)
        self.pump(0.01)
        self.assertLess(abs(seen[-1] - mid), 5.0)   # no teleport
        self.pump(1.0)                              # spring settles
        self.assertEqual(seen[-1], 0.0)

    def test_spring_interrupt_keeps_momentum(self):
        seen = []
        self.animator.spring_to("pill", 0.0, 200.0, seen.append,
                                stiffness=300.0, damping=31.0,
                                epsilon=0.05)
        self.pump(0.08)
        self.animator.spring_to("pill", 0.0, 0.0, seen.append,
                                stiffness=300.0, damping=31.0,
                                epsilon=0.05)
        self.pump(1.0)
        self.assertEqual(seen[-1], 0.0)
        self.assertFalse(self.animator.is_running("pill"))

    def test_reduced_motion_jumps_straight_to_target(self):
        animator = app.Animator(self.root, clock=lambda: self.now[0],
                                reduce_motion=lambda: True)
        seen, done = [], []
        animator.animate("k", 0.0, 42.0, 320, app.IOS_EASE, seen.append,
                         on_done=lambda: done.append(1))
        animator.spring_to("s", 0.0, 7.0, seen.append)
        self.assertEqual(seen, [42.0, 7.0])
        self.assertEqual(done, [1])
        self.assertEqual(self.root.pending, {})     # no frames scheduled

    def test_finish_all_snaps_everything(self):
        seen = {}
        self.animator.animate("a", 0.0, 10.0, 320, app.IOS_EASE,
                              lambda v: seen.__setitem__("a", v))
        self.animator.spring_to("b", 0.0, 20.0,
                                lambda v: seen.__setitem__("b", v))
        self.animator.finish_all()
        self.assertEqual(seen, {"a": 10.0, "b": 20.0})
        self.assertFalse(self.animator.is_running("a"))


if __name__ == "__main__":
    unittest.main()
