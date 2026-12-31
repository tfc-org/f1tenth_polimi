"""joy_shaper's game layout: RT forward, LT brake and reverse, left stick steering, RB latches an emergency stop until LB is
pressed, and the D-pad steps the speed and steering limits once per press."""
import math

import pytest

from polimi_bringup.joy_shaping import Command, Shaper, drive, pressed, steer, step_limit

P = {'top_speed_mps': 5.0, 'full_lock_rad': 0.34, 'max_speed': 2.5, 'speed_step': 0.5, 'max_reverse': 1.0, 'max_steer': 1.0,
     'steer_step': 0.1, 'steer_deadzone': 0.05, 'steer_expo': 0.6, 'enable_threshold': 0.05}
AT = {'steer': 0, 'brake_and_reverse': 2, 'drive_forward': 5, 'change_steering_limit': 6, 'change_speed_limit': 7,
      'clear_emergency_stop': 4, 'emergency_stop': 5}
LB, RB = 4, 5
LOST_S = 0.2
STOP = Command(0.0, 0.0)


class Pad:
    """A gamepad at 20 Hz in front of a Shaper that has seen both triggers released."""

    def __init__(self) -> None:
        self.shaper, self.now = Shaper(AT, LOST_S), 100.0
        self.send()

    def send(self, *held: int, rt: float = 0.0, lt: float = 0.0, left_x: float = 0.0, after_s: float = 0.05) -> Command:
        """Triggers as travel, 0 released to 1 fully pressed."""
        self.now += after_s
        axes = [left_x, 0.0, 1.0 - 2.0 * lt, 0.0, 0.0, 1.0 - 2.0 * rt, 0.0, 0.0]
        return self.shaper.command(axes, [int(i in held) for i in range(11)], P, self.now)


def test_dpad_steps_the_max_speed_once_per_press_within_limits() -> None:
    assert step_limit(2.5, 1.0, 0.0, 0.5, 5.0) == 3.0    # up: faster
    assert step_limit(2.5, 1.0, 1.0, 0.5, 5.0) == 2.5    # held: one step per press
    assert step_limit(2.5, -1.0, 0.0, 0.5, 5.0) == 2.0   # down: slower
    assert step_limit(2.5, 0.0, 1.0, 0.5, 5.0) == 2.5    # release
    assert step_limit(5.0, 1.0, 0.0, 0.5, 5.0) == 5.0    # the car's full scale
    assert step_limit(0.5, -1.0, 0.0, 0.5, 5.0) == 0.5   # never 0: the trigger must still move the car


def test_steering_limit_steps_in_tenths_down_to_one_tenth() -> None:
    limit = 1.0
    for _ in range(7):
        limit = step_limit(limit, -1.0, 0.0, 0.1, 1.0)
    assert limit == 0.3   # exact: the log and ros2 param get show 0.3, not 0.30000000000000004
    for _ in range(5):
        limit = step_limit(limit, -1.0, 0.0, 0.1, 1.0)
    assert limit == 0.1
    assert step_limit(1.0, 1.0, 0.0, 0.1, 1.0) == 1.0


@pytest.mark.parametrize('stick, expected', [(0.0, 0.0), (0.04, 0.0), (-0.04, 0.0), (1.0, 1.0), (-1.0, -1.0)])
def test_steer_keeps_the_ends_and_kills_the_centre(stick: float, expected: float) -> None:
    assert steer(stick, 0.05, 0.6) == pytest.approx(expected)


def test_steer_is_gentler_than_linear_near_the_centre_and_continuous_at_the_deadzone() -> None:
    linear = steer(0.3, 0.05, 0.0)
    assert steer(0.3, 0.05, 0.6) == pytest.approx(0.4 * linear + 0.6 * linear ** 3)   # about 0.12 instead of 0.26
    assert steer(0.0501, 0.05, 0.6) == pytest.approx(0.0, abs=1e-3)
    assert steer(0.5, 0.05, 0.0) == pytest.approx((0.5 - 0.05) / 0.95)


