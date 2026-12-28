"""The common layer: the same nodes on the car and in the simulator (TDD_F1tenth DEC-03): the mux, and the joystick
chain from /joy (joy_shaper, then the car's joy_teleop). Safety joins it with OI-09."""
from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

from polimi_bringup.gamepads import load_controls, load_reference, positions
from polimi_bringup.selection import JOY_SHAPER, JOY_TELEOP, JOY_TELEOP_CONFIG, JOY_TELEOP_REMAPS, MUX, RESPAWN


def generate_launch_description() -> LaunchDescription:
    config = os.path.join(get_package_share_directory('polimi_bringup'), 'config')
    package, path = JOY_TELEOP_CONFIG
    # A wrong control name stops the launch here; in the node it would crash and start again for ever.
    positions(load_controls(os.path.join(config, 'joy_shaper.yaml')), load_reference(os.path.join(config, 'joy_reference.yaml')))
    return LaunchDescription([
        Node(**MUX, parameters=[os.path.join(config, 'mux.yaml')], output='screen', **RESPAWN),
        Node(**JOY_SHAPER, parameters=[os.path.join(config, 'joy_shaper.yaml')], output='screen', **RESPAWN),
        Node(**JOY_TELEOP, parameters=[os.path.join(get_package_share_directory(package), path)],
             remappings=JOY_TELEOP_REMAPS, output='screen', **RESPAWN),
    ])
