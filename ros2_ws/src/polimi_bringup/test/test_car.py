"""car.launch.py: the measured files become launch arguments, polimi_car takes the ones we give it, Foxglove can look but not drive."""
import ast
import json
import math
import pathlib
import re
import shutil

import pytest
import yaml

from polimi_bringup.car_config import (
    camera_driver_file,
    camera_fps,
    camera_tf_arguments,
    laser_tf_arguments,
    lidar_arguments,
    lidar_rate,
    mux_file,
)
from polimi_bringup.selection import FOXGLOVE_VIEW
from polimi_joy.config import gamepads_folder, joy_node_file, joy_shaper_file

REPO = pathlib.Path(__file__).parents[4]
CONFIG = REPO / 'ros2_ws' / 'config'
JETSON = REPO / 'scripts' / 'jetson' / 'home' / 'jetson' / 'common.sh'
CAR_LAUNCH = pathlib.Path(__file__).parents[1] / 'launch' / 'car.launch.py'
HARDWARE = pathlib.Path(__file__).parents[2] / 'f1tenth_system' / 'polimi_car' / 'launch' / 'hardware.launch.py'
repo_only = pytest.mark.skipif(not CONFIG.exists() or not JETSON.exists(), reason='only src is mounted')


@pytest.fixture
def config(tmp_path: pathlib.Path) -> pathlib.Path:
    files = {
        'car/laser_mount.yaml': 'base_link_to_laser: {x: 0.27, y: 0.01, z: 0.11, yaw: 0.1, roll: 0.0}',
        'car/camera_mount.yaml': 'base_link_to_camera_link: {x: 0.2, y: 0.0, z: 0.3, roll: 0.0, pitch: 0.26, yaw: 0.0}',
        'car/lidar.yaml': 'address: 192.168.213.100\nrate_hz: 40\nfront_deg: 180.0',
        'car/camera.yaml': 'color_fps: 60\nenable_depth: false',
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


@pytest.mark.parametrize(('text', 'message'), [
    ('base_link_to_laser: {x: , y: 0.0, z: 0.11, yaw: 0.0}', 'base_link_to_laser: float'),
    ('base_link_to_laser: {x: 0.27, y: 0.0, z: 0.11, yaw: .nan}', 'base_link_to_laser: nan is not a finite number'),
    ('base_link_to_laser:', 'base_link_to_laser needs x, y, z, roll, pitch, yaw'),
    ('laser: {x: 0.27}', 'base_link_to_laser needs x, y, z, roll, pitch, yaw'),
])
def test_an_empty_or_not_finite_mount_value_names_its_file(config: pathlib.Path, text: str, message: str) -> None:
    (config / 'car/laser_mount.yaml').write_text(text)
    with pytest.raises(RuntimeError, match=f'laser_mount.yaml: {message}'):
        laser_tf_arguments(str(config))


@pytest.mark.parametrize('rate', ['35', '400', '-1', '.nan'])
def test_a_rate_the_lidar_does_not_have_stops(config: pathlib.Path, rate: str) -> None:
    (config / 'car/lidar.yaml').write_text(f'address: 10.0.0.2\nrate_hz: {rate}\nfront_deg: 180.0')
    with pytest.raises(RuntimeError, match=f'lidar.yaml: rate_hz must be one of 15, 20, 25, 30, 40, not {rate.lstrip(".")}'):
        lidar_arguments(str(config))


def test_the_cameras_file_goes_to_the_hardware_launch(config: pathlib.Path) -> None:
    assert camera_driver_file(str(config)) == str(config / 'car/camera.yaml')


@pytest.mark.parametrize('rate', ['40', '40.0'])
def test_the_lidars_file_goes_to_the_hardware_launch_and_to_jet_status(config: pathlib.Path, rate: str) -> None:
    (config / 'car/lidar.yaml').write_text(f'address: 10.0.0.2\nrate_hz: {rate}\nfront_deg: 180.0')
    assert lidar_arguments(str(config)) == {'lidar_ip': '10.0.0.2', 'lidar_rate': '40'}
    assert lidar_rate(str(config)) == 40.0


@pytest.mark.parametrize(('text', 'message'), [
    ('rate_hz: 40\nfront_deg: 180.0', 'lidar.yaml has no address'),
    ('address: 10.0.0.2\nfront_deg: 180.0', 'lidar.yaml has no rate_hz'),
    ('address: 10.0.0.2\nrate_hz: 40', 'lidar.yaml has no front_deg'),
    ('address: 10.0.0.2\nrate_hz: 40 Hz\nfront_deg: 180.0', "lidar.yaml: .*'40 Hz'"),
])
def test_a_wrong_lidar_file_is_named(config: pathlib.Path, text: str, message: str) -> None:
    (config / 'car/lidar.yaml').write_text(text)
    with pytest.raises(RuntimeError, match=message):
        lidar_arguments(str(config))


def test_a_missing_file_says_how_to_send_it(tmp_path: pathlib.Path) -> None:
    with pytest.raises(RuntimeError, match='camera.yaml is missing: make jet-sync'):
        camera_driver_file(str(tmp_path))
    with pytest.raises(RuntimeError, match='laser_mount.yaml is missing: make jet-sync'):
        laser_tf_arguments(str(tmp_path))
    with pytest.raises(RuntimeError, match='gamepads is missing: make jet-sync'):
        gamepads_folder(str(tmp_path))
    with pytest.raises(RuntimeError, match='joy_shaper.yaml is missing: make jet-sync'):
        joy_shaper_file(str(tmp_path))
    with pytest.raises(RuntimeError, match='joy_node.yaml is missing: make jet-sync'):
        joy_node_file(str(tmp_path))
    with pytest.raises(RuntimeError, match='mux.yaml is missing: make jet-sync'):
        mux_file(str(tmp_path))


@repo_only
def test_the_cars_folder_alone_is_complete(tmp_path: pathlib.Path) -> None:
    shutil.copytree(CONFIG / 'car', tmp_path / 'car')   # what make jet-sync sends: the simulator's files are not on the car
    config = str(tmp_path)
    laser_tf_arguments(config)
    camera_tf_arguments(config)
    lidar_arguments(config)
    assert camera_fps(config)
    assert gamepads_folder(config) == str(tmp_path / 'car/gamepads')
    assert joy_shaper_file(config) == str(tmp_path / 'car/joy_shaper.yaml')
    assert joy_node_file(config) == str(tmp_path / 'car/joy_node.yaml')
    assert mux_file(config) == str(tmp_path / 'car/mux.yaml')
    assert yaml.safe_load(pathlib.Path(camera_driver_file(config)).read_text())['enumerate_net_device'] is False


@repo_only
def test_the_simulator_has_the_lens_for_the_cars_mode() -> None:
    camera = yaml.safe_load((CONFIG / 'car/camera.yaml').read_text())
    sizes = yaml.safe_load((CONFIG / 'car/camera_calibration.yaml').read_text())['sizes']
    assert f"{camera['color_width']}x{camera['color_height']}" in sizes


@repo_only
def test_the_lidar_is_where_make_lidar_puts_it() -> None:
    assert f"lidar_ip={lidar_arguments(str(CONFIG))['lidar_ip']}\n" in JETSON.read_text()


def test_the_hardware_launch_takes_exactly_what_we_give_it(config: pathlib.Path) -> None:
    # ros2 launch drops an argument the other file does not declare, in silence.
    if not HARDWARE.exists():
        pytest.skip('f1tenth_system submodule not checked out')
    declared = [node.args[0].value for node in ast.walk(ast.parse(HARDWARE.read_text()))
                if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'DeclareLaunchArgument'
                and isinstance(node.args[0], ast.Constant)]
    assert sorted(map(str, declared)) == sorted([*lidar_arguments(str(config)), 'camera_config', 'joy_config'])
    given = CAR_LAUNCH.read_text()
    assert "*lidar_arguments(config_dir).items(), ('camera_config', camera_driver_file(config_dir))," in given
    assert "('joy_config', joy_node_file(config_dir))]" in given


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
    text = (CONFIG / 'car' / 'foxglove' / 'sensors.json').read_text()
    assert {'/scan', '/camera/color/image_raw/compressed', '/camera/gyro_accel/sample'} <= set(re.findall(r'"(/[\w/]+)', text))
    layout = json.loads(text)
    assert layout['configById']['3D!laser']['followTf'] == 'base_link'
    placed = [layout['layout'], *(panel.get('tabs') for panel in layout['configById'].values())]
    assert set(re.findall(r'\w+!\w+', json.dumps(placed))) == set(layout['configById'])
    named = set(re.findall(r'`(/[\w/]+)`', (pathlib.Path(__file__).parents[1] / 'README.md').read_text()))
    inputs = [i for script in layout['userNodes'].values() for i in re.findall(r'inputs = (\[.*?\])', script['sourceCode'])]
    # Foxglove exports what a 3D panel could publish: it reads none of that.
    panels = [{k: v for k, v in panel.items() if k != 'publish'} for panel in layout['configById'].values()]
    read = re.findall(r'"(/[\w/]+)', json.dumps(panels) + ''.join(inputs))
    topics = {t.removesuffix('/compressed') for t in read}
    made_here = {script['sourceCode'].split('output = "')[1].split('"')[0] for script in layout['userNodes'].values()}
    planned = {'/map', '/amcl_pose', '/robot_description', '/system/mode'}
    assert topics - named - made_here == planned | {'/diagnostics'}


def test_the_mux_has_the_four_inputs() -> None:
    topics = yaml.safe_load((CONFIG / 'car' / 'mux.yaml').read_text())['ackermann_mux']['ros__parameters']['topics']
    assert topics == {
        'emergency': {'topic': 'emergency/joy/stop', 'timeout': 0.2, 'priority': 200},
        'navigation': {'topic': 'auto/drive', 'timeout': 0.2, 'priority': 10},
        'keyboard': {'topic': 'manual/key/drive', 'timeout': 0.2, 'priority': 99},
        'joystick': {'topic': 'manual/joy/drive', 'timeout': 0.2, 'priority': 100},
    }


@repo_only
def test_who_drives_knows_every_input_of_the_mux() -> None:
    layout = json.loads((CONFIG / 'car' / 'foxglove' / 'sensors.json').read_text())
    labels = {rule['rawValue'] for rule in layout['configById']['Indicator!who']['rules']}
    assert set(yaml.safe_load((CONFIG / 'car' / 'mux.yaml').read_text())['ackermann_mux']['ros__parameters']['topics']) <= labels
