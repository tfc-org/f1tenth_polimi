"""The car and the simulator start the same driving stack (polimi_bringup's common.launch.py). Beyond it, each starts exactly
the hardware listed here: a driving node belongs in common.launch.py, never in one side."""
import pathlib
import re
import shutil
from collections import Counter

import pytest
import yaml

SRC = pathlib.Path(__file__).parents[2]
ROS2_WS = SRC.parent

CAR = [
    'foxglove_bridge/foxglove_bridge',
    'joy/joy_node',
    'orbbec_camera/orbbec_camera::OBCameraNodeDriver',   # the LiDAR
    'orbbec_camera/orbbec_camera::OBCameraNodeDriver',   # the camera
    'polimi_joy/joy_remap',
    'rclcpp_components/component_container',
    'rclcpp_components/component_container',
    'tf2_ros/static_transform_publisher',   # the LiDAR's mount
    'tf2_ros/static_transform_publisher',   # the camera's mount
]
SIM = [
    'f1tenth_gym_ros/gym_bridge',
    'foxglove_bridge/foxglove_bridge',
    'nav2_lifecycle_manager/lifecycle_manager',   # of the gym's own map, on /sim/map
    'nav2_map_server/map_server',
    'polimi_sim/actuation_model',
    'polimi_sim/camera_model',
    'polimi_sim/lidar_model',
    'polimi_sim/odom_model',
    'polimi_sim/sim_reset',
    'polimi_sim/teleop_bridge',
    'polimi_sim/track_monitor',
    'polimi_sim/world_publisher',
    'polimi_sim_bringup/joy_udp',
    'robot_state_publisher/robot_state_publisher',
    'tf2_ros/static_transform_publisher',   # the LiDAR's mount
    'tf2_ros/static_transform_publisher',   # the camera's mount
    'tf2_ros/static_transform_publisher',   # inside the camera, to its lens
]


def test_the_cars_packages_do_not_name_the_simulator() -> None:
    bringup, joy = SRC / 'polimi_bringup', SRC / 'polimi_joy'
    files = [*(package / name for package in (bringup, joy) for name in ('setup.py', 'package.xml')),
             *(f for folder in (bringup / 'launch', bringup / 'polimi_bringup', joy / 'polimi_joy') for f in folder.glob('*.*')),
             *(ROS2_WS / 'config' / 'car' / f for f in ('joy_shaper.yaml', 'joy_reference.yaml', 'mux.yaml'))]
    assert len(files) > 16
    named = {f.name: found for f in files if (found := re.findall(r'polimi_sim|\bsim(?:_car)?\.launch|joy_udp|hw:=', f.read_text()))}
    assert not named


def test_the_mux_listens_where_the_gamepad_and_the_keyboard_send() -> None:
    inputs = yaml.safe_load((ROS2_WS / 'config/car/mux.yaml').read_text())['ackermann_mux']['ros__parameters']['topics']
    shaper = (SRC / 'polimi_joy/polimi_joy/joy_shaper.py').read_text()
    sim = (SRC / 'polimi_sim_bringup/launch/sim.launch.py').read_text()
    sent = re.findall(r"create_publisher\(AckermannDriveStamped, '(.+?)'", shaper)
    assert sent == [inputs[name]['topic'] for name in ('joystick', 'emergency')]
    assert re.findall(r"\('teleop_topic', '(.+?)'\)", sim) == [inputs['keyboard']['topic']]


def _starts(launch_file: pathlib.Path, **arguments: str) -> Counter[str]:
    """What launch_file would start, as package/program. Nothing runs."""
    from launch import LaunchContext, LaunchDescriptionEntity
    from launch.actions import ExecuteLocal, IncludeLaunchDescription, RegisterEventHandler, TimerAction
    from launch.launch_description_sources import PythonLaunchDescriptionSource
    from launch.utilities import perform_substitutions
    from launch_ros.actions import ComposableNodeContainer, LoadComposableNodes, Node

    context = LaunchContext()
    context.launch_configurations.update(arguments)
    found: Counter[str] = Counter()

    def text(value: object) -> str:
        return value if isinstance(value, str) else perform_substitutions(context, value)

    def walk(entity: LaunchDescriptionEntity) -> None:
        assert not isinstance(entity, RegisterEventHandler | TimerAction), 'a node started later: this test does not see it'
        if not isinstance(entity, ExecuteLocal | LoadComposableNodes):
            for child in entity.visit(context) or []:
                walk(child)
            return
        if entity.condition is not None and not entity.condition.evaluate(context):
            return
        if isinstance(entity, Node):
            found[f'{text(entity.node_package)}/{text(entity.node_executable)}'] += 1
        elif isinstance(entity, ExecuteLocal):
            found['a program that is not a ROS node'] += 1
        for kind in (ComposableNodeContainer, LoadComposableNodes):
            if isinstance(entity, kind):
                for node in vars(entity)[f'_{kind.__name__}__composable_node_descriptions'] or []:
                    found[f'{text(node.package)}/{text(node.node_plugin)}'] += 1

    walk(IncludeLaunchDescription(PythonLaunchDescriptionSource(str(launch_file)), launch_arguments=arguments.items()))
    return found


def _share(package: str) -> pathlib.Path:
    packages = pytest.importorskip('ament_index_python.packages', reason='needs ROS: run it in the container')
    try:
        return pathlib.Path(packages.get_package_share_directory(package))
    except packages.PackageNotFoundError:
        pytest.skip(f'{package} is not installed: docker compose build, then cb')


def _beyond_the_stack(side: Counter[str]) -> list[str]:
    stack = _starts(_share('polimi_bringup') / 'launch' / 'common.launch.py', config_dir=str(ROS2_WS / 'config'))
    assert stack and stack <= side, 'this side does not start the whole driving stack'
    return sorted((side - stack).elements())


def test_beyond_the_stack_the_car_starts_only_its_hardware() -> None:
    _share('orbbec_camera')
    car = _starts(_share('polimi_bringup') / 'launch' / 'car.launch.py', config_dir=str(ROS2_WS / 'config'))
    assert _beyond_the_stack(car) == CAR


def test_beyond_the_stack_the_simulator_starts_only_its_hardware(tmp_path: pathlib.Path) -> None:
    # Copies: every start draws the world's files again. demo_room: the only map with a camera and a track.
    shutil.copytree(ROS2_WS / 'config', tmp_path / 'config')
    shutil.copytree(ROS2_WS / 'maps' / 'src', tmp_path / 'maps' / 'src')
    sim = _starts(_share('polimi_sim_bringup') / 'launch' / 'sim.launch.py', map='demo_room',
                  config_dir=str(tmp_path / 'config'), maps_dir=str(tmp_path / 'maps'))
    assert _beyond_the_stack(sim) == SIM
