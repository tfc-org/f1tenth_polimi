"""The launch files' choices: one mux named as its config, hw:=sim|car, teleop into the mux, a clear stop without polimi_sim."""
import pathlib
import re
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
    assert 'Node(**MUX' in source
    assert 'remappings' not in source


def test_sim_selects_sim_launch() -> None:
    from polimi_bringup.selection import hardware_launch

    assert hardware_launch('sim') == 'sim.launch.py'


def test_car_points_to_car_bringup() -> None:
    from polimi_bringup.selection import hardware_launch

    with pytest.raises(RuntimeError, match=r'car\.launch\.py comes with car bringup \(TDD_F1tenth plan step 7\)'):
        hardware_launch('car')


def test_unknown_hw_names_both_values() -> None:
    from polimi_bringup.selection import hardware_launch

    with pytest.raises(RuntimeError, match="hw must be 'car' or 'sim', not 'simm'"):
        hardware_launch('simm')


def test_hw_has_no_default() -> None:
    declared = re.search(r"DeclareLaunchArgument\(\s*'hw'[^)]*\)", (LAUNCH_DIR / 'stack.launch.py').read_text())
    assert declared is not None
    assert 'default_value' not in declared.group(0)


def test_sim_routes_teleop_into_the_mux() -> None:
    from polimi_bringup.selection import SIM_CAR_ARGUMENTS

    assert SIM_CAR_ARGUMENTS == {'teleop_topic': 'teleop'}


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
