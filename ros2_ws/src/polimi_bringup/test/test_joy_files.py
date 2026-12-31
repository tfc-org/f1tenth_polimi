"""joy_node.yaml, joy_shaper.yaml and mux.yaml are edited without a new image, so the launch checks them: a wrong one stops it by name."""
import pathlib
import re
import shutil

import pytest
import yaml

from polimi_bringup.car_config import gamepad_timeout, joy_node_file, joy_node_values, joy_shaper_file, mux_file

CAR = pathlib.Path(__file__).parents[3] / 'config' / 'car'


@pytest.fixture
def config(tmp_path: pathlib.Path) -> pathlib.Path:
    (tmp_path / 'car').mkdir()
    for name in ('joy_node.yaml', 'joy_shaper.yaml', 'joy_reference.yaml', 'mux.yaml'):
        shutil.copy(CAR / name, tmp_path / 'car')
    return tmp_path


def _change(config: pathlib.Path, name: str, old: str, new: str) -> None:
    text, count = re.subn(old, new, (config / 'car' / name).read_text(), flags=re.MULTILINE)
    assert count == 1
    (config / 'car' / name).write_text(text)


def test_our_files_are_good(config: pathlib.Path) -> None:
    assert joy_node_file(str(config)) == str(config / 'car/joy_node.yaml')
    assert joy_node_values(str(config)) == (0.01, 20.0)
    assert joy_shaper_file(str(config)) == str(config / 'car/joy_shaper.yaml')
    assert gamepad_timeout(str(config)) == 0.2
    assert mux_file(str(config)) == str(config / 'car/mux.yaml')


@pytest.mark.parametrize(('old', 'new', 'message'), [
    ('max_speed: 2.5', 'max_speed: 3', 'max_speed must be a number with a decimal point, like 3.0, not 3'),
    ('max_speed: 2.5', 'max_speed: 2,5', 'max_speed must be a number with a decimal point, like 3.0, not 2,5'),
    ('max_speed: 2.5', 'max_speed: 6.0', r'max_speed must be in \[speed_step, top_speed_mps\], now \[0.5, 5.0\]'),
    ('max_speed: 2.5', 'max_sped: 2.5', 'missing or unknown: max_sped, max_speed'),
    ('speed_step: 0.5', 'speed_step: 0.0', 'max_speed must be in'),
    ('max_reverse: 1.0', 'max_reverse: 5.5', r'max_reverse must be in \[0, 5.0\]'),
    ('max_steer: 1.0', 'max_steer: 1.1', 'max_steer must be in'),
    ('steer_expo: 0.6', 'steer_expo: 1.5', 'steer_expo must be in'),
    ('steer_deadzone: 0.05', 'steer_deadzone: 1.0', 'steer_deadzone must be in'),
    ('enable_threshold: 0.05', 'enable_threshold: 0.5', r'enable_threshold must be in \[0, 0.5\)'),
    ('full_lock_rad: 0.34', 'full_lock_rad: 0.0', 'full_lock_rad must be above 0'),
    ('emergency_stop: RB', 'emergency_stop: RBB', 'emergency_stop: RBB is not one of the buttons'),
    ('^joy_shaper:', 'shaper:', 'must start with joy_shaper:'),
])
def test_a_wrong_joy_shaper_file_stops(config: pathlib.Path, old: str, new: str, message: str) -> None:
    _change(config, 'joy_shaper.yaml', ('(?<!clear_)' if old.startswith('emergency') else '') + old, new)
    with pytest.raises(RuntimeError, match=f'joy_shaper.yaml.*{message}'):
        joy_shaper_file(str(config))


@pytest.mark.parametrize(('old', 'new', 'message'), [
    ('autorepeat_rate: 20.0', 'autorepeat_rate: 0.0', 'autorepeat_rate must be above 5 Hz'),
    ('autorepeat_rate: 20.0', 'autorepeat_rate: 20', 'with a decimal point, like 20.0, not 20'),
    ('deadzone: 0.01', 'deadzone: 1.0', r'deadzone must be in \[0, 1\)'),
    ('deadzone: 0.01', 'dedzone: 0.01', "needs deadzone and autorepeat_rate: 'deadzone'"),
    ('^joy:', 'pad:', "'joy'"),
])
def test_a_wrong_joy_node_file_stops(config: pathlib.Path, old: str, new: str, message: str) -> None:
    _change(config, 'joy_node.yaml', old, new)
    with pytest.raises(RuntimeError, match=f'joy_node.yaml.*{message}'):
        joy_node_file(str(config))


@pytest.mark.parametrize(('old', 'new', 'message'), [
    ('priority: 99', 'priority: 100', 'the gamepad .topic manual/joy/drive. must be there once, with the highest priority'),
    ('priority: 10$', 'priority: 200', 'the highest priority'),
    ('topic   : manual/joy/drive$', 'topic   : manual/joy/drve', 'the highest priority'),
    ('priority: 100', 'priority: 300', 'joystick: priority must be a whole number from 1 to 255, not 300'),
    ('priority: 10$', 'priority: 0', 'navigation: priority must be a whole number from 1 to 255, not 0'),
    (r'timeout : 0.2\n        priority: 100', 'timeout : 0.0\n        priority: 100', 'joystick: timeout must be above 0'),
    (r'timeout : 0.2\n        priority: 100', 'timeout : 1\n        priority: 100', 'with a decimal point, like 0.2, not 1'),
    (r'        timeout : 0.2\n        priority: 100', '        priority: 100', "needs topic, timeout and priority: 'timeout'"),
    ('^ackermann_mux:', 'mux:', "'ackermann_mux'"),
])
def test_a_wrong_mux_file_stops(config: pathlib.Path, old: str, new: str, message: str) -> None:
    _change(config, 'mux.yaml', old, new)
    with pytest.raises(RuntimeError, match=f'mux.yaml.*{message}'):
        mux_file(str(config))


def test_the_gamepad_has_to_send_faster_than_the_muxs_timeout(config: pathlib.Path) -> None:
    _change(config, 'mux.yaml', r'timeout : 0.2\n        priority: 100', 'timeout : 0.04\n        priority: 100')
    with pytest.raises(RuntimeError, match=r'joy_node.yaml.*above 25 Hz .*car/mux.yaml'):
        joy_node_file(str(config))


def test_the_mux_has_the_three_inputs() -> None:
    topics = yaml.safe_load((CAR / 'mux.yaml').read_text())['ackermann_mux']['ros__parameters']['topics']
    assert topics == {
        'navigation': {'topic': 'auto/drive', 'timeout': 0.2, 'priority': 10},
        'keyboard': {'topic': 'manual/key/drive', 'timeout': 0.2, 'priority': 99},
        'joystick': {'topic': 'manual/joy/drive', 'timeout': 0.2, 'priority': 100},
    }
