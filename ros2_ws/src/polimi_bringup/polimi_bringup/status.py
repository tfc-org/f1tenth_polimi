"""What make jet-status says about the running car, from what car_status measured: tested on the host, where ROS is not installed."""
from __future__ import annotations

from collections.abc import Collection, Mapping

from polimi_bringup.selection import LIDAR_ARGUMENTS

SCAN, CAMERA, IMU, JOY = '/scan', '/camera/color/camera_info', '/camera/gyro_accel/sample', '/joy'
# Below this part of the expected rate it is a fault, not jitter.
SLOW = 0.8

Line = tuple[bool, str, str]


def _nodes(name: str, wanted: Collection[str], nodes: Collection[str]) -> Line:
    missing = sorted(set(wanted) - set(nodes))
    return not missing, name, f'not running: {", ".join(missing)}' if missing else 'running'


def _sensor(name: str, driver: str, nodes: Collection[str], rate: float, expected: float | None, what: str) -> Line:
    if driver not in nodes:
        return False, name, 'its driver does not run: make jet-start'
    if not rate:
        return False, name, f'no {what}: check its power and cable, then make jet-start'
    if expected and rate < SLOW * expected:
        return False, name, f'{what} at {rate:.0f} Hz, want {expected:.0f}'
    return True, name, f'{what} at {rate:.0f} Hz'


def report(nodes: Collection[str], rates: Mapping[str, float], frames: Collection[str], bridge: bool,
           camera_fps: float | None) -> list[Line]:
    no_frames = sorted({'laser', 'camera_link'} - set(frames))
    return [
        _nodes('Mux', ['/ackermann_mux'], nodes),
        _nodes('Gamepad nodes', ['/joy', '/joy_remap', '/joy_shaper', '/joy_teleop'], nodes),
        (rates[JOY] > 0, 'Gamepad', 'connected' if rates[JOY] else 'no data on /joy: is it on, and has it a file in config/gamepads?'),
        _sensor('LiDAR', '/lidar/lidar', nodes, rates[SCAN], float(LIDAR_ARGUMENTS['lidar_rate']), 'scans'),
        _sensor('Camera', '/camera/camera', nodes, rates[CAMERA], camera_fps, 'images'),
        _sensor('IMU', '/camera/camera', nodes, rates[IMU], None, 'samples'),
        (not no_frames, 'Mounts', f'no transform to {", ".join(no_frames)}' if no_frames else 'laser, camera_link'),
        (bridge, 'Foxglove', 'port 8765' if bridge else 'the bridge does not answer on port 8765'),
    ]
