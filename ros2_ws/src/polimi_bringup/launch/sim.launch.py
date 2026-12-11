"""hw:=sim: the simulator fork's launch on the car's configs (~/ws/config unless config_dir:= says otherwise), its teleop fed into
the stack's mux. Every other argument passes through."""
from __future__ import annotations

from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource

from polimi_bringup.selection import SIM_CAR_ARGUMENTS, sim_car_launch_file


def _setup(context: LaunchContext) -> list[LaunchDescriptionEntity]:
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(sim_car_launch_file()), launch_arguments=SIM_CAR_ARGUMENTS.items(),
    )]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', default_value='~/ws/config',
                              description="The car's measured configs; sim_car fills gaps from its defaults."),
        OpaqueFunction(function=_setup),
    ])
