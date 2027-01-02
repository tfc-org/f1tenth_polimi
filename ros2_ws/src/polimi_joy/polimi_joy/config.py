"""The joystick's files (config_dir), checked, for the launch files, the nodes and make joy: plain data, tested on the host, where
ROS is not installed."""
from __future__ import annotations

import os
from typing import Any

import yaml

from polimi_joy.gamepads import Numbers, load_controls, load_gamepads, load_reference, positions
from polimi_joy.joy_shaping import SETTINGS, setting_problems

GAMEPADS = 'car/gamepads'
JOY_NODE = 'car/joy_node.yaml'
JOY_SHAPER = 'car/joy_shaper.yaml'
JOY_REFERENCE = 'car/joy_reference.yaml'
MUX = 'car/mux.yaml'


def load(config_dir: str, name: str) -> dict[str, Any]:
    path = os.path.join(config_dir, name)
    try:
        with open(path) as f:
            content = yaml.safe_load(f)
    except FileNotFoundError as ex:
        raise RuntimeError(f'{path} is missing: make jet-sync, on the laptop') from ex
    if not isinstance(content, dict):
        raise RuntimeError(f'{path} is empty or not a list of "name: value"')
    return content


def joy_reference(config_dir: str) -> Numbers:
    load(config_dir, JOY_REFERENCE)
    return load_reference(os.path.join(config_dir, JOY_REFERENCE))


def controls(config_dir: str) -> dict[str, str]:
    load(config_dir, JOY_SHAPER)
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
        settings = load(config_dir, JOY_NODE)['joy']['ros__parameters']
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
        settings = dict(load(config_dir, JOY_SHAPER)['joy_shaper']['ros__parameters'])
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


def gamepad_timeout(config_dir: str) -> float:
    """How long, in s, the mux keeps the gamepad after its last message."""
    return _timeouts(config_dir)[1]


def stop_timeout(config_dir: str) -> float:
    """How long, in s, the mux keeps the emergency stop after its last message."""
    return _timeouts(config_dir)[0]


def _timeouts(config_dir: str) -> tuple[float, float]:
    """Of the emergency stop and of the gamepad. The file is checked: the stop has to win over every other input, then the gamepad,
    and each lets go when it is lost: for the mux, a timeout of 0 is no timeout."""
    path = os.path.join(config_dir, MUX)
    try:
        inputs = load(config_dir, MUX)['ackermann_mux']['ros__parameters']['topics']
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
    stop, gamepad = ([(timeout, priority) for topic, timeout, priority in rows.values() if topic == name]
                     for name in ('emergency/joy/stop', 'manual/joy/drive'))
    others = [priority for topic, _, priority in rows.values() if topic not in ('emergency/joy/stop', 'manual/joy/drive')]
    if len(stop) != 1 or len(gamepad) != 1 or not stop[0][1] > gamepad[0][1] > max(others, default=0):
        raise RuntimeError(f'{path}: the emergency stop (topic emergency/joy/stop) and the gamepad (topic manual/joy/drive) must be '
                           'there once each, with the highest priority and the next one')
    return stop[0][0], gamepad[0][0]
