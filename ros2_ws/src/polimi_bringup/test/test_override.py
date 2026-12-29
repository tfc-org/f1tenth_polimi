"""A file in car/f1tenth_stack replaces the fork's, if it has the right name and still fits joy_shaper."""
import pathlib

import pytest

from polimi_bringup.car_config import joy_teleop_file

SRC = pathlib.Path(__file__).parents[2]
FORK = SRC / 'f1tenth_system' / 'f1tenth_stack' / 'config' / 'joy_teleop.yaml'
SHAPER = str(SRC / 'polimi_bringup' / 'config' / 'joy_shaper.yaml')
CONFIG = SRC.parent / 'config'
pytestmark = pytest.mark.skipif(not FORK.exists(), reason='f1tenth_system submodule not checked out')


@pytest.fixture
def folder(tmp_path: pathlib.Path) -> pathlib.Path:
    path = tmp_path / 'car' / 'f1tenth_stack'
    path.mkdir(parents=True)
    (path / 'README.md').touch()
    (path / '.DS_Store').touch()
    return path


def _file(folder: pathlib.Path) -> str:
    return joy_teleop_file(str(folder.parents[1]), str(FORK), SHAPER)


def test_without_ours_the_forks_file_is_used(folder: pathlib.Path, tmp_path: pathlib.Path) -> None:
    assert _file(folder) == str(FORK)
    assert joy_teleop_file(str(tmp_path / 'no_folder'), str(FORK), SHAPER) == str(FORK)


def test_ours_is_used_when_it_is_there(folder: pathlib.Path) -> None:
    # What may differ: the pad's deadzone and rate, and the steering's scale and offset.
    text = FORK.read_text().replace('deadzone: 0.01', 'deadzone: 0.05')
    text = text.replace('scale: 0.34\n          offset: 0.0', 'scale: 0.2\n          offset: 0.01')
    assert 'offset: 0.01' in text
    (folder / 'joy_teleop.yaml').write_text(text)
    assert _file(folder) == str(folder / 'joy_teleop.yaml')


@pytest.mark.parametrize('name', ['joy_teleop.yml', 'mux.yaml'])
def test_a_name_that_replaces_nothing_stops(folder: pathlib.Path, name: str) -> None:
    (folder / name).write_text(FORK.read_text())
    with pytest.raises(RuntimeError, match=f'car/f1tenth_stack: {name} replaces nothing. The names that do: joy_teleop.yaml'):
        _file(folder)


@pytest.mark.parametrize(('old', 'new', 'message'), [
    ('axis: 1\n          scale: 5.0', 'axis: 1\n          scale: 10.0', 'human_control: drive-speed scale is 10.0, not 5.0'),
    ('axis: 1\n          scale: 5.0', 'axis: 3\n          scale: 5.0', 'human_control: drive-speed axis is 3, not 1'),
    ('scale: 5.0\n          offset: 0.0', 'scale: 5.0\n          offset: 1.0', 'human_control: drive-speed offset is 1.0, not 0.0'),
    ('axis: 2\n          scale: 0.34', 'axis: 0\n          scale: 0.34', 'human_control: drive-steering_angle axis is 0, not 2'),
    ('deadman_buttons: [6]', 'deadman_buttons: [5]', r'human_control: deadman_buttons is \[5\], not \[6\]'),
    ('teleop\n      deadman_buttons: [6]', 'drive\n      deadman_buttons: [6]', 'human_control: topic_name is drive, not teleop'),
    ('teleop\n      axis_mappings', 'drive\n      axis_mappings', 'default: topic_name is drive, not teleop'),
    ('axis: 1\n          scale: 0.0', 'axis: 1\n          scale: 1.0', 'default: drive-speed scale is 1.0, not 0.0'),
    ('axis: 1\n          scale: 0.0\n          offset: 0.0', 'axis: 1\n          scale: 0.0\n          offset: 1.0',
     'default: drive-speed offset is 1.0, not 0.0'),
    ('human_control:', 'human:', "joy_teleop is not complete: 'human_control'"),
    ('    default:', '    rest:', "joy_teleop is not complete: 'default'"),
    ('joy:\n', 'pad:\n', 'has no joy block'),
    ('joy_teleop:\n', 'teleop:\n', 'has no joy_teleop block'),
])
def test_a_file_that_does_not_fit_stops(folder: pathlib.Path, old: str, new: str, message: str) -> None:
    text = FORK.read_text()
    assert text.count(old) == 1
    (folder / 'joy_teleop.yaml').write_text(text.replace(old, new))
    with pytest.raises(RuntimeError, match=f'joy_teleop.yaml.*{message}'):
        _file(folder)


@pytest.mark.skipif(not (CONFIG / 'car').exists(), reason='only src is mounted')
def test_the_repos_own_folder_is_good() -> None:
    joy_teleop_file(str(CONFIG), str(FORK), SHAPER)
