"""The car's measured files (config_dir) as launch arguments: plain data, tested on the host, where ROS is not installed."""
from __future__ import annotations

import math
import os
from typing import Any

import yaml

from polimi_bringup.gamepads import load_gamepads, load_reference

CAMERA_DRIVER = 'car/camera.yaml'
LASER_MOUNT = 'car/laser_mount.yaml'
CAMERA_MOUNT = 'car/camera_mount.yaml'
LIDAR = 'car/lidar.yaml'
GAMEPADS = 'car/gamepads'
MOUNT_KEYS = ('x', 'y', 'z', 'roll', 'pitch', 'yaw')


def _load(config_dir: str, name: str) -> dict[str, Any]:
    path = os.path.join(config_dir, name)
    try:
        with open(path) as f:
            content = yaml.safe_load(f)
    except FileNotFoundError as ex:
        raise RuntimeError(f'{path} is missing: make jet-sync, on the laptop') from ex
    if not isinstance(content, dict):
        raise RuntimeError(f'{path} is empty or not a list of "name: value"')
    return content


def camera_driver_file(config_dir: str) -> str:
    """The camera driver's file. polimi_car checks the names in it."""
    _load(config_dir, CAMERA_DRIVER)   # a missing one stops here, with a message that says how to send it
    return os.path.join(config_dir, CAMERA_DRIVER)


def gamepads_folder(config_dir: str, reference: str) -> str:
    """The gamepads' files, all checked: a wrong one stops the launch, also for a pad that is not connected."""
    folder = os.path.join(config_dir, GAMEPADS)
    if not os.path.isdir(folder):
        raise RuntimeError(f'{folder} is missing: make jet-sync, on the laptop')
    load_gamepads(folder, load_reference(reference))
    return folder


def _lidar(config_dir: str) -> tuple[str, float, float]:
    lidar = _load(config_dir, LIDAR)
    try:
        return str(lidar['address']), float(lidar['rate_hz']), float(lidar['front_deg'])
    except KeyError as ex:
        raise RuntimeError(f'{os.path.join(config_dir, LIDAR)} has no {ex.args[0]}') from ex
    except (TypeError, ValueError) as ex:
        raise RuntimeError(f'{os.path.join(config_dir, LIDAR)}: {ex}') from ex


def lidar_arguments(config_dir: str) -> dict[str, str]:
    """For polimi_car's hardware.launch.py. 40.0 in the file goes out as 40, the way the driver writes its rates."""
    address, rate, _ = _lidar(config_dir)
    return {'lidar_ip': address, 'lidar_rate': f'{rate:g}'}


def lidar_rate(config_dir: str) -> float:
    return _lidar(config_dir)[1]


def camera_fps(config_dir: str) -> float | None:
    fps = _load(config_dir, CAMERA_DRIVER).get('color_fps')
    return float(fps) if fps else None


def _mount_arguments(config_dir: str, name: str, key: str, child: str, turn: float = 0.0) -> list[str]:
    mount = _load(config_dir, name).get(key, {})
    try:
        values = {k: float(mount.get(k, 0.0)) if k in ('roll', 'pitch') else float(mount[k]) for k in MOUNT_KEYS}
    except KeyError as ex:
        raise RuntimeError(f'{os.path.join(config_dir, name)}: {key} has no {ex.args[0]}') from ex
    except ValueError as ex:
        raise RuntimeError(f'{os.path.join(config_dir, name)}: {key}: {ex}') from ex
    values['yaw'] -= turn
    return [a for k, v in values.items() for a in (f'--{k}', str(v))] + ['--frame-id', 'base_link', '--child-frame-id', child]


def laser_tf_arguments(config_dir: str) -> list[str]:
    """base_link -> laser. The mount says where the sensor's front points, front_deg which angle the sensor calls its front."""
    mount = _load(config_dir, LASER_MOUNT).get('base_link_to_laser', {})
    if mount.get('roll') or mount.get('pitch'):
        # Tilted after the turn by front_deg, it would tilt the wrong way; SLAM needs a level scan anyway.
        raise RuntimeError(f'{os.path.join(config_dir, LASER_MOUNT)}: the LiDAR must be level, roll and pitch 0')
    return _mount_arguments(config_dir, LASER_MOUNT, 'base_link_to_laser', 'laser', math.radians(_lidar(config_dir)[2]))


def camera_tf_arguments(config_dir: str) -> list[str]:
    """base_link -> camera_link. The driver publishes the frames below camera_link, from the factory calibration."""
    return _mount_arguments(config_dir, CAMERA_MOUNT, 'base_link_to_camera_link', 'camera_link')
