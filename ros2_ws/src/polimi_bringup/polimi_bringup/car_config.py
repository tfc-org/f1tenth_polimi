"""The car's files (config_dir), checked, for the launch files and the nodes: plain data, tested on the host, where ROS is not
installed."""
from __future__ import annotations

import math
import os
from typing import Any

import yaml

from polimi_bringup.gamepads import Numbers, load_controls, load_gamepads, load_reference, positions
from polimi_bringup.joy_shaping import SETTINGS, setting_problems

CAMERA_DRIVER = 'car/camera.yaml'
LASER_MOUNT = 'car/laser_mount.yaml'
CAMERA_MOUNT = 'car/camera_mount.yaml'
LIDAR = 'car/lidar.yaml'
GAMEPADS = 'car/gamepads'
JOY_NODE = 'car/joy_node.yaml'
JOY_SHAPER = 'car/joy_shaper.yaml'
JOY_REFERENCE = 'car/joy_reference.yaml'
MUX = 'car/mux.yaml'
LIDAR_RATES_HZ = (15.0, 20.0, 25.0, 30.0, 40.0)   # the SL450's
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


def joy_reference(config_dir: str) -> Numbers:
    _load(config_dir, JOY_REFERENCE)
    return load_reference(os.path.join(config_dir, JOY_REFERENCE))


def controls(config_dir: str) -> dict[str, str]:
    _load(config_dir, JOY_SHAPER)
    return load_controls(os.path.join(config_dir, JOY_SHAPER))


def gamepads_folder(config_dir: str) -> str:
    """The gamepads' files, all checked: a wrong one stops the launch, also for a pad that is not connected."""
    folder = os.path.join(config_dir, GAMEPADS)
    if not os.path.isdir(folder):
        raise RuntimeError(f'{folder} is missing: make jet-sync, on the laptop')
    load_gamepads(folder, joy_reference(config_dir))
    return folder


def joy_node_values(config_dir: str) -> tuple[float, float]:
    """joy_node's deadzone and rate."""
    path = os.path.join(config_dir, JOY_NODE)
    try:
        settings = _load(config_dir, JOY_NODE)['joy']['ros__parameters']
        deadzone, rate = settings['deadzone'], settings['autorepeat_rate']
    except (KeyError, TypeError) as ex:
        raise RuntimeError(f'{path}: joy: ros__parameters: needs deadzone and autorepeat_rate: {ex}') from ex
    if type(deadzone) is not float or not 0.0 <= deadzone < 1.0:
        raise RuntimeError(f'{path}: deadzone must be in [0, 1), with a decimal point, like 0.01, not {deadzone}')
    slowest = 1.0 / gamepad_timeout(config_dir)
    if type(rate) is not float or not rate > slowest:
        raise RuntimeError(f'{path}: autorepeat_rate must be above {slowest:.3g} Hz (1 / the joystick timeout in {MUX}), '
                           f'with a decimal point, like 20.0, not {rate}')
    return deadzone, rate


def joy_node_file(config_dir: str) -> str:
    joy_node_values(config_dir)
    return os.path.join(config_dir, JOY_NODE)


def joy_shaper_file(config_dir: str) -> str:
    """joy_shaper's file. A wrong setting stops the launch: in the node it would crash and start again for ever."""
    path = os.path.join(config_dir, JOY_SHAPER)
    try:
        settings = dict(_load(config_dir, JOY_SHAPER)['joy_shaper']['ros__parameters'])
    except (KeyError, TypeError) as ex:
        raise RuntimeError(f'{path} must start with joy_shaper: and ros__parameters:') from ex
    settings.pop('controls', None)
    if wrong := sorted(set(settings) ^ set(SETTINGS)):
        raise RuntimeError(f'{path}: missing or unknown: {", ".join(wrong)}')
    problems = [f'{n} must be a number with a decimal point, like 3.0, not {settings[n]}' for n in SETTINGS
                if type(settings[n]) is not float]
    if problems := problems or setting_problems(settings):
        raise RuntimeError(f'{path}: {"; ".join(problems)}')
    positions(controls(config_dir), joy_reference(config_dir))
    return os.path.join(config_dir, JOY_SHAPER)


def mux_file(config_dir: str) -> str:
    gamepad_timeout(config_dir)
    return os.path.join(config_dir, MUX)


def gamepad_timeout(config_dir: str) -> float:
    """How long, in s, the mux keeps the gamepad after its last message. The file is checked: the gamepad has to win over every
    other input, and let go when it is lost: for the mux, a timeout of 0 is no timeout."""
    path = os.path.join(config_dir, MUX)
    try:
        inputs = _load(config_dir, MUX)['ackermann_mux']['ros__parameters']['topics']
        rows: dict[str, tuple[str, float, int]] = {
            str(name): (row['topic'], row['timeout'], row['priority']) for name, row in inputs.items()}
    except (KeyError, TypeError, AttributeError) as ex:
        raise RuntimeError(f'{path}: every input under ackermann_mux: ros__parameters: topics: needs topic, timeout and '
                           f'priority: {ex}') from ex
    for name, (_, timeout, priority) in rows.items():
        if type(timeout) is not float or not timeout > 0.0:
            raise RuntimeError(f'{path}: {name}: timeout must be above 0, with a decimal point, like 0.2, not {timeout}')
        if type(priority) is not int or not 1 <= priority <= 255:
            raise RuntimeError(f'{path}: {name}: priority must be a whole number from 1 to 255, not {priority}')
    gamepad = [(timeout, priority) for topic, timeout, priority in rows.values() if topic == 'manual/joy/drive']
    others = [priority for topic, _, priority in rows.values() if topic != 'manual/joy/drive']
    if len(gamepad) != 1 or gamepad[0][1] <= max(others, default=0):
        raise RuntimeError(f'{path}: the gamepad (topic manual/joy/drive) must be there once, with the highest priority')
    return gamepad[0][0]


def _finite(number: float) -> float:
    if not math.isfinite(number):
        raise ValueError(f'{number} is not a finite number')
    return number


def _lidar(config_dir: str) -> tuple[str, float, float]:
    lidar = _load(config_dir, LIDAR)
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
    fps = _load(config_dir, CAMERA_DRIVER).get('color_fps')
    return float(fps) if fps else None


def _mount(config_dir: str, name: str, key: str) -> dict[str, Any]:
    mount = _load(config_dir, name).get(key)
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
