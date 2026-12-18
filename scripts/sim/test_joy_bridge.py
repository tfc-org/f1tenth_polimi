"""joy_bridge.py makes the /joy joy_node makes on the car, so the car's joy_teleop.yaml drives the same in the simulator."""
import argparse
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from joy_bridge import hat_axes, indices, limit_speed, reorder, ros_axis, step_max_speed


@pytest.mark.parametrize('sdl, ros', [
    (0.0, 0.0),
    (-1.0, 1.0),       # stick up / left: SDL negative, joy_node positive
    (1.0, -1.0),
    (0.005, 0.0),      # inside the car's 0.01 deadzone
    (-0.005, 0.0),
])
def test_axis_as_joy_node(sdl: float, ros: float) -> None:
    assert ros_axis(sdl) == pytest.approx(ros, abs=1e-4)


def test_full_travel_is_exactly_one_so_joy_udp_accepts_it() -> None:
    assert ros_axis(-1.0) == 1.0
    assert ros_axis(1.0) == -1.0
    assert all(-1.0 <= ros_axis(v / 1000) <= 1.0 for v in range(-1000, 1001))


def test_axis_outside_the_deadzone_starts_from_zero() -> None:
    assert ros_axis(-0.02) == pytest.approx(0.01 / 0.99, abs=1e-4)


def test_hats_as_joy_node() -> None:
    assert hat_axes(1, 1) == [-1.0, 1.0]   # right, up
    assert hat_axes(-1, -1) == [1.0, -1.0]  # left, down
    assert hat_axes(0, 0) == [0.0, 0.0]


def test_reorder_puts_the_pads_index_in_the_cars_slot() -> None:
    assert reorder([10, 11, 12], [2, 0], 'axes') == [12, 10]
    assert reorder([10, 11], [], 'axes') == [10, 11]


def test_dpad_steps_the_max_speed_once_per_press_within_limits() -> None:
    assert step_max_speed(2.5, 1, 0) == 3.0    # up: faster
    assert step_max_speed(2.5, 1, 1) == 2.5    # held: one step per press
    assert step_max_speed(2.5, -1, 0) == 2.0   # down: slower
    assert step_max_speed(2.5, 0, 1) == 2.5    # release
    assert step_max_speed(5.0, 1, 0) == 5.0    # the car's full scale
    assert step_max_speed(0.5, -1, 0) == 0.5   # never 0: the stick must still move the car


def test_speed_limit_scales_only_the_speed_axis() -> None:
    assert limit_speed([0.3, 1.0, -1.0], 2.5) == [0.3, 0.5, -1.0]
    assert limit_speed([0.3, -1.0], 5.0) == [0.3, -1.0]
    assert limit_speed([0.3], 2.5) == [0.3]


def test_indices_refuse_negatives() -> None:
    assert indices('0,3,2') == [0, 3, 2]
    with pytest.raises(argparse.ArgumentTypeError, match='indices start at 0'):
        indices('0,-1')


def test_reorder_past_the_pad_stops_with_the_count() -> None:
    with pytest.raises(SystemExit, match='--buttons uses button 5, this pad has 3'):
        reorder([0, 0, 0], [5], 'buttons')
