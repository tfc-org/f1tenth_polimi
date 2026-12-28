"""hw:=sim: the simulator fork's launch on the car's configs (~/ws/config unless config_dir:= says otherwise), its teleop fed into
the stack's mux, and joy_udp, the stand-in for the car's joy_node: /joy from a gamepad on the host. Every other argument
passes through."""
from __future__ import annotations

from collections.abc import Sequence

from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from polimi_bringup.selection import JOY_PORT, JOY_UDP, SIM_CAR_ARGUMENTS, sim_car_launch_file


def _setup(context: LaunchContext) -> Sequence[LaunchDescriptionEntity]:
    joy_port = ParameterValue(EnvironmentVariable('JOY_PORT', default_value=JOY_PORT), value_type=int)
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(sim_car_launch_file()), launch_arguments=SIM_CAR_ARGUMENTS.items(),
        ),
        Node(**JOY_UDP, parameters=[{'port': joy_port}], output='screen'),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', default_value='~/ws/config',
                              description="The car's measured configs; sim_car fills gaps from its defaults."),
        OpaqueFunction(function=_setup),
    ])
