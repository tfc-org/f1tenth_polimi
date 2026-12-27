"""hw:=car: the car's side of the car interface: LiDAR, camera and IMU, the measured mounts, the gamepad, and a view-only
Foxglove bridge for make jet-view. The VESC (motor, steering, /odom) joins when the car is built."""
from __future__ import annotations

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchContext, LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription, OpaqueFunction, RegisterEventHandler, Shutdown
from launch.event_handlers import OnProcessExit
from launch.events.process import ProcessExited
from launch.launch_description_entity import LaunchDescriptionEntity
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node, SetParameter, SetRemap

from polimi_bringup.car_config import camera_driver_file, camera_tf_arguments, laser_tf_arguments
from polimi_bringup.selection import FOXGLOVE_VIEW, JOY_NODE, JOY_TELEOP_CONFIG, LIDAR_ARGUMENTS


def _driver(name: str) -> PythonLaunchDescriptionSource:
    return PythonLaunchDescriptionSource(os.path.join(get_package_share_directory('orbbec_camera'), 'launch', name))


def _alone(*actions: LaunchDescriptionEntity) -> GroupAction:
    """Not forwarded: both drivers' files declare the same argument names, and the second would keep the first one's values."""
    return GroupAction(list(actions), scoped=True, forwarding=False)


def _end_all(_: ProcessExited, context: LaunchContext) -> Shutdown | None:
    # Once: a second shutdown fills the log with errors, and the program that ended first is lost in it.
    return None if context.is_shutdown else Shutdown()


def _setup(context: LaunchContext) -> list[LaunchDescriptionEntity]:
    config_dir = os.path.expanduser(LaunchConfiguration('config_dir').perform(context))
    lidar, camera = _driver('lidar.launch.py'), _driver('gemini_330_series.launch.py')
    known = [argument.name for argument in camera.get_launch_description(context).get_launch_arguments()]
    joy_package, joy_file = JOY_TELEOP_CONFIG
    return [
        # Any program, the common layer's too: Docker restarts the container only when the whole launch ends.
        RegisterEventHandler(OnProcessExit(on_exit=_end_all)),
        # The driver's file has no argument for the frame's or the topic's name.
        _alone(SetParameter('lidar_frame_id', 'laser'), SetRemap('scan/points', '/scan'),
               IncludeLaunchDescription(lidar, launch_arguments=LIDAR_ARGUMENTS.items())),
        _alone(IncludeLaunchDescription(camera, launch_arguments=[('config_file_path', camera_driver_file(config_dir, known))])),
        Node(package='tf2_ros', executable='static_transform_publisher', name='laser_mount',
             arguments=laser_tf_arguments(config_dir)),
        Node(package='tf2_ros', executable='static_transform_publisher', name='camera_mount',
             arguments=camera_tf_arguments(config_dir)),
        Node(**JOY_NODE, parameters=[os.path.join(get_package_share_directory(joy_package), joy_file)], output='screen'),
        Node(package='foxglove_bridge', executable='foxglove_bridge', name='foxglove_bridge',
             parameters=[FOXGLOVE_VIEW], output='screen'),
    ]


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('config_dir', default_value='~/ws/config', description="The car's measured configs."),
        OpaqueFunction(function=_setup),
    ])
