"""The LiDAR and the camera in Foxglove, to look at them: no motor, no stack. make jet-view starts it from the laptop."""
from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from polimi_bringup.selection import CAMERA_PROFILES, FOXGLOVE_VIEW, LIDAR_ARGUMENTS, LIDAR_FRAME, camera_view_arguments


def _driver(sensor: str, launch_file: str, arguments: dict[str, str]) -> GroupAction:
    path = os.path.join(get_package_share_directory('orbbec_camera'), 'launch', launch_file)
    # Not forwarded: both files declare the same argument names, and the second would keep the first one's values.
    return GroupAction([IncludeLaunchDescription(PythonLaunchDescriptionSource(path), launch_arguments=arguments.items())],
                       scoped=True, forwarding=False, condition=IfCondition(LaunchConfiguration(sensor)))


def _camera(context: LaunchContext) -> list[GroupAction]:
    profile = LaunchConfiguration('camera_profile').perform(context)
    return [_driver('camera', 'gemini_330_series.launch.py', camera_view_arguments(profile))]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('lidar', default_value='true', choices=['true', 'false'], description='Start the SL450.'),
        DeclareLaunchArgument('camera', default_value='true', choices=['true', 'false'],
                              description='Start the Gemini 335L: colour and IMU, no depth.'),
        DeclareLaunchArgument('camera_profile', default_value='720p30', choices=list(CAMERA_PROFILES),
                              description='Colour size and rate; the modes are in selection.py.'),
        _driver('lidar', 'lidar.launch.py', LIDAR_ARGUMENTS),
        # The driver stamps the scan with this frame but never publishes it: Foxglove could not place the scan.
        Node(package='tf2_ros', executable='static_transform_publisher', name='lidar_frame',
             arguments=['--frame-id', 'lidar_link', '--child-frame-id', LIDAR_FRAME],
             condition=IfCondition(LaunchConfiguration('lidar'))),
        OpaqueFunction(function=_camera),
        Node(package='foxglove_bridge', executable='foxglove_bridge', name='foxglove_bridge',
             parameters=[FOXGLOVE_VIEW], output='screen'),
    ])
