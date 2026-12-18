"""Our mux.yaml keeps the car's priorities and timeouts, the keyboard below the gamepad, under the node name the launch gives the mux."""
import pathlib

import yaml

MUX = pathlib.Path(__file__).parents[1] / 'config' / 'mux.yaml'


def test_mux_matches_the_car_with_the_keyboard_below_the_gamepad() -> None:
    topics = yaml.safe_load(MUX.read_text())['ackermann_mux']['ros__parameters']['topics']
    assert topics == {
        'navigation': {'topic': 'drive', 'timeout': 0.2, 'priority': 10},
        'keyboard': {'topic': 'teleop_key', 'timeout': 0.2, 'priority': 90},
        'joystick': {'topic': 'teleop', 'timeout': 0.2, 'priority': 100},
    }
