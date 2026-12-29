"""The car's files (config_dir), checked, for the launch files and the nodes: plain data, tested on the host, where ROS is not
installed."""
from __future__ import annotations

import math
import os
from typing import Any

import yaml

from polimi_bringup.gamepads import Numbers, load_controls, load_gamepads, load_reference, positions
from polimi_bringup.joy_shaping import DECIMALS, INTEGERS, setting_problems

CAMERA_DRIVER = 'car/camera.yaml'
LASER_MOUNT = 'car/laser_mount.yaml'
CAMERA_MOUNT = 'car/camera_mount.yaml'
LIDAR = 'car/lidar.yaml'
GAMEPADS = 'car/gamepads'
JOY_SHAPER = 'car/joy_shaper.yaml'
JOY_REFERENCE = 'car/joy_reference.yaml'
MUX = 'car/mux.yaml'
OVERRIDES = 'car/f1tenth_stack'
# The files of f1tenth_stack that our launch files use. vesc.yaml joins with the VESC.
OVERRIDABLE = ('joy_teleop.yaml',)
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


def _shaper(config_dir: str) -> dict[str, Any]:
    """joy_shaper's settings. A wrong one stops the launch: in the node it would crash and start again for ever."""
    path = os.path.join(config_dir, JOY_SHAPER)
    try:
        settings = dict(_load(config_dir, JOY_SHAPER)['joy_shaper']['ros__parameters'])
    except (KeyError, TypeError) as ex:
        raise RuntimeError(f'{path} must start with joy_shaper: and ros__parameters:') from ex
    settings.pop('controls', None)
    if wrong := sorted(set(settings) ^ {*INTEGERS, *DECIMALS}):
        raise RuntimeError(f'{path}: missing or unknown: {", ".join(wrong)}')
    problems = [f'{n} must be a whole number, not {settings[n]}' for n in INTEGERS if type(settings[n]) is not int]
    problems += [f'{n} must be a number with a decimal point, like 3.0, not {settings[n]}' for n in DECIMALS
                 if type(settings[n]) is not float]
    if problems := problems or setting_problems(settings):
        raise RuntimeError(f'{path}: {"; ".join(problems)}')
    return settings


def joy_shaper_file(config_dir: str) -> str:
    _shaper(config_dir)
    positions(controls(config_dir), joy_reference(config_dir))
    return os.path.join(config_dir, JOY_SHAPER)


def mux_file(config_dir: str) -> str:
    """The gamepad has to win over every other input, and let go when it is lost: for the mux, a timeout of 0 is no timeout."""
    path = os.path.join(config_dir, MUX)
    try:
        inputs = _load(config_dir, MUX)['ackermann_mux']['ros__parameters']['topics']
        rows = {str(name): (row['topic'], row['timeout'], row['priority']) for name, row in inputs.items()}
    except (KeyError, TypeError, AttributeError) as ex:
        raise RuntimeError(f'{path}: every input under ackermann_mux: ros__parameters: topics: needs topic, timeout and '
                           f'priority: {ex}') from ex
    for name, (_, timeout, priority) in rows.items():
        if type(timeout) is not float or not timeout > 0.0:
            raise RuntimeError(f'{path}: {name}: timeout must be above 0, with a decimal point, like 0.2, not {timeout}')
        if type(priority) is not int or not 1 <= priority <= 255:
            raise RuntimeError(f'{path}: {name}: priority must be a whole number from 1 to 255, not {priority}')
    gamepad = [priority for topic, _, priority in rows.values() if topic == 'teleop']
    others = [priority for topic, _, priority in rows.values() if topic != 'teleop']
    if len(gamepad) != 1 or gamepad[0] <= max(others, default=0):
        raise RuntimeError(f'{path}: the gamepad (topic teleop) must be there once, with the highest priority')
    return path


def _fork_file(config_dir: str, name: str, fork: str) -> str:
    """Our copy in car/f1tenth_stack if it is there, else the fork's file. A name that replaces nothing stops the launch."""
    folder = os.path.join(config_dir, OVERRIDES)
    found = [n for n in os.listdir(folder) if not n.startswith('.')] if os.path.isdir(folder) else []
    if wrong := sorted(set(found) - {*OVERRIDABLE, 'README.md'}):
        raise RuntimeError(f'{folder}: {", ".join(wrong)} replaces nothing. The names that do: {", ".join(OVERRIDABLE)}')
    return os.path.join(folder, name) if name in found else fork


def joy_teleop_file(config_dir: str, fork: str) -> str:
    """For joy_node and joy_teleop: ours if it is there, else the fork's. It has to fit joy_shaper, which writes what joy_teleop
    reads: with a larger scale the car goes faster than the gamepad's speed limit, and joy_shaper's emergency stop is
    the speed 0 that the default block sends."""
    path = _fork_file(config_dir, 'joy_teleop.yaml', fork)
    ours, theirs = _load('', path), _shaper(config_dir)
    if missing := [block for block in ('joy', 'joy_teleop') if block not in ours]:
        raise RuntimeError(f'{path} has no {" and no ".join(missing)} block: copy the whole file of f1tenth_stack, then edit it')
    try:
        blocks = ours['joy_teleop']['ros__parameters']
        human, default = blocks['human_control'], blocks['default']
        speed, steer = (human['axis_mappings'][name] for name in ('drive-speed', 'drive-steering_angle'))
        at_rest = default['axis_mappings']['drive-speed']
        rows = [
            ('human_control: topic_name', human['topic_name'], 'teleop'),
            ('human_control: deadman_buttons', human['deadman_buttons'], [theirs['enable_button']]),
            ('human_control: drive-speed axis', speed['axis'], theirs['speed_axis']),
            ('human_control: drive-speed scale', speed['scale'], theirs['speed_scale']),
            ('human_control: drive-speed offset', speed['offset'], 0.0),
            ('human_control: drive-steering_angle axis', steer['axis'], theirs['steer_axis']),
            ('default: topic_name', default['topic_name'], 'teleop'),
            ('default: drive-speed scale', at_rest['scale'], 0.0),
            ('default: drive-speed offset', at_rest['offset'], 0.0),
        ]
    except (KeyError, TypeError) as ex:
        raise RuntimeError(f'{path}: joy_teleop is not complete: {ex}') from ex
    if wrong := [f'{name} is {value}, not {wanted}' for name, value, wanted in rows if value != wanted]:
        raise RuntimeError(f'{path} does not fit joy_shaper: {"; ".join(wrong)}')
    return path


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
