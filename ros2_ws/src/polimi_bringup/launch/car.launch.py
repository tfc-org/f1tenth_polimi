"""The car: the driving stack (common.launch.py) on its hardware (polimi_car, in the f1tenth_system fork) with our car's values,
the measured mounts, and a view-only Foxglove bridge for make jet-view."""
from __future__ import annotations

import os
from collections.abc import Sequence

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetRemap

from polimi_bringup.car_config import (
    camera_driver_file,
    camera_tf_arguments,
    gamepads_folder,
    joy_teleop_file,
    laser_tf_arguments,
    lidar_arguments,
)
from polimi_bringup.selection import FOXGLOVE_VIEW, JOY_RAW, JOY_REMAP, JOY_TELEOP_CONFIG, RESPAWN


def _setup(context: LaunchContext) -> Sequence[LaunchDescriptionEntity]:
    config_dir = os.path.expanduser(LaunchConfiguration('config_dir').perform(context))
    hardware = os.path.join(get_package_share_directory('polimi_car'), 'launch', 'hardware.launch.py')
    bringup = get_package_share_directory('polimi_bringup')
    reference = os.path.join(bringup, 'config', 'joy_reference.yaml')
    package, path = JOY_TELEOP_CONFIG
    joy = joy_teleop_file(config_dir, os.path.join(get_package_share_directory(package), path),
                          os.path.join(bringup, 'config', 'joy_shaper.yaml'))
    return [
        # These two first: they check their files, and make jet-start takes a running bridge as proof that every file is good.
        IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(bringup, 'launch', 'common.launch.py')),
                                 launch_arguments=[('config_dir', config_dir)]),
        GroupAction([SetRemap(*JOY_RAW), IncludeLaunchDescription(PythonLaunchDescriptionSource(hardware), launch_arguments=[
            *lidar_arguments(config_dir).items(), ('camera_config', camera_driver_file(config_dir)), ('joy_config', joy)])]),
        Node(**JOY_REMAP, parameters=[{'gamepads': gamepads_folder(config_dir, reference)}], output='screen', **RESPAWN),
        Node(package='tf2_ros', executable='static_transform_publisher', name='laser_mount',
             arguments=laser_tf_arguments(config_dir), **RESPAWN),
        Node(package='tf2_ros', executable='static_transform_publisher', name='camera_mount',
             arguments=camera_tf_arguments(config_dir), **RESPAWN),
        Node(package='foxglove_bridge', executable='foxglove_bridge', name='foxglove_bridge',
             parameters=[FOXGLOVE_VIEW], output='screen', **RESPAWN),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', default_value='~/ws/config', description="The car's measured configs."),
        OpaqueFunction(function=_setup),
    ])