def test_trigger_travel_from_joy_node_values() -> None:
    assert pressed(1.0) == 0.0 and pressed(-1.0) == 1.0 and pressed(0.0) == 0.5
    assert pressed(1.0000001) == 0.0 and pressed(-1.0000001) == 1.0


def test_rt_drives_forward_up_to_max_speed() -> None:
    assert drive(1.0, 0.0, 0.0, P) == Command(2.5, 0.0)
    assert drive(0.5, 0.0, 0.0, P | {'max_speed': 4.0}) == Command(2.0, 0.0)


def test_lt_reverses_up_to_max_reverse() -> None:
    assert drive(0.0, 1.0, 0.0, P) == Command(-1.0, 0.0)
    assert drive(0.0, 0.5, 0.0, P) == Command(-0.5, 0.0)


@pytest.mark.parametrize('max_speed', [2.5, 5.0])
@pytest.mark.parametrize(('rt', 'lt', 'left'), [(1.0, 1.0, 0.0), (0.5, 1.0, 0.0), (0.06, 1.0, 0.0), (1.0, 0.5, 0.5), (0.5, 0.5, 0.25)])
def test_with_rt_pressed_lt_brakes_down_to_0_and_never_reverses(max_speed: float, rt: float, lt: float, left: float) -> None:
    assert drive(rt, lt, 0.0, P | {'max_speed': max_speed}).speed == pytest.approx(left * max_speed)


def test_a_released_rt_that_reads_a_little_travel_does_not_stop_the_reverse() -> None:
    assert drive(0.04, 1.0, 0.0, P).speed == pytest.approx(-1.0)


def test_the_stick_steers_with_both_triggers_released() -> None:
    assert drive(0.04, 0.04, 1.0, P) == pytest.approx((0.0, 0.34))
    assert drive(0.0, 0.0, 0.0, P) == STOP


def test_the_left_stick_steers_in_radians_within_max_steer_left_positive() -> None:
    assert drive(1.0, 0.0, 1.0, P).steering == pytest.approx(0.34)
    assert drive(1.0, 0.0, -1.0, P | {'max_steer': 0.5}).steering == pytest.approx(-0.17)


def test_a_pad_drives_and_steers() -> None:
    assert Pad().send(rt=1.0, left_x=1.0) == pytest.approx((2.5, 0.34))
    assert Pad().send(lt=1.0) == pytest.approx((-1.0, 0.0))


@pytest.mark.parametrize('button', [b for b in range(11) if b != RB])
def test_no_button_changes_what_is_sent(button: int) -> None:
    assert Pad().send(button) == STOP
    assert Pad().send(button, rt=1.0) == pytest.approx((2.5, 0.0))


def test_a_trigger_drives_only_after_it_was_seen_released() -> None:
    pad = Pad()
    pad.shaper = Shaper(AT, LOST_S)
    assert pad.send(rt=0.5, lt=0.5) == STOP   # SDL's 0 before the first event: half travel
    assert pad.send(rt=0.0, lt=0.5) == STOP
    assert pad.send(rt=0.5, lt=0.0).speed == pytest.approx(1.25)


@pytest.mark.parametrize(('threshold', 'speed'), [(0.05, 0.0), (0.1, 2.5)])
def test_a_higher_threshold_lets_a_trigger_that_rests_above_0_drive(threshold: float, speed: float) -> None:
    shaper, p = Shaper(AT, LOST_S), P | {'enable_threshold': threshold}
    resting, pulled = [0.0, 0.0, 1.0, 0.0, 0.0, 1.0 - 2.0 * 0.07], [0.0, 0.0, 1.0, 0.0, 0.0, -1.0]
    assert shaper.command(resting, [], p, 100.0).speed == 0.0
    assert shaper.command(pulled, [], p, 100.05).speed == pytest.approx(speed)


