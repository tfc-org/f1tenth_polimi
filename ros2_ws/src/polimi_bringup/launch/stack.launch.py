"""The one entry point: the common layer plus exactly one hardware launch, hw:=sim or hw:=car (TDD_F1tenth, Launch)."""
from __future__ import annotations

import os
from collections.abc import Sequence

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

from polimi_bringup.selection import hardware_launch


def _setup(context: LaunchContext) -> Sequence[LaunchDescriptionEntity]:
    hardware = hardware_launch(LaunchConfiguration('hw').perform(context))
    launch_dir = os.path.join(get_package_share_directory('polimi_bringup'), 'launch')
    return [IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(launch_dir, name)))
            for name in ('common.launch.py', hardware)]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('hw', description='sim: the simulator fork; car: the car.'),
        OpaqueFunction(function=_setup),
    ])
