"""The launch files' choices: one mux named as its config, hw:=sim|car, teleop into the mux, the car's joy_teleop in the sim,
a clear stop without polimi_sim."""
import ast
import pathlib
import sys
import types
from collections.abc import Callable

import pytest

LAUNCH_DIR = pathlib.Path(__file__).parents[1] / 'launch'


def test_common_is_one_mux_named_as_its_config() -> None:
    from polimi_bringup.selection import MUX

    assert MUX == {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}


def test_the_mux_is_not_remapped() -> None:
    source = (LAUNCH_DIR / 'common.launch.py').read_text()
    mux_line = next(line for line in source.splitlines() if 'Node(**MUX' in line)
    assert 'remappings' not in mux_line


def test_sim_selects_sim_launch(monkeypatch: pytest.MonkeyPatch) -> None:
    from polimi_bringup.selection import hardware_launch

    _fake_ament_index(monkeypatch, lambda name: f'/share/{name}')
    assert hardware_launch('sim') == 'sim.launch.py'


def test_sim_fails_before_the_mux_starts_where_polimi_sim_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    from polimi_bringup.selection import hardware_launch

    def missing(name: str) -> str:
        raise KeyError(name)

    _fake_ament_index(monkeypatch, missing)
    with pytest.raises(RuntimeError, match='hw:=sim needs polimi_sim'):
        hardware_launch('sim')


def test_car_selects_car_launch_without_polimi_sim() -> None:
    from polimi_bringup.selection import hardware_launch

    assert hardware_launch('car') == 'car.launch.py'


def test_unknown_hw_names_both_values() -> None:
    from polimi_bringup.selection import hardware_launch

    with pytest.raises(RuntimeError, match="hw must be 'car' or 'sim', not 'simm'"):
        hardware_launch('simm')


def _declared(launch_file: str, name: str) -> ast.Call:
    """The DeclareLaunchArgument call for name in launch_file."""
    calls = [node for node in ast.walk(ast.parse((LAUNCH_DIR / launch_file).read_text()))
             if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'DeclareLaunchArgument'
             and node.args and isinstance(node.args[0], ast.Constant) and node.args[0].value == name]
    assert len(calls) == 1
    return calls[0]


def test_hw_has_no_default() -> None:
    assert 'default_value' not in [k.arg for k in _declared('stack.launch.py', 'hw').keywords]


@pytest.mark.parametrize('launch_file', ['sim.launch.py', 'car.launch.py'])
def test_both_sides_read_the_same_configs(launch_file: str) -> None:
    defaults = {k.arg: k.value for k in _declared(launch_file, 'config_dir').keywords}
    assert isinstance(defaults['default_value'], ast.Constant)
    assert defaults['default_value'].value == '~/ws/config'


def test_sim_routes_the_keyboard_into_the_mux_below_the_gamepad() -> None:
    from polimi_bringup.selection import SIM_CAR_ARGUMENTS

    assert SIM_CAR_ARGUMENTS == {'teleop_topic': 'teleop_key'}


CAR_JOY_TELEOP = pathlib.Path(__file__).parents[2] / 'f1tenth_system' / 'f1tenth_stack' / 'config' / 'joy_teleop.yaml'


def test_sim_runs_the_cars_joy_teleop_under_the_name_its_file_uses() -> None:
    import yaml

    from polimi_bringup.selection import JOY_TELEOP, JOY_TELEOP_CONFIG

    assert JOY_TELEOP_CONFIG == ('f1tenth_stack', 'config/joy_teleop.yaml')
    if not CAR_JOY_TELEOP.exists():
        pytest.skip('f1tenth_system submodule not checked out')
    # The file is keyed by node name: under any other name joy_teleop loads nothing and never publishes.
    car = yaml.safe_load(CAR_JOY_TELEOP.read_text())
    assert JOY_TELEOP['name'] in car
    assert car[JOY_TELEOP['name']]['ros__parameters']['human_control']['topic_name'] == 'teleop'


def test_only_joy_udp_is_sim_only_the_joystick_chain_is_common() -> None:
    sim = (LAUNCH_DIR / 'sim.launch.py').read_text()
    common = (LAUNCH_DIR / 'common.launch.py').read_text()
    assert 'Node(**JOY_UDP' in sim and 'JOY_UDP' not in common
    for node in ('Node(**JOY_SHAPER', 'Node(**JOY_TELEOP'):
        assert node in common and node not in sim


def test_only_the_car_converts_joy_nodes_numbers() -> None:
    from polimi_bringup.selection import JOY_RAW

    car = (LAUNCH_DIR / 'car.launch.py').read_text()
    assert JOY_RAW == ('joy', 'joy_raw')
    assert 'GroupAction([SetRemap(*JOY_RAW), IncludeLaunchDescription(PythonLaunchDescriptionSource(hardware)' in car
    assert 'Node(**JOY_REMAP' in car
    assert not any('JOY_REMAP' in (LAUNCH_DIR / other).read_text() for other in ('common.launch.py', 'sim.launch.py'))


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


def _fake_ament_index(monkeypatch: pytest.MonkeyPatch, resolve: Callable[[str], str]) -> None:
    packages = types.ModuleType('ament_index_python.packages')
    packages.get_package_share_directory = resolve  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, 'ament_index_python', types.ModuleType('ament_index_python'))
    monkeypatch.setitem(sys.modules, 'ament_index_python.packages', packages)


def test_sim_car_launch_file_is_in_polimi_sim(monkeypatch: pytest.MonkeyPatch) -> None:
    from polimi_bringup.selection import sim_car_launch_file

    _fake_ament_index(monkeypatch, lambda name: f'/share/{name}')
    assert sim_car_launch_file() == '/share/polimi_sim/launch/sim_car.launch.py'


def test_sim_without_polimi_sim_says_where_it_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    from polimi_bringup.selection import sim_car_launch_file

    def missing(name: str) -> str:
        raise KeyError(name)  # ament_index_python's PackageNotFoundError is a KeyError

    _fake_ament_index(monkeypatch, missing)
    with pytest.raises(RuntimeError, match='hw:=sim needs polimi_sim: the simulator runs in the arm and x86 images'):
        sim_car_launch_file()


@pytest.mark.parametrize('launch_file', ['common.launch.py', 'car.launch.py'])
def test_every_node_of_ours_starts_again_after_a_crash(launch_file: str) -> None:
    text = (LAUNCH_DIR / launch_file).read_text()
    assert text.count(' Node(') == text.count('**RESPAWN)') > 0
