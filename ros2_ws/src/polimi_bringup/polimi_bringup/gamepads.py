"""Gamepads by control name: each pad's file gives its ID and its own numbers, joy_reference.yaml what each number in /joy
means, joy_shaper.yaml which control does what. Tested on the host, where ROS is not installed."""
from __future__ import annotations

import pathlib
import re
from collections.abc import Collection, Mapping, Sequence
from typing import Any, NamedTuple

import yaml

AXIS_ACTIONS = ('drive_forward', 'brake_and_reverse', 'steer', 'change_speed_limit', 'change_steering_limit')
BUTTON_ACTIONS = ('emergency_stop', 'clear_emergency_stop')
# joy_node's value at rest: +1 for a released trigger, 0 for the rest.
RELEASED = {'LT': 1.0, 'RT': 1.0}
# linux/input-event-codes.h, BTN_JOYSTICK and BTN_GAMEPAD: a pad's dongle can also be a keyboard and a mouse, with the same ID.
GAMEPAD_KEYS = (0x120, 0x130)


class Numbers(NamedTuple):
    """Control name to number; None for a control the pad does not have."""
    axes: dict[str, int | None]
    buttons: dict[str, int | None]


class Gamepad(NamedTuple):
    name: str
    id: str
    numbers: Numbers


def _load(path: pathlib.Path) -> dict[str, Any]:
    try:
        content = yaml.safe_load(path.read_text())
    except yaml.YAMLError as ex:
        raise RuntimeError(f'{path}: {ex}') from ex
    if not isinstance(content, dict):
        raise RuntimeError(f'{path} is empty or not a list of "name: value"')
    return content


def _numbers(path: pathlib.Path, content: dict[str, Any], kind: str) -> dict[str, int | None]:
    given = content.get(kind)
    if not isinstance(given, dict):
        raise RuntimeError(f'{path}: no {kind}')
    numbers: dict[str, int | None] = {}
    for control, number in given.items():
        if number != 'none' and (type(number) is not int or number < 0):
            raise RuntimeError(f'{path}: {kind}: {control} must be a number from 0, or none, not {number}')
        if number in numbers.values():
            raise RuntimeError(f'{path}: {kind}: {number} is there twice')
        numbers[str(control)] = None if number == 'none' else number
    return numbers


def load_reference(path: str | pathlib.Path) -> Numbers:
    path = pathlib.Path(path)
    content = _load(path)
    reference = Numbers(_numbers(path, content, 'axes'), _numbers(path, content, 'buttons'))
    for kind, numbers in reference._asdict().items():
        if set(numbers.values()) != set(range(len(numbers))):
            raise RuntimeError(f'{path}: {kind} must use every number from 0 to {len(numbers) - 1}')
    return reference


def load_gamepads(folder: str | pathlib.Path, reference: Numbers) -> dict[str, Gamepad]:
    """Every file in folder, by the pad's ID."""
    folder = pathlib.Path(folder)
    pads: dict[str, Gamepad] = {}
    paths = sorted(folder.glob('*.yaml'))
    if not paths:
        raise RuntimeError(f'{folder} has no gamepad files')
    for path in paths:
        content = _load(path)
        pad_id = str(content.get('id'))
        if not re.fullmatch(r'[0-9a-f]{4}:[0-9a-f]{4}', pad_id):
            raise RuntimeError(f'{path}: id must be like 2dc8:310a, not {pad_id}')
        if pad_id in pads:
            raise RuntimeError(f'{path}: another file has the id {pad_id} too')
        numbers = Numbers(_numbers(path, content, 'axes'), _numbers(path, content, 'buttons'))
        for kind in Numbers._fields:
            wanted, given = set(getattr(reference, kind)), set(getattr(numbers, kind))
            if given - wanted:
                raise RuntimeError(f'{path}: {kind}: unknown {", ".join(sorted(given - wanted))}')
            if wanted - given:
                raise RuntimeError(f'{path}: {kind}: no {", ".join(sorted(wanted - given))} (none if the pad has none)')
        pads[pad_id] = Gamepad(str(content.get('name', path.stem)), pad_id, numbers)
    return pads


