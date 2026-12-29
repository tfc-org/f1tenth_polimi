"""Every gamepad ends in joy_reference.yaml's numbers, found by its ID; a wrong file is refused by name; joy_shaper.yaml's
actions are on the controls it names."""
import pathlib
from typing import Any

import pytest
import yaml

from polimi_bringup.gamepads import (Gamepad, connected_gamepads, convert, load_controls, load_gamepads, load_reference, pick,
                                     positions)

CONFIG = pathlib.Path(__file__).parents[3] / 'config' / 'car'
REPO = pathlib.Path(__file__).parents[4]
REFERENCE = load_reference(CONFIG / 'joy_reference.yaml')
CONTROLS = load_controls(CONFIG / 'joy_shaper.yaml')
GOOD: dict[str, Any] = {'name': 'Other pad', 'id': '054c:0ce6',
                        'axes': {c: len(REFERENCE.axes) - 1 - (n or 0) for c, n in REFERENCE.axes.items()},
                        'buttons': {c: (n or 0) + 2 for c, n in REFERENCE.buttons.items()}}


def _pads(folder: pathlib.Path, change: dict[str, Any] | None = None) -> dict[str, Gamepad]:
    (folder / 'other.yaml').write_text(yaml.safe_dump(GOOD | (change or {})))
    return load_gamepads(folder, REFERENCE)


def test_the_reference_is_the_jetsons_8bitdo() -> None:
    assert list(REFERENCE.axes) == ['left_x', 'left_y', 'LT', 'right_x', 'right_y', 'RT', 'dpad_x', 'dpad_y']
    assert list(REFERENCE.buttons) == ['A', 'B', 'X', 'Y', 'LB', 'RB', 'back', 'start', 'home', 'left_press', 'right_press']


def test_the_actions_are_where_their_controls_are() -> None:
    assert positions(CONTROLS, REFERENCE) == {
        'drive_forward': 5, 'brake_and_reverse': 2, 'steer': 0, 'change_speed_limit': 7, 'change_steering_limit': 6,
        'emergency_stop': 5, 'clear_emergency_stop': 7}


@pytest.mark.parametrize(('change', 'problem'), [
    ({'emergency_stop': 'RBB'}, 'emergency_stop: RBB is not one of the buttons'),
    ({'emergency_stop': 'RT'}, 'emergency_stop: RT is not one of the buttons'),
    ({'steer': 'A'}, 'steer: A is not one of the axes'),
    ({'emergency_stopp': 'RB'}, 'missing or unknown: emergency_stopp'),
])
def test_a_wrong_name_in_the_profile_is_refused(change: dict[str, str], problem: str) -> None:
    with pytest.raises(RuntimeError, match=problem):
        positions(CONTROLS | change, REFERENCE)


def test_an_action_left_out_of_the_profile_is_refused() -> None:
    with pytest.raises(RuntimeError, match='missing or unknown: emergency_stop'):
        positions({a: c for a, c in CONTROLS.items() if a != 'emergency_stop'}, REFERENCE)


@pytest.mark.parametrize('folder', ['ros2_ws/config/car/gamepads', 'scripts/sim/gamepads'])
def test_our_own_files_give_the_reference(folder: str) -> None:
    if not (REPO / folder).exists():
        pytest.skip('only src is mounted')
    for pad in load_gamepads(REPO / folder, REFERENCE).values():
        # Each number the pad sends says which control it is.
        sent = {number: i + 100 for i, number in enumerate(pad.numbers.axes.values())}
        axes, _ = convert(pad, REFERENCE, [sent.get(i, 0) for i in range(16)], [0] * 16)
        assert axes == [sent[pad.numbers.axes[c]] for c in REFERENCE.axes]
        for control, slot in REFERENCE.buttons.items():
            pressed = [int(i == pad.numbers.buttons[control]) for i in range(16)]
            assert convert(pad, REFERENCE, [0.0] * 8, pressed)[1] == [int(i == slot) for i in range(len(REFERENCE.buttons))]


def test_the_macs_pad() -> None:
    if not (REPO / 'scripts/sim/gamepads').exists():
        pytest.skip('only src is mounted')
    pad = load_gamepads(REPO / 'scripts/sim/gamepads', REFERENCE)['2dc8:301b']
    # Checked by hand on 28 Dec 2026: RT is axis 4, LT 5, RB button 7, "+" 11.
    axes, buttons = convert(pad, REFERENCE, [0.1, 0.2, 0.3, 0.4, -1.0, 1.0, 0.0, 1.0], [int(i == 7) for i in range(16)])
    assert axes == [0.1, 0.2, 1.0, 0.3, 0.4, -1.0, 0.0, 1.0]
    assert buttons == [int(i == 5) for i in range(11)]
    assert convert(pad, REFERENCE, axes, [int(i == 11) for i in range(16)])[1] == [int(i == 7) for i in range(11)]


def test_a_control_the_pad_does_not_have_stays_at_rest(tmp_path: pathlib.Path) -> None:
    pad = _pads(tmp_path, {'axes': GOOD['axes'] | {'LT': 'none', 'left_y': 'none'},
                           'buttons': GOOD['buttons'] | {'home': 'none'}})['054c:0ce6']
    axes, buttons = convert(pad, REFERENCE, [0.5] * 8, [1] * 13)
    assert (axes[2], axes[1], axes[5]) == (1.0, 0.0, 0.5)   # a trigger rests at +1
    assert (buttons[8], buttons[5]) == (0, 1)


