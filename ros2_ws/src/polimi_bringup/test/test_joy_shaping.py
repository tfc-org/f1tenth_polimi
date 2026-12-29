"""joy_shaper's game layout: RT forward, LT brake and reverse, left stick steering, a pressed trigger enables, RB latches
an emergency stop until it is cleared, and the D-pad steps the speed and steering limits once per press."""
import pytest

from polimi_bringup.joy_shaping import arm, armed_after, drive, next_estop, pressed, steer, step_limit

P = {'speed_axis': 1, 'steer_axis': 2, 'enable_button': 6, 'speed_scale': 5.0, 'drive_forward': 5,
     'brake_and_reverse': 2, 'steer': 0, 'enable_threshold': 0.05, 'max_reverse': 1.0, 'steer_deadzone': 0.05, 'steer_expo': 0.6}
REST = [0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0]   # sticks centred, both triggers released (+1), D-pad idle
ARMED = (True, True)


def pad(left_x: float = 0.0, rt: float = 0.0, lt: float = 0.0) -> list[float]:
    """Axes with the triggers given as travel, 0 released to 1 fully pressed."""
    axes = list(REST)
    axes[0], axes[5], axes[2] = left_x, 1.0 - 2.0 * rt, 1.0 - 2.0 * lt
    return axes


def run(axes: list[float], buttons: list[int] | None = None, estop: bool = False,
        armed: tuple[bool, bool] = ARMED,
        max_speed: float = 2.5, max_steer: float = 1.0) -> tuple[list[float], list[int]]:
    return drive(axes, buttons if buttons is not None else [0] * 16, P, max_speed, max_steer, estop, armed)


def speed(axes: list[float]) -> float:
    return axes[1] * P['speed_scale']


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


def test_rt_drives_forward_up_to_max_speed_and_enables() -> None:
    axes, buttons = run(pad(rt=1.0))
    assert speed(axes) == pytest.approx(2.5) and buttons[6] == 1
    axes, _ = run(pad(rt=0.5), max_speed=4.0)
    assert speed(axes) == pytest.approx(2.0)


def test_lt_reverses_up_to_max_reverse_and_enables() -> None:
    axes, buttons = run(pad(lt=1.0))
    assert speed(axes) == pytest.approx(-1.0) and buttons[6] == 1
    assert speed(run(pad(lt=0.5))[0]) == pytest.approx(-0.5)


@pytest.mark.parametrize('max_speed', [2.5, 5.0])
@pytest.mark.parametrize(('rt', 'lt', 'left'), [(1.0, 1.0, 0.0), (0.5, 1.0, 0.0), (0.06, 1.0, 0.0), (1.0, 0.5, 0.5), (0.5, 0.5, 0.25)])
def test_with_rt_pressed_lt_brakes_down_to_0_and_never_reverses(max_speed: float, rt: float, lt: float, left: float) -> None:
    axes, buttons = run(pad(rt=rt, lt=lt), max_speed=max_speed)
    assert speed(axes) == pytest.approx(left * max_speed)
    assert buttons[6] == 1   # still the gamepad's: a commanded 0, not an input the mux drops


def test_a_released_rt_that_reads_a_little_travel_does_not_stop_the_reverse() -> None:
    assert speed(run(pad(rt=0.04, lt=1.0))[0]) == pytest.approx(-1.0)


def test_released_triggers_disable_and_stop() -> None:
    axes, buttons = run(pad(left_x=1.0, rt=0.04), buttons=[0] * 6 + [1] + [0] * 9)   # "-" held: not the enable
    assert buttons[6] == 0
    assert sum(buttons) == 0   # joy_teleop's default command: speed 0


def test_left_stick_steers_within_max_steer_and_the_right_stick_does_nothing() -> None:
    axes, _ = run(pad(left_x=1.0, rt=1.0), max_steer=0.8)
    assert axes[2] == pytest.approx(0.8)
    right_stick = pad(rt=1.0)
    right_stick[3], right_stick[4] = 1.0, 1.0
    axes, _ = run(right_stick)
    assert axes[2] == 0.0 and speed(axes) == pytest.approx(2.5)


def test_an_unarmed_trigger_does_not_drive() -> None:
    axes, buttons = run(pad(rt=0.5, lt=0.5), armed=(False, False))   # SDL's 0 before the first event: half travel
    assert speed(axes) == 0.0 and buttons[6] == 0
    assert not arm(False, 0.0) and arm(False, 1.0) and arm(True, -1.0)


def test_a_gap_in_joy_disarms_the_triggers_since_it_may_be_another_pad() -> None:
    assert armed_after(ARMED, 0.05) == ARMED   # the next message, at 20 Hz
    assert armed_after(ARMED, 0.21) == (False, False)
    axes, buttons = run(pad(rt=0.5, lt=0.0), armed=armed_after(ARMED, 1.0))   # a new pad's RT before its first event
    assert speed(axes) == 0.0 and buttons[6] == 0


def test_estop_latches_until_reset_and_clears_everything() -> None:
    assert next_estop(False, True, False, False) and next_estop(True, False, False, False)
    assert next_estop(True, True, True, False)   # both held: stays stopped
    assert not next_estop(True, False, True, False)
    assert not next_estop(False, False, False, False)
    everything = pad(left_x=1.0, rt=1.0)
    everything[1] = everything[2] = 1.0   # joy_teleop's own slots, as raw sticks would leave them
    axes, buttons = run(everything, buttons=[1] * 16, estop=True)
    assert speed(axes) == 0.0 and axes[2] == 0.0 and sum(buttons) == 0


def test_estop_holds_when_both_bumpers_were_pressed_and_rb_is_let_go_first() -> None:
    stopped, lb_before, seen = False, False, []
    for rb, lb in ((True, False), (True, True), (False, True), (False, False), (False, True)):
        stopped = next_estop(stopped, rb, lb, lb_before)
        lb_before = lb
        seen.append(stopped)
    assert seen == [True, True, True, True, False]   # only the new press of LB clears it


def test_short_messages_read_missing_controls_as_rest() -> None:
    axes, buttons = run([0.5], buttons=[])
    assert speed(axes) == 0.0 and buttons[6] == 0
