"""The LiDAR and the camera in Foxglove, to look at them: no motor, no stack. make jet-view starts it from the laptop."""
from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from polimi_bringup.selection import CAMERA_VIEW_ARGUMENTS, FOXGLOVE_VIEW, LIDAR_ARGUMENTS


def _driver(sensor: str, launch_file: str, arguments: dict[str, str]) -> GroupAction:
    path = os.path.join(get_package_share_directory('orbbec_camera'), 'launch', launch_file)
    # Not forwarded: both files declare the same argument names, and the second would keep the first one's values.
    return GroupAction([IncludeLaunchDescription(PythonLaunchDescriptionSource(path), launch_arguments=arguments.items())],
                       scoped=True, forwarding=False, condition=IfCondition(LaunchConfiguration(sensor)))


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('lidar', default_value='true', choices=['true', 'false'], description='Start the SL450.'),
        DeclareLaunchArgument('camera', default_value='true', choices=['true', 'false'],
                              description='Start the Gemini 335L: colour and IMU, no depth.'),
        _driver('lidar', 'lidar.launch.py', LIDAR_ARGUMENTS),
        _driver('camera', 'gemini_330_series.launch.py', CAMERA_VIEW_ARGUMENTS),
        Node(package='foxglove_bridge', executable='foxglove_bridge', name='foxglove_bridge',
             parameters=[FOXGLOVE_VIEW], output='screen'),
    ])
