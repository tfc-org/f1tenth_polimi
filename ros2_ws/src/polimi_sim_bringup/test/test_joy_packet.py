"""joy_udp publishes only datagrams joy_bridge.py could have sent: a bad one is dropped, never turned into a /joy."""
import json

import pytest

from polimi_sim_bringup.joy_packet import MAX_ENTRIES, decode


def _packet(axes: object, buttons: object) -> bytes:
    return json.dumps({'axes': axes, 'buttons': buttons}).encode()


def test_decodes_axes_and_buttons() -> None:
    assert decode(_packet([0.0, -1, 0.5], [0, 1])) == ([0.0, -1.0, 0.5], [0, 1])


def test_rounding_past_full_travel_is_clamped_not_dropped() -> None:
    assert decode(_packet([1.0000000000000002, -1.0000000000000002], [])) == ([1.0, -1.0], [])


@pytest.mark.parametrize('data, reason', [
    (b'\xff', 'not JSON'),
    (b'{"axes": [0.0]', 'not JSON'),
    (b'[1, 2]', 'not a JSON object'),
    (b'{"axes": [0.0]}', 'must be lists'),
    (_packet('0.0', []), 'must be lists'),
    (_packet([0.0] * (MAX_ENTRIES + 1), []), f'more than {MAX_ENTRIES}'),
    (_packet([1.5], []), r'axes must be numbers in \[-1, 1\]'),
    (_packet([1.01], []), r'axes must be numbers in \[-1, 1\]'),   # a sender bug: clamping it would be full throttle
    (_packet([-5.0], []), r'axes must be numbers in \[-1, 1\]'),
    (_packet([True], []), r'axes must be numbers in \[-1, 1\]'),
    (_packet(['0.1'], []), r'axes must be numbers in \[-1, 1\]'),
    (b'{"axes": [NaN], "buttons": []}', r'axes must be numbers in \[-1, 1\]'),
    (_packet([], [2]), 'buttons must be 0 or 1'),
    (_packet([], [True]), 'buttons must be 0 or 1'),
    (_packet([], [1.0]), 'buttons must be 0 or 1'),
])
def test_rejects_what_joy_bridge_never_sends(data: bytes, reason: str) -> None:
    with pytest.raises(ValueError, match=reason):
        decode(data)
