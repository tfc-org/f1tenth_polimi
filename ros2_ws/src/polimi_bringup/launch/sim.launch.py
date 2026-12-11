"""hw:=sim: the simulator fork's launch, its teleop fed into the stack's mux. Every other argument passes through."""
from __future__ import annotations

from launch import LaunchContext, LaunchDescription
from launch.actions import IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource

from polimi_bringup.selection import SIM_CAR_ARGUMENTS, sim_car_launch_file


def _setup(context: LaunchContext) -> list[LaunchDescriptionEntity]:
    return [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(sim_car_launch_file()), launch_arguments=SIM_CAR_ARGUMENTS.items(),
    )]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([OpaqueFunction(function=_setup)])
