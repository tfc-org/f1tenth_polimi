"""The common layer: the same nodes on the car and in the simulator (TDD_F1tenth DEC-03): the mux, and
joy_shaper, from /joy to /manual/joy/drive. Safety joins it with DEC-22."""
from __future__ import annotations

import os
from collections.abc import Sequence

from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from polimi_bringup.car_config import mux_file
from polimi_bringup.selection import JOY_SHAPER, MUX, RESPAWN
from polimi_joy.config import joy_shaper_file


def _setup(context: LaunchContext) -> Sequence[LaunchDescriptionEntity]:
    config_dir = os.path.expanduser(LaunchConfiguration('config_dir').perform(context))
    return [
        Node(**MUX, parameters=[mux_file(config_dir)], output='screen', **RESPAWN),
        Node(**JOY_SHAPER, parameters=[joy_shaper_file(config_dir), {'config_dir': config_dir}], output='screen', **RESPAWN),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', description="The car's configs. The launch file that includes this one gives it."),
        OpaqueFunction(function=_setup),
    ])
