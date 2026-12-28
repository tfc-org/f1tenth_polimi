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


CAR_JOY_TELEOP = pathlib.Path(__file__).parents[2] / 'f1tenth_system' / 'f1tenth_stack' / 'config' / 'joy_teleop.yaml'


def test_joy_teleop_runs_under_the_name_its_file_uses() -> None:
    import yaml

    from polimi_bringup.selection import JOY_TELEOP, JOY_TELEOP_CONFIG

    assert JOY_TELEOP_CONFIG == ('f1tenth_stack', 'config/joy_teleop.yaml')
    if not CAR_JOY_TELEOP.exists():
        pytest.skip('f1tenth_system submodule not checked out')
    # The file is keyed by node name: under any other name joy_teleop loads nothing and never publishes.
    car = yaml.safe_load(CAR_JOY_TELEOP.read_text())
    assert JOY_TELEOP['name'] in car
    assert car[JOY_TELEOP['name']]['ros__parameters']['human_control']['topic_name'] == 'teleop'


def test_the_joystick_chain_is_common() -> None:
    car, common = ((LAUNCH_DIR / name).read_text() for name in ('car.launch.py', 'common.launch.py'))
    for node in ('Node(**JOY_SHAPER', 'Node(**JOY_TELEOP'):
        assert node in common and node not in car


def test_the_bridge_starts_after_every_file_is_checked() -> None:
    # make jet-start takes a running bridge as proof that every file is good.
    car = (LAUNCH_DIR / 'car.launch.py').read_text().partition('return [')[2]
    checks = ("'common.launch.py'", 'camera_driver_file(', 'gamepads_folder(', 'laser_tf_arguments(', 'camera_tf_arguments(')
    assert all(0 < car.find(check) < car.index('FOXGLOVE_VIEW') for check in checks)


def test_only_the_car_converts_joy_nodes_numbers() -> None:
    from polimi_bringup.selection import JOY_RAW

    car = (LAUNCH_DIR / 'car.launch.py').read_text()
    assert JOY_RAW == ('joy', 'joy_raw')
    assert 'GroupAction([SetRemap(*JOY_RAW), IncludeLaunchDescription(PythonLaunchDescriptionSource(hardware)' in car
    assert 'Node(**JOY_REMAP' in car
    assert 'JOY_REMAP' not in (LAUNCH_DIR / 'common.launch.py').read_text()


def test_joy_teleop_reads_the_shaped_joy() -> None:
    from polimi_bringup.selection import JOY_TELEOP_REMAPS

    assert JOY_TELEOP_REMAPS == [('joy', 'joy_shaped')]
    assert 'remappings=JOY_TELEOP_REMAPS' in (LAUNCH_DIR / 'common.launch.py').read_text()


def test_shaper_axes_and_scale_match_the_cars_joy_teleop() -> None:
    import yaml

    if not CAR_JOY_TELEOP.exists():
        pytest.skip('f1tenth_system submodule not checked out')
    shaper = yaml.safe_load((LAUNCH_DIR.parent / 'config' / 'joy_shaper.yaml').read_text())['joy_shaper']['ros__parameters']
    teleop = yaml.safe_load(CAR_JOY_TELEOP.read_text())['joy_teleop']['ros__parameters']['human_control']['axis_mappings']
    assert shaper['speed_axis'] == teleop['drive-speed']['axis']
    assert shaper['speed_scale'] == teleop['drive-speed']['scale']
    assert shaper['steer_axis'] == teleop['drive-steering_angle']['axis']
    human = yaml.safe_load(CAR_JOY_TELEOP.read_text())['joy_teleop']['ros__parameters']['human_control']
    assert human['deadman_buttons'] == [shaper['enable_button']]
    assert shaper['speed_step'] <= shaper['max_speed'] <= shaper['speed_scale']


@pytest.mark.parametrize('launch_file', ['common.launch.py', 'car.launch.py'])
def test_every_node_of_ours_starts_again_after_a_crash(launch_file: str) -> None:
    text = (LAUNCH_DIR / launch_file).read_text()
    assert text.count(' Node(') == text.count('**RESPAWN)') > 0
