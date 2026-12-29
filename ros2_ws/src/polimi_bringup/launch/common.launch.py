"""The common layer: the same nodes on the car and in the simulator (TDD_F1tenth DEC-03): the mux, and the joystick
chain from /joy (joy_shaper, then the car's joy_teleop). Safety joins it with OI-09."""
from __future__ import annotations

import os
from collections.abc import Sequence

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from polimi_bringup.car_config import joy_shaper_file, joy_teleop_file, mux_file
from polimi_bringup.selection import JOY_SHAPER, JOY_TELEOP, JOY_TELEOP_CONFIG, JOY_TELEOP_REMAPS, MUX, RESPAWN


def _setup(context: LaunchContext) -> Sequence[LaunchDescriptionEntity]:
    config_dir = os.path.expanduser(LaunchConfiguration('config_dir').perform(context))
    package, path = JOY_TELEOP_CONFIG
    joy_teleop = joy_teleop_file(config_dir, os.path.join(get_package_share_directory(package), path))
    return [
        LogInfo(msg=f'joy_node and joy_teleop read {joy_teleop}'),
        Node(**MUX, parameters=[mux_file(config_dir)], output='screen', **RESPAWN),
        Node(**JOY_SHAPER, parameters=[joy_shaper_file(config_dir), {'config_dir': config_dir}], output='screen', **RESPAWN),
        Node(**JOY_TELEOP, parameters=[joy_teleop], remappings=JOY_TELEOP_REMAPS, output='screen', **RESPAWN),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', description="The car's configs. The launch file that includes this one gives it."),
        OpaqueFunction(function=_setup),
    ])
