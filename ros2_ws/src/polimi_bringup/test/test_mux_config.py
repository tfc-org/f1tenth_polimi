"""Our mux.yaml keeps the car's priorities and timeouts, under the node name the launch gives the mux."""
import pathlib

import yaml

MUX = pathlib.Path(__file__).parents[1] / 'config' / 'mux.yaml'


def test_mux_matches_the_car() -> None:
    topics = yaml.safe_load(MUX.read_text())['ackermann_mux']['ros__parameters']['topics']
    assert topics == {
        'navigation': {'topic': 'drive', 'timeout': 0.2, 'priority': 10},
        'joystick': {'topic': 'teleop', 'timeout': 0.2, 'priority': 100},
    }
