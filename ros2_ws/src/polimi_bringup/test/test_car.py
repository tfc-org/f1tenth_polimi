"""hw:=car: the measured files become launch arguments, polimi_car takes the ones we give it, Foxglove can look but not drive."""
import ast
import json
import math
import pathlib
import re

import pytest
import yaml

from polimi_bringup.car_config import camera_driver_file, camera_tf_arguments, gamepads_folder, laser_tf_arguments
from polimi_bringup.selection import FOXGLOVE_VIEW, LIDAR_ARGUMENTS

REPO = pathlib.Path(__file__).parents[4]
CONFIG = REPO / 'ros2_ws' / 'config'
REFERENCE = str(pathlib.Path(__file__).parents[1] / 'config' / 'joy_reference.yaml')
JETSON = REPO / 'scripts' / 'jetson' / 'home' / 'jetson' / 'common.sh'
CAR_LAUNCH = pathlib.Path(__file__).parents[1] / 'launch' / 'car.launch.py'
HARDWARE = pathlib.Path(__file__).parents[2] / 'f1tenth_system' / 'polimi_car' / 'launch' / 'hardware.launch.py'
repo_only = pytest.mark.skipif(not CONFIG.exists() or not JETSON.exists(), reason='only src is mounted')


@pytest.fixture
def config(tmp_path: pathlib.Path) -> pathlib.Path:
    files = {
        'car/laser_mount.yaml': 'base_link_to_laser: {x: 0.27, y: 0.01, z: 0.11, yaw: 0.1, roll: 0.0}',
        'car/camera_mount.yaml': 'base_link_to_camera_link: {x: 0.2, y: 0.0, z: 0.3, roll: 0.0, pitch: 0.26, yaw: 0.0}',
        'lidar/sl450.yaml': '/**: {ros__parameters: {front_deg: 180.0}}',
        'camera/gemini_335l_driver.yaml': 'color_fps: 60\nenable_depth: false',
    }
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    return tmp_path


def _value(arguments: list[str], name: str) -> str:
    return arguments[arguments.index(f'--{name}') + 1]


def test_the_laser_frame_is_turned_by_the_angle_the_sensor_calls_its_front(config: pathlib.Path) -> None:
    arguments = laser_tf_arguments(str(config))
    assert [_value(arguments, k) for k in ('x', 'y', 'z', 'frame-id', 'child-frame-id')] == ['0.27', '0.01', '0.11', 'base_link', 'laser']
    assert float(_value(arguments, 'yaw')) == pytest.approx(0.1 - math.pi)


@pytest.mark.parametrize('tilt', ['roll', 'pitch'])
def test_a_tilted_lidar_stops(config: pathlib.Path, tilt: str) -> None:
    (config / 'car/laser_mount.yaml').write_text(f'base_link_to_laser: {{x: 0.27, y: 0.0, z: 0.11, yaw: 0.0, {tilt}: 0.035}}')
    with pytest.raises(RuntimeError, match='laser_mount.yaml: the LiDAR must be level'):
        laser_tf_arguments(str(config))


def test_the_camera_mount_is_as_measured(config: pathlib.Path) -> None:
    arguments = camera_tf_arguments(str(config))
    assert [_value(arguments, k) for k in ('z', 'pitch', 'yaw', 'child-frame-id')] == ['0.3', '0.26', '0.0', 'camera_link']


def test_a_mount_without_a_value_is_named(config: pathlib.Path) -> None:
    (config / 'car/laser_mount.yaml').write_text('base_link_to_laser: {x: 0.27, y: 0.0, yaw: 0.0}')
    with pytest.raises(RuntimeError, match='laser_mount.yaml: base_link_to_laser has no z'):
        laser_tf_arguments(str(config))


def test_a_decimal_comma_names_its_file(config: pathlib.Path) -> None:
    (config / 'car/laser_mount.yaml').write_text('base_link_to_laser: {x: "0,27", y: 0.0, z: 0.11, yaw: 0.0}')
    with pytest.raises(RuntimeError, match="laser_mount.yaml: base_link_to_laser: .*'0,27'"):
        laser_tf_arguments(str(config))


def test_the_cameras_file_goes_to_the_hardware_launch(config: pathlib.Path) -> None:
    assert camera_driver_file(str(config)) == str(config / 'camera/gemini_335l_driver.yaml')


def test_a_missing_file_says_how_to_send_it(tmp_path: pathlib.Path) -> None:
    with pytest.raises(RuntimeError, match='gemini_335l_driver.yaml is missing: make jet-sync'):
        camera_driver_file(str(tmp_path))
    with pytest.raises(RuntimeError, match='laser_mount.yaml is missing: make jet-sync|sl450.yaml is missing: make jet-sync'):
        laser_tf_arguments(str(tmp_path))
    with pytest.raises(RuntimeError, match='gamepads is missing: make jet-sync'):
        gamepads_folder(str(tmp_path), REFERENCE)


@repo_only
def test_our_own_files_are_complete() -> None:
    laser_tf_arguments(str(CONFIG))
    camera_tf_arguments(str(CONFIG))
    assert gamepads_folder(str(CONFIG), REFERENCE) == str(CONFIG / 'gamepads')
    assert yaml.safe_load((CONFIG / 'camera/gemini_335l_driver.yaml').read_text())['enumerate_net_device'] is False


@repo_only
def test_the_lidar_is_where_make_lidar_puts_it() -> None:
    assert f"lidar_ip={LIDAR_ARGUMENTS['lidar_ip']}\n" in JETSON.read_text()


def test_the_hardware_launch_takes_exactly_what_we_give_it() -> None:
    # ros2 launch drops an argument the other file does not declare, in silence.
    if not HARDWARE.exists():
        pytest.skip('f1tenth_system submodule not checked out')
    declared = [node.args[0].value for node in ast.walk(ast.parse(HARDWARE.read_text()))
                if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'DeclareLaunchArgument'
                and isinstance(node.args[0], ast.Constant)]
    assert sorted(map(str, declared)) == sorted([*LIDAR_ARGUMENTS, 'camera_config'])
    assert "*LIDAR_ARGUMENTS.items(), ('camera_config'," in CAR_LAUNCH.read_text()


def test_foxglove_cannot_publish_and_is_not_on_the_network() -> None:
    assert FOXGLOVE_VIEW['address'] == '127.0.0.1'
    assert FOXGLOVE_VIEW['capabilities'] == ['connectionGraph']


def _offered(topic: str) -> bool:
    patterns = FOXGLOVE_VIEW['topic_whitelist']
    assert isinstance(patterns, list)
    return any(re.fullmatch(p, topic) for p in patterns)


def test_foxglove_offers_every_topic_but_the_raw_images() -> None:
    assert all(_offered(t) for t in ('/scan', '/map', '/tf', '/camera/color/image_raw/compressed', '/camera/gyro_accel/sample'))
    assert not _offered('/camera/color/image_raw')


@repo_only
def test_the_layout_shows_what_the_car_publishes() -> None:
    text = (CONFIG / 'foxglove' / 'sensors.json').read_text()
    assert {'/scan', '/camera/color/image_raw/compressed', '/camera/gyro_accel/sample'} <= set(re.findall(r'"(/[\w/]+)', text))
    layout = json.loads(text)
    assert layout['configById']['3D!laser']['followTf'] == 'base_link'
    assert set(re.findall(r'\w+!\w+', json.dumps(layout['layout']))) == set(layout['configById'])
