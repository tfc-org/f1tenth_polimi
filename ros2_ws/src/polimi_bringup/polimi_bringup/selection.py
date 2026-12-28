"""What the launch files start, as plain data: tested on the host, where ROS is not installed."""
from __future__ import annotations

from typing import TypedDict


class NodeId(TypedDict):
    package: str
    executable: str
    name: str


class Respawn(TypedDict):
    respawn: bool
    respawn_delay: float


# A program of ours that crashes starts again alone.
RESPAWN: Respawn = {'respawn': True, 'respawn_delay': 2.0}
MUX: NodeId = {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}
# Car only: joy_node -> /joy_raw, the pad's own numbers -> joy_remap -> /joy, joy_reference.yaml's.
JOY_REMAP: NodeId = {'package': 'polimi_bringup', 'executable': 'joy_remap', 'name': 'joy_remap'}
JOY_RAW = ('joy', 'joy_raw')
# Common layer: /joy -> joy_shaper -> /joy_shaped -> joy_teleop (the car's file) -> /teleop, on the car and in the simulator.
JOY_SHAPER: NodeId = {'package': 'polimi_bringup', 'executable': 'joy_shaper', 'name': 'joy_shaper'}
JOY_TELEOP: NodeId = {'package': 'joy_teleop', 'executable': 'joy_teleop', 'name': 'joy_teleop'}
JOY_TELEOP_REMAPS = [('joy', 'joy_shaped')]
JOY_TELEOP_CONFIG = ('f1tenth_stack', 'config/joy_teleop.yaml')
# View only: loopback, and no publishing from Foxglove. Every topic, so a new one (the map, a path) needs no change here,
# but not the raw images: one is about 70 MB/s. Their compressed twins are offered.
FOXGLOVE_ADDRESS = ('127.0.0.1', 8765)
FOXGLOVE_VIEW: dict[str, object] = {
    'address': FOXGLOVE_ADDRESS[0], 'port': FOXGLOVE_ADDRESS[1],
    'capabilities': ['connectionGraph'], 'topic_whitelist': [r'(?!.*/image_raw$).*'],
}
