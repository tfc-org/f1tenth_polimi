"""The launch files' choices: one mux named as its config, hw:=sim|car, teleop into the mux, a clear stop without polimi_sim."""
import pathlib

LAUNCH_DIR = pathlib.Path(__file__).parents[1] / 'launch'


def test_common_is_one_mux_named_as_its_config() -> None:
    from polimi_bringup.selection import MUX

    assert MUX == {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}


def test_the_mux_is_not_remapped() -> None:
    source = (LAUNCH_DIR / 'common.launch.py').read_text()
    assert 'Node(**MUX' in source
    assert 'remappings' not in source
