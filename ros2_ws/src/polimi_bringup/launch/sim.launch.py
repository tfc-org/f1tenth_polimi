"""hw:=sim: the simulator fork's launch on the car's configs (~/ws/config unless config_dir:= says otherwise), its teleop fed into
the stack's mux, and the car's joy_teleop on /joy from a gamepad on the host (joy_udp). Every other argument passes through."""
from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from polimi_bringup.selection import (JOY_PORT, JOY_TELEOP, JOY_TELEOP_CONFIG, JOY_UDP, SIM_CAR_ARGUMENTS,
                                      sim_car_launch_file)


def _setup(context: LaunchContext) -> list[LaunchDescriptionEntity]:
    package, path = JOY_TELEOP_CONFIG
    joy_port = ParameterValue(EnvironmentVariable('JOY_PORT', default_value=JOY_PORT), value_type=int)
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(sim_car_launch_file()), launch_arguments=SIM_CAR_ARGUMENTS.items(),
        ),
        Node(**JOY_UDP, parameters=[{'port': joy_port}], output='screen'),
        Node(**JOY_TELEOP, parameters=[os.path.join(get_package_share_directory(package), path)], output='screen'),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', default_value='~/ws/config',
                              description="The car's measured configs; sim_car fills gaps from its defaults."),
        OpaqueFunction(function=_setup),
    ])