def test_the_gap_is_the_muxs_timeout() -> None:
    pad = Pad()
    pad.shaper = Shaper(AT, 0.5)
    pad.send()
    assert pad.send(rt=0.5, after_s=0.4).speed > 0.0
    assert pad.send(rt=0.5, after_s=0.6) == STOP


def test_a_gap_in_joy_disarms_the_triggers_since_it_may_be_another_pad() -> None:
    pad = Pad()
    assert pad.send(rt=0.5, after_s=0.19).speed > 0.0
    assert pad.send(rt=0.5, after_s=0.21) == STOP
    pad.send()
    assert pad.send(rt=0.5).speed > 0.0


def test_the_stop_holds_until_the_clear_button_whatever_the_triggers_do() -> None:
    pad = Pad()
    assert pad.send(RB, rt=1.0, left_x=1.0) == STOP
    for held in ((), (0,), (7,), (RB, LB)):
        assert pad.send(*held) == STOP
        assert pad.send(*held, rt=1.0) == STOP
    pad.send(after_s=5.0)   # the pad was away
    assert pad.shaper.stopped
    pad.send(LB)
    pad.send()
    assert pad.send(rt=1.0).speed == pytest.approx(2.5)


def test_the_stop_keeps_the_last_steering() -> None:
    pad = Pad()
    turning = pad.send(rt=1.0, left_x=1.0).steering
    assert turning == pytest.approx(0.34)
    for command in (pad.send(RB, rt=1.0, left_x=-1.0), pad.send(rt=1.0), pad.send(left_x=-1.0)):
        assert command == Command(0.0, turning)
    assert pad.send(LB) == STOP


def test_the_stop_keeps_the_curve_when_rt_was_let_go_first() -> None:
    pad = Pad()
    turning = pad.send(rt=1.0, left_x=1.0).steering
    pad.send(left_x=1.0)
    assert pad.send(RB) == Command(0.0, turning)


def test_the_stop_does_not_use_a_steering_from_before_a_gap_in_joy() -> None:
    pad = Pad()
    pad.send(rt=1.0, left_x=1.0)
    assert pad.send(RB, after_s=5.0) == STOP


def test_the_stop_holds_when_both_bumpers_were_pressed_and_rb_is_let_go_first() -> None:
    pad, stopped = Pad(), []
    for held in ((RB,), (RB, LB), (LB,), (), (LB,)):
        pad.send(*held)
        stopped.append(pad.shaper.stopped)
    assert stopped == [True, True, True, True, False]   # only the new press of LB clears it


def test_a_trigger_held_while_clearing_must_be_released_first() -> None:
    pad = Pad()
    pad.send(RB, rt=1.0)
    assert pad.send(LB, rt=1.0) == STOP and not pad.shaper.stopped
    assert pad.send(rt=1.0) == STOP
    pad.send()
    assert pad.send(rt=1.0).speed == pytest.approx(2.5)


def test_the_dpad_moves_one_limit_per_press() -> None:
    shaper = Shaper(AT, LOST_S)
    up, right, rest = [0.0] * 7 + [1.0], [0.0] * 6 + [-1.0, 0.0], [0.0] * 8   # joy_node: right is -1
    assert shaper.limits(up, P) == {'max_speed': 3.0, 'max_steer': 1.0}
    assert shaper.limits(up, P) == {'max_speed': 2.5, 'max_steer': 1.0}   # still held
    shaper.limits(rest, P)
    assert shaper.limits(right, P | {'max_steer': 0.5}) == {'max_speed': 2.5, 'max_steer': 0.6}


def test_short_messages_read_missing_controls_as_rest() -> None:
    shaper = Shaper(AT, LOST_S)
    assert shaper.command([0.5], [], P, 100.0).speed == 0.0
    assert shaper.limits([0.5], P) == {'max_speed': 2.5, 'max_steer': 1.0}
    assert math.copysign(1.0, shaper.command([], [], P, 100.1).speed) == 1.0   # 0, not -0
