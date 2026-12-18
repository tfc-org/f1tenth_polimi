"""joy_shaper's shaping: the D-pad steps the speed limit once per press, and steering is gentle near the centre with
full lock still at full stick."""
import pytest

from polimi_bringup.joy_shaping import shape, steer, step_limit


def test_dpad_steps_the_max_speed_once_per_press_within_limits() -> None:
    assert step_limit(2.5, 1.0, 0.0, 0.5, 5.0) == 3.0    # up: faster
    assert step_limit(2.5, 1.0, 1.0, 0.5, 5.0) == 2.5    # held: one step per press
    assert step_limit(2.5, -1.0, 0.0, 0.5, 5.0) == 2.0   # down: slower
    assert step_limit(2.5, 0.0, 1.0, 0.5, 5.0) == 2.5    # release
    assert step_limit(5.0, 1.0, 0.0, 0.5, 5.0) == 5.0    # the car's full scale
    assert step_limit(0.5, -1.0, 0.0, 0.5, 5.0) == 0.5   # never 0: the stick must still move the car


@pytest.mark.parametrize('stick, expected', [
    (0.0, 0.0),
    (0.04, 0.0),     # inside the deadzone
    (-0.04, 0.0),
    (1.0, 1.0),      # full lock still at full stick
    (-1.0, -1.0),
])
def test_steer_keeps_the_ends_and_kills_the_centre(stick: float, expected: float) -> None:
    assert steer(stick, 0.05, 0.6) == pytest.approx(expected)


def test_steer_is_gentler_than_linear_near_the_centre_and_continuous_at_the_deadzone() -> None:
    linear = steer(0.3, 0.05, 0.0)
    assert steer(0.3, 0.05, 0.6) == pytest.approx(0.4 * linear + 0.6 * linear ** 3)   # about 0.12 instead of 0.26
    assert steer(0.0501, 0.05, 0.6) == pytest.approx(0.0, abs=1e-3)
    assert steer(0.5, 0.05, 0.0) == pytest.approx((0.5 - 0.05) / 0.95)   # expo 0: linear past the deadzone


def test_shape_scales_speed_shapes_steering_and_leaves_the_rest() -> None:
    axes = [0.3, 1.0, 1.0, 0.7, 1.0, 1.0, 0.0, 1.0]
    shaped = shape(axes, max_speed=2.5, speed_scale=5.0, speed_axis=1, steer_axis=2, deadzone=0.05, expo=0.6,
                   swap_sticks=False, max_steer=1.0)
    assert shaped[1] == 0.5
    assert shaped[2] == pytest.approx(1.0)
    assert [shaped[i] for i in (0, 3, 4, 5, 6, 7)] == [0.3, 0.7, 1.0, 1.0, 0.0, 1.0]
    assert axes[1] == 1.0   # the input is not changed in place


def test_shape_with_fewer_axes_than_configured_passes_them_through() -> None:
    assert shape([0.4], 2.5, 5.0, 1, 2, 0.05, 0.6, True, 1.0) == [0.4]


def test_swap_puts_speed_on_the_right_stick_and_steering_on_the_left() -> None:
    left_x, left_y, right_x, right_y = 0.0, 0.2, 0.0, 1.0   # right stick full forward
    shaped = shape([left_x, left_y, right_x, right_y, 1.0, 1.0, 0.0, 0.0], 2.5, 5.0, 1, 2, 0.05, 0.6, swap_sticks=True, max_steer=1.0)
    assert shaped[1] == 0.5    # speed axis: the right stick's 1.0, limited to 2.5 of 5.0 m/s
    assert shaped[3] == 0.2    # the left stick's y, unused by joy_teleop
    assert shape([1.0, 0.0, 0.0, 0.0], 2.5, 5.0, 1, 2, 0.05, 0.6, swap_sticks=True, max_steer=1.0)[2] == 1.0   # left x steers


def test_steering_limit_steps_in_tenths_down_to_one_tenth() -> None:
    limit = 1.0
    for _ in range(7):
        limit = step_limit(limit, -1.0, 0.0, 0.1, 1.0)
    assert limit == 0.3   # exact: the log and ros2 param get show 0.3, not 0.30000000000000004
    for _ in range(5):   # left, release, left, release, ...: more presses than steps
        limit = step_limit(limit, -1.0, 0.0, 0.1, 1.0)
    assert limit == 0.1
    assert step_limit(0.3, 1.0, 0.0, 0.1, 1.0) == 0.4
    assert step_limit(1.0, 1.0, 0.0, 0.1, 1.0) == 1.0


def test_max_steer_scales_full_stick_and_keeps_the_rest() -> None:
    shaped = shape([0.0, 0.0, 1.0, 0.0], 2.5, 5.0, 1, 2, 0.05, 0.6, False, max_steer=0.5)
    assert shaped[2] == 0.5
    assert shape([0.0, 0.0, -1.0, 0.0], 2.5, 5.0, 1, 2, 0.05, 0.6, False, max_steer=0.5)[2] == -0.5
    assert shape([0.0, 1.0, 1.0, 0.0], 2.5, 5.0, 1, 2, 0.05, 0.6, False, max_steer=0.5)[1] == 0.5   # speed unchanged