def load_controls(path: str | pathlib.Path) -> dict[str, str]:
    """joy_shaper.yaml's action to control name. Not ROS parameters: ROS reads a plain Y as true."""
    path = pathlib.Path(path)
    try:
        controls = _load(path)['joy_shaper']['ros__parameters']['controls']
        return {str(action): str(control) for action, control in controls.items()}
    except (KeyError, TypeError, AttributeError) as ex:
        raise RuntimeError(f'{path}: no controls') from ex


def positions(controls: Mapping[str, str], reference: Numbers) -> dict[str, int]:
    """Where each action's control is in /joy."""
    if set(controls) != {*AXIS_ACTIONS, *BUTTON_ACTIONS}:
        wrong = sorted(set(controls) ^ {*AXIS_ACTIONS, *BUTTON_ACTIONS})
        raise RuntimeError(f'joy_shaper.yaml: controls: missing or unknown: {", ".join(wrong)}')
    found: dict[str, int] = {}
    for actions, kind in ((AXIS_ACTIONS, 'axes'), (BUTTON_ACTIONS, 'buttons')):
        numbers = getattr(reference, kind)
        for action in actions:
            if controls[action] not in numbers:
                raise RuntimeError(f'joy_shaper.yaml: {action}: {controls[action]} is not one of the {kind}: {", ".join(numbers)}')
            found[action] = numbers[controls[action]]
    return found


def pick(connected: Sequence[tuple[str, str]], pads: Mapping[str, Gamepad],
         used: Collection[str]) -> tuple[Gamepad | None, str]:
    """The pad that drives, from the (ID, name) of each connected one, and what to log. None: nothing goes to /joy."""
    if not connected:
        return None, 'no gamepad is connected'
    if len(connected) > 1:
        names = ', '.join(name for _, name in connected)
        return None, f'{len(connected)} gamepads are connected ({names}), so none is used: disconnect all, then connect one'
    pad_id, name = connected[0]
    if pad_id not in pads:
        return None, f'gamepad ignored: {name}, id {pad_id}, has no file'
    pad = pads[pad_id]
    missing = sorted(c for numbers in pad.numbers for c, n in numbers.items() if n is None and c in used)
    if missing:
        return None, f'gamepad ignored: {pad.name} has no {", ".join(missing)}, which joy_shaper.yaml uses'
    return pad, f'gamepad: {pad.name}'


def convert(pad: Gamepad, reference: Numbers, axes: Sequence[float], buttons: Sequence[int]) -> tuple[list[float], list[int]]:
    """The pad's own axes and buttons in the reference order."""
    def reorder(kind: str, values: Sequence[Any], rest: Mapping[str, float]) -> list[Any]:
        numbers = getattr(pad.numbers, kind)
        out: list[Any] = [0] * len(numbers)
        for control, slot in getattr(reference, kind).items():
            number = numbers[control]
            if number is not None and number >= len(values):
                raise ValueError(f'{pad.name}: {control} is number {number} of the {kind}, but the pad sends {len(values)}')
            out[slot] = rest.get(control, 0) if number is None else values[number]
        return out

    return [float(a) for a in reorder('axes', axes, RELEASED)], reorder('buttons', buttons, {})


def connected_gamepads(sysfs: str | pathlib.Path = '/sys/class/input') -> list[tuple[str, str]]:
    """The (ID, name) of each gamepad Linux has now."""
    found = []
    for device in sorted(pathlib.Path(sysfs).glob('event*/device')):
        try:
            words = (device / 'capabilities' / 'key').read_text().split()
            keys = int(''.join(word.zfill(16) for word in words), 16)
            if any(keys >> key & 1 for key in GAMEPAD_KEYS):
                pad_id = ':'.join((device / 'id' / part).read_text().strip() for part in ('vendor', 'product'))
                found.append((pad_id, (device / 'name').read_text().strip()))
        except (OSError, ValueError):
            continue  # disconnected while it was read
    return found
