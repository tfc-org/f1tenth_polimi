"""The car's files (config_dir), checked, for the launch files and car_status: plain data, tested on the host, where ROS is not
installed."""
from __future__ import annotations

import math
import os
from typing import Any

from polimi_joy.config import MUX, gamepad_timeout, load

CAMERA_DRIVER = 'car/camera.yaml'
LASER_MOUNT = 'car/laser_mount.yaml'
CAMERA_MOUNT = 'car/camera_mount.yaml'
LIDAR = 'car/lidar.yaml'
LIDAR_RATES_HZ = (15.0, 20.0, 25.0, 30.0, 40.0)   # the SL450's
MOUNT_KEYS = ('x', 'y', 'z', 'roll', 'pitch', 'yaw')


def camera_driver_file(config_dir: str) -> str:
    """The camera driver's file. polimi_car checks the names in it."""
    load(config_dir, CAMERA_DRIVER)   # a missing one stops here, with a message that says how to send it
    return os.path.join(config_dir, CAMERA_DRIVER)


def mux_file(config_dir: str) -> str:
    gamepad_timeout(config_dir)
    return os.path.join(config_dir, MUX)


def _finite(number: float) -> float:
    if not math.isfinite(number):
        raise ValueError(f'{number} is not a finite number')
    return number


def _lidar(config_dir: str) -> tuple[str, float, float]:
    lidar = load(config_dir, LIDAR)
    try:
        address, rate, front = str(lidar['address']), float(lidar['rate_hz']), _finite(float(lidar['front_deg']))
    except KeyError as ex:
        raise RuntimeError(f'{os.path.join(config_dir, LIDAR)} has no {ex.args[0]}') from ex
    except (TypeError, ValueError) as ex:
        raise RuntimeError(f'{os.path.join(config_dir, LIDAR)}: {ex}') from ex
    if rate not in LIDAR_RATES_HZ:
        raise RuntimeError(f'{os.path.join(config_dir, LIDAR)}: rate_hz must be one of '
                           f'{", ".join(f"{r:g}" for r in LIDAR_RATES_HZ)}, not {lidar["rate_hz"]}')
    return address, rate, front


def lidar_arguments(config_dir: str) -> dict[str, str]:
    """For polimi_car's hardware.launch.py. 40.0 in the file goes out as 40, the way the driver writes its rates."""
    address, rate, _ = _lidar(config_dir)
    return {'lidar_ip': address, 'lidar_rate': f'{rate:g}'}


def lidar_rate(config_dir: str) -> float:
    return _lidar(config_dir)[1]


def camera_fps(config_dir: str) -> float | None:
    fps = load(config_dir, CAMERA_DRIVER).get('color_fps')
    return float(fps) if fps else None


def _mount(config_dir: str, name: str, key: str) -> dict[str, Any]:
    mount = load(config_dir, name).get(key)
    if not isinstance(mount, dict):
        raise RuntimeError(f'{os.path.join(config_dir, name)}: {key} needs {", ".join(MOUNT_KEYS)}')
    return mount


def _mount_arguments(config_dir: str, name: str, key: str, child: str, turn: float = 0.0) -> list[str]:
    mount = _mount(config_dir, name, key)
    try:
        values = {k: _finite(float(mount.get(k, 0.0) if k in ('roll', 'pitch') else mount[k])) for k in MOUNT_KEYS}
    except KeyError as ex:
        raise RuntimeError(f'{os.path.join(config_dir, name)}: {key} has no {ex.args[0]}') from ex
    except (TypeError, ValueError) as ex:
        raise RuntimeError(f'{os.path.join(config_dir, name)}: {key}: {ex}') from ex
    values['yaw'] -= turn
    return [a for k, v in values.items() for a in (f'--{k}', str(v))] + ['--frame-id', 'base_link', '--child-frame-id', child]


def laser_tf_arguments(config_dir: str) -> list[str]:
    """base_link -> laser. The mount says where the sensor's front points, front_deg which angle the sensor calls its front."""
    mount = _mount(config_dir, LASER_MOUNT, 'base_link_to_laser')
    if mount.get('roll') or mount.get('pitch'):
        # Tilted after the turn by front_deg, it would tilt the wrong way; SLAM needs a level scan anyway.
        raise RuntimeError(f'{os.path.join(config_dir, LASER_MOUNT)}: the LiDAR must be level, roll and pitch 0')
    return _mount_arguments(config_dir, LASER_MOUNT, 'base_link_to_laser', 'laser', math.radians(_lidar(config_dir)[2]))


def camera_tf_arguments(config_dir: str) -> list[str]:
    """base_link -> camera_link. The driver publishes the frames below camera_link, from the factory calibration."""
    return _mount_arguments(config_dir, CAMERA_MOUNT, 'base_link_to_camera_link', 'camera_link')
