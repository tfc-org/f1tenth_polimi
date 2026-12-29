"""The launch files' choices: one mux named as its config, one joystick chain, every node of ours starts again after a crash."""
import ast
import pathlib

import pytest

LAUNCH_DIR = pathlib.Path(__file__).parents[1] / 'launch'


def test_common_is_one_mux_named_as_its_config() -> None:
    from polimi_bringup.selection import MUX

    assert MUX == {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}


def test_the_mux_is_not_remapped() -> None:
    source = (LAUNCH_DIR / 'common.launch.py').read_text()
    mux_line = next(line for line in source.splitlines() if 'Node(**MUX' in line)
    assert 'remappings' not in mux_line


def _declared(launch_file: str, name: str) -> ast.Call:
    """The DeclareLaunchArgument call for name in launch_file."""
    calls = [node for node in ast.walk(ast.parse((LAUNCH_DIR / launch_file).read_text()))
             if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'DeclareLaunchArgument'
             and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == name]
    assert len(calls) == 1
    return calls[0]


def test_the_car_reads_its_configs_from_the_workspace() -> None:
    defaults = {k.arg: k.value for k in _declared('car.launch.py', 'config_dir').keywords}
    assert isinstance(defaults['default_value'], ast.Constant)
    assert defaults['default_value'].value == '~/ws/config'


def test_the_joystick_chain_is_common() -> None:
    car, common = ((LAUNCH_DIR / name).read_text() for name in ('car.launch.py', 'common.launch.py'))
    assert 'Node(**JOY_SHAPER' in common and 'Node(**JOY_SHAPER' not in car


def test_the_bridge_starts_after_every_file_is_checked() -> None:
    # make jet-start takes a running bridge as proof that every file is good.
    car = (LAUNCH_DIR / 'car.launch.py').read_text().partition('def _setup(')[2]
    checks = ("'common.launch.py'", 'camera_driver_file(', 'joy_node_file(', 'gamepads_folder(', 'laser_tf_arguments(',
              'camera_tf_arguments(')
    assert all(0 < car.find(check) < car.index('FOXGLOVE_VIEW') for check in checks)


def test_only_the_car_converts_joy_nodes_numbers() -> None:
    from polimi_bringup.selection import JOY_RAW

    car = (LAUNCH_DIR / 'car.launch.py').read_text()
    assert JOY_RAW == ('joy', 'joy_raw')
    assert 'GroupAction([SetRemap(*JOY_RAW), IncludeLaunchDescription(PythonLaunchDescriptionSource(hardware)' in car
    assert 'Node(**JOY_REMAP' in car
    assert 'JOY_REMAP' not in (LAUNCH_DIR / 'common.launch.py').read_text()


def test_our_packages_hold_no_configs() -> None:
    # In a package a config is built into the car's image: every edit takes a new one. They go in ros2_ws/config.
    packages = sorted((LAUNCH_DIR.parents[1]).glob('polimi_*'))
    assert len(packages) >= 2 or not (LAUNCH_DIR.parents[1] / 'polimi_sim_bringup').exists()
    found = [str(f) for p in packages for f in p.rglob('*') if f.suffix in ('.yaml', '.yml', '.json') and '_cache' not in str(f)]
    assert not found


@pytest.mark.parametrize('launch_file', ['common.launch.py', 'car.launch.py'])
def test_every_node_of_ours_starts_again_after_a_crash(launch_file: str) -> None:
    text = (LAUNCH_DIR / launch_file).read_text()
    assert text.count(' Node(') == text.count('**RESPAWN)') > 0
