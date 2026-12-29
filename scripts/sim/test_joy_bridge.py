"""joy_bridge.py makes the values joy_node makes on the car. The pad's numbers: polimi_bringup/test/test_gamepads.py."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from joy_bridge import gamepad_id, hat_axes, ros_axis


@pytest.mark.parametrize('sdl, ros', [
    (0.0, 0.0),
    (-1.0, 1.0),       # stick up / left: SDL negative, joy_node positive
    (1.0, -1.0),
    (0.005, 0.0),      # inside the car's 0.01 deadzone
    (-0.005, 0.0),
])
def test_axis_as_joy_node(sdl: float, ros: float) -> None:
    assert ros_axis(sdl, 0.01) == pytest.approx(ros, abs=1e-4)


def test_full_travel_is_exactly_one_so_joy_udp_accepts_it() -> None:
    assert ros_axis(-1.0, 0.01) == 1.0
    assert ros_axis(1.0, 0.01) == -1.0
    assert all(-1.0 <= ros_axis(v / 1000, 0.01) <= 1.0 for v in range(-1000, 1001))


def test_axis_outside_the_deadzone_starts_from_zero() -> None:
    assert ros_axis(-0.02, 0.01) == pytest.approx(0.01 / 0.99, abs=1e-4)


def test_hats_as_joy_node() -> None:
    assert hat_axes(1, 1) == [-1.0, 1.0]   # right, up
    assert hat_axes(-1, -1) == [1.0, -1.0]  # left, down
    assert hat_axes(0, 0) == [0.0, 0.0]


def test_the_id_in_sdls_guid() -> None:
    assert gamepad_id('03000000c82d00001b30000001000000') == '2dc8:301b'
