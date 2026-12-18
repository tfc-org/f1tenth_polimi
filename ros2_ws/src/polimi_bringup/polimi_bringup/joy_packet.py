"""The datagram scripts/sim/joy_bridge.py sends to joy_udp: JSON {"axes": [...], "buttons": [...]}, already in joy_node's form."""
from __future__ import annotations

import json
import math

MAX_ENTRIES = 64
# Float rounding past full travel (1.0000000000000002) is clamped; anything further is a sender bug, and clamping it
# would turn that bug into full throttle, so it is rejected.
AXIS_TOLERANCE = 1e-6


def decode(data: bytes) -> tuple[list[float], list[int]]:
    """Axes and buttons of one datagram; ValueError if it is not one joy_bridge.py could have sent."""
    try:
        packet = json.loads(data)
    except (UnicodeDecodeError, ValueError) as ex:
        raise ValueError(f'not JSON: {ex}') from ex
    if not isinstance(packet, dict):
        raise ValueError('not a JSON object')
    axes, buttons = packet.get('axes'), packet.get('buttons')
    if not isinstance(axes, list) or not isinstance(buttons, list):
        raise ValueError('axes and buttons must be lists')
    if len(axes) > MAX_ENTRIES or len(buttons) > MAX_ENTRIES:
        raise ValueError(f'more than {MAX_ENTRIES} axes or buttons')
    if not all(type(a) in (int, float) and math.isfinite(a) and abs(a) <= 1.0 + AXIS_TOLERANCE for a in axes):
        raise ValueError('axes must be numbers in [-1, 1]')
    if not all(type(b) is int and b in (0, 1) for b in buttons):
        raise ValueError('buttons must be 0 or 1')
    return [max(-1.0, min(1.0, float(a))) for a in axes], buttons