def test_a_pad_that_sends_less_than_its_file_says_is_an_error(tmp_path: pathlib.Path) -> None:
    pad = _pads(tmp_path)['054c:0ce6']
    with pytest.raises(ValueError, match='Other pad: left_press is number 11 of the buttons, but the pad sends 11'):
        convert(pad, REFERENCE, [0.0] * 8, [0] * 11)


@pytest.mark.parametrize(('change', 'problem'), [
    ({'id': '54c:ce6'}, 'id must be like 2dc8:310a, not 54c:ce6'),
    ({'id': None}, 'id must be like'),
    ({'axes': None}, 'no axes'),
    ({'buttons': GOOD['buttons'] | {'RBB': 40}}, 'buttons: unknown RBB'),
    ({'buttons': {c: n for c, n in GOOD['buttons'].items() if c != 'RB'}}, 'buttons: no RB'),
    ({'buttons': GOOD['buttons'] | {'RB': 2}}, 'buttons: 2 is there twice'),
    ({'buttons': GOOD['buttons'] | {'RB': -1}}, 'RB must be a number from 0, or none, not -1'),
    ({'buttons': GOOD['buttons'] | {'RB': '5'}}, 'RB must be a number'),
    ({'buttons': GOOD['buttons'] | {'RB': True}}, 'RB must be a number'),
])
def test_a_wrong_file_is_refused_by_name(tmp_path: pathlib.Path, change: dict[str, Any], problem: str) -> None:
    with pytest.raises(RuntimeError, match=f'other.yaml: .*{problem}'):
        _pads(tmp_path, change)


def test_two_files_for_one_id_and_no_files_are_refused(tmp_path: pathlib.Path) -> None:
    with pytest.raises(RuntimeError, match='has no gamepad files'):
        load_gamepads(tmp_path, REFERENCE)
    (tmp_path / 'first.yaml').write_text(yaml.safe_dump(GOOD))
    with pytest.raises(RuntimeError, match='other.yaml: another file has the id 054c:0ce6 too'):
        _pads(tmp_path)


def test_the_connected_pad_is_picked_by_its_id(tmp_path: pathlib.Path) -> None:
    pads, used = _pads(tmp_path), CONTROLS.values()
    assert pick([('054c:0ce6', 'any name')], pads, used) == (pads['054c:0ce6'], 'gamepad: Other pad')
    assert pick([], pads, used)[0] is None
    assert pick([('1234:5678', 'New pad')], pads, used) == (None, 'gamepad ignored: New pad, id 1234:5678, has no file')
    pad, text = pick([('054c:0ce6', 'one'), ('1234:5678', 'two')], pads, used)
    assert pad is None and text.startswith('2 gamepads are connected (one, two)')


def test_a_pad_without_a_control_the_profile_uses_is_ignored(tmp_path: pathlib.Path) -> None:
    no_rb = _pads(tmp_path, {'buttons': GOOD['buttons'] | {'RB': 'none'}})
    assert pick([('054c:0ce6', '')], no_rb, CONTROLS.values()) == (
        None, 'gamepad ignored: Other pad has no RB, which joy_shaper.yaml uses')
    no_home = _pads(tmp_path, {'buttons': GOOD['buttons'] | {'home': 'none'}})
    assert pick([('054c:0ce6', '')], no_home, CONTROLS.values())[0] is not None


def _device(sysfs: pathlib.Path, event: str, name: str, keys: str, vendor: str = '2dc8', product: str = '310a') -> None:
    device = sysfs / event / 'device'
    for file, text in {'name': name, 'id/vendor': vendor, 'id/product': product, 'capabilities/key': keys}.items():
        (device / file).parent.mkdir(parents=True, exist_ok=True)
        (device / file).write_text(text + '\n')


def test_the_dongles_keyboard_and_mouse_are_not_gamepads(tmp_path: pathlib.Path) -> None:
    # As the Jetson lists them (28 Dec 2026): 64-bit hexadecimal words, the highest first, without their leading zeros.
    _device(tmp_path, 'event5', '8BitDo Ultimate 2C Wireless Controller', '7cdb000000000000 0 0 0 0')
    _device(tmp_path, 'event6', '8BitDo Keyboard', '3f00033fff 0 0 483ffff17aff32d bfd4444600000000 1 '
            '130ff38b17d007 ffff7bfad9415fff ffbeffdfffefffff fffffffffffffffe')
    _device(tmp_path, 'event7', '8BitDo Mouse', '70000 0 0 0 0')
    _device(tmp_path, 'event0', 'gpio-keys', '2 0 0 10000000000000 0', '0001', '0001')
    _device(tmp_path, 'event1', 'NVIDIA Jetson Orin Nano HDA HDMI/DP,pcm=3', '0', '0000', '0000')
    (tmp_path / 'event9' / 'device').mkdir(parents=True)   # gone while it was read
    assert connected_gamepads(tmp_path) == [('2dc8:310a', '8BitDo Ultimate 2C Wireless Controller')]
