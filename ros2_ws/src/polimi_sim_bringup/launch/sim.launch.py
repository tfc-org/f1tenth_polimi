"""The simulator: the car's driving stack (polimi_bringup's common.launch.py) on simulated hardware (the simulator fork's
sim_car.launch.py), and joy_udp, the stand-in for the car's joy_node: /joy from a gamepad on the host. Every argument but
teleop_topic passes through to sim_car.launch.py."""
from __future__ import annotations

import os
from collections.abc import Sequence

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def _setup(context: LaunchContext) -> Sequence[LaunchDescriptionEntity]:
    def launch_file(package: str, name: str) -> PythonLaunchDescriptionSource:
        return PythonLaunchDescriptionSource(os.path.join(get_package_share_directory(package), 'launch', name))

    port = ParameterValue(EnvironmentVariable('JOY_PORT', default_value='8770'), value_type=int)
    return [
        IncludeLaunchDescription(launch_file('polimi_bringup', 'common.launch.py'),
                                 launch_arguments=[('config_dir', LaunchConfiguration('config_dir'))]),
        # Keyboard and Foxglove teleop enter the mux below the gamepad, which owns /manual/joy/drive as on the car.
        IncludeLaunchDescription(launch_file('polimi_sim', 'sim_car.launch.py'), launch_arguments=[('teleop_topic', 'manual/key/drive')]),
        Node(package='polimi_sim_bringup', executable='joy_udp', name='joy_udp', parameters=[{'port': port}], output='screen'),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', default_value='~/ws/config',
                              description="The car's measured configs; sim_car fills gaps from its defaults."),
        OpaqueFunction(function=_setup),
    ])
