"""make jet-status: one FAIL for each part that does not work, and none when all of it does."""
from typing import Any

import pytest

from polimi_bringup.status import CAMERA, IMU, JOY, SCAN, report

NODES = {'/ackermann_mux', '/joy', '/joy_remap', '/joy_shaper', '/joy_teleop', '/lidar/lidar', '/camera/camera'}
RATES = {SCAN: 40.0, CAMERA: 59.5, IMU: 200.0, JOY: 20.0}
FRAMES = {'laser', 'camera_link', 'camera_color_frame'}


def _faults(change: dict[str, Any]) -> dict[str, str]:
    good_car: dict[str, Any] = {'nodes': NODES, 'rates': RATES, 'frames': FRAMES, 'bridge': True, 'lidar_rate': 40.0,
                                'camera_fps': 60.0}
    return {name: text for good, name, text in report(**(good_car | change)) if not good}


def test_a_car_that_works_has_no_fault() -> None:
    assert _faults({}) == {}


@pytest.mark.parametrize(('change', 'name', 'text'), [
    ({'nodes': NODES - {'/ackermann_mux'}}, 'Mux', 'not running: /ackermann_mux'),
    ({'nodes': NODES - {'/joy_shaper'}}, 'Gamepad nodes', 'not running: /joy_shaper'),
    ({'nodes': NODES - {'/joy_remap'}}, 'Gamepad nodes', 'not running: /joy_remap'),
    ({'rates': {**RATES, JOY: 0.0}}, 'Gamepad', 'no data on /joy: is it on, and has it a file in config/car/gamepads?'),
    ({'nodes': NODES - {'/lidar/lidar'}}, 'LiDAR', 'its driver does not run: make jet-start'),
    ({'rates': {**RATES, SCAN: 0.0}}, 'LiDAR', 'no scans: check its power and cable, then make jet-start'),
    ({'rates': {**RATES, SCAN: 20.0}}, 'LiDAR', 'scans at 20 Hz, want 40'),
    ({'rates': {**RATES, CAMERA: 30.0}}, 'Camera', 'images at 30 Hz, want 60'),
    ({'rates': {**RATES, IMU: 0.0}}, 'IMU', 'no samples: check its power and cable, then make jet-start'),
    ({'frames': {'camera_link'}}, 'Mounts', 'no transform to laser'),
    ({'bridge': False}, 'Foxglove', 'the bridge does not answer on port 8765'),
])
def test_each_fault_is_named(change: dict[str, Any], name: str, text: str) -> None:
    assert _faults(change) == {name: text}


def test_a_camera_without_a_set_rate_is_not_judged_by_it() -> None:
    assert _faults({'camera_fps': None, 'rates': {**RATES, CAMERA: 5.0}}) == {}
