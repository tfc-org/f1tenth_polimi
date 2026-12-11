"""The common layer: the same nodes on the car and in the simulator (TDD_F1tenth DEC-03). Safety joins it with OI-09."""
from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

from polimi_bringup.selection import MUX


def generate_launch_description() -> LaunchDescription:
    mux_file = os.path.join(get_package_share_directory('polimi_bringup'), 'config', 'mux.yaml')
    return LaunchDescription([Node(**MUX, parameters=[mux_file], output='screen')])
