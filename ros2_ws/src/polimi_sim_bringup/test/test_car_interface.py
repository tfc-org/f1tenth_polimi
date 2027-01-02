"""The running simulator serves the car interface as polimi_bringup's README gives it: names, types, direction, frames."""
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import time
from collections.abc import Iterator
from typing import NamedTuple

import pytest

SRC = pathlib.Path(__file__).parents[2]
README = SRC / 'polimi_bringup' / 'README.md'
LAYOUT = SRC.parent / 'config' / 'sim' / 'foxglove' / 'simulator.json'
START_S = 45.0
# Its own network and ports: a simulator that already runs is not seen, and not disturbed.
DOMAIN, JOY_PORT, FOXGLOVE_PORT = 97, 8797, 8798


class Topic(NamedTuple):
    name: str
    type: str
    frame: str | None
    node: str       # the simulator's node that serves it
    down: bool      # from the stack to the car, not from the car to the stack


class Frames(NamedTuple):
    parent: str
    child: str


def _table() -> list[Topic | Frames]:
    """The rows the simulator serves today: not the planned ones."""
    section = README.read_text().split('## The car interface')[1].split('\n## ')[0]
    rows = [[cell.strip() for cell in line.strip('|').split('|')] for line in section.splitlines() if line.startswith('|')]
    assert rows[0] == ['Topic / frame', 'Type', 'Car', 'Simulator']
    found: list[Topic | Frames] = []
    for what, kind, _, simulator in rows[2:]:
        if 'planned' in simulator:
            continue
        if frames := re.fullmatch(r'TF `(\w+) → (\w+)`', what):
            found.append(Frames(*frames.groups()))
            continue
        name, node = re.match(r'`(/[\w/]+)`', what), re.match(r'`(\w+)`', simulator)
        assert name and node, f'cannot read this row: {what}'
        frame = re.search(r'frame `(\w+)`', what)
        found.append(Topic(name[1], kind.strip('`'), frame and frame[1], node[1], name[1] == '/ackermann_cmd'))
    return found


def test_the_table_is_read() -> None:
    table = _table()
    assert Topic('/scan', 'LaserScan', 'laser', 'lidar_model', False) in table
    assert Topic('/ackermann_cmd', 'AckermannDriveStamped', None, 'actuation_model', True) in table
    assert Frames('base_link', 'laser') in table


def _layout_topics() -> set[str]:
    """What the Foxglove layout reads. Its script's own topic and the click tools' topics are not the simulator's."""
    layout = json.loads(LAYOUT.read_text())
    panels = json.dumps([{k: v for k, v in panel.items() if k != 'publish'} for panel in layout['configById'].values()])
    scripts = ' '.join(re.findall(r'inputs = \[.*?\]', layout['userNodes']['odom_error']['sourceCode']))
    return {t for t in re.findall(r'"(/[\w/]+)', panels + scripts) if not t.startswith('/studio_script/')}


def test_the_layout_is_read() -> None:
    assert {'/scan', '/ego_robot_description', '/camera/color/image_raw/compressed', '/odom', '/diagnostics'} <= _layout_topics()
    layout = json.loads(LAYOUT.read_text())
    placed = [layout['layout'], *(panel.get('tabs') for panel in layout['configById'].values())]
    assert set(re.findall(r'\w+!\w+', json.dumps(placed))) == set(layout['configById'])


@pytest.fixture
def simulator(tmp_path: pathlib.Path) -> Iterator[pathlib.Path]:
    """The simulator on copies of our configs: every start draws the world's files again. Yields its log."""
    packages = pytest.importorskip('ament_index_python.packages', reason='needs ROS: run it in the container')
    try:
        packages.get_package_share_directory('polimi_sim_bringup')
    except packages.PackageNotFoundError:
        pytest.skip('polimi_sim_bringup is not built: cb')
    shutil.copytree(SRC.parent / 'config', tmp_path / 'config')
    shutil.copytree(SRC.parent / 'maps' / 'src', tmp_path / 'maps' / 'src')
    log = tmp_path / 'log'
    with log.open('w') as out:
        launch = subprocess.Popen(
            ['ros2', 'launch', 'polimi_sim_bringup', 'sim.launch.py', 'map:=demo_room', f'config_dir:={tmp_path}/config',
             f'maps_dir:={tmp_path}/maps', f'foxglove_port:={FOXGLOVE_PORT}'],
            env={**os.environ, 'ROS_DOMAIN_ID': str(DOMAIN), 'JOY_PORT': str(JOY_PORT)},
            stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            yield log
        finally:
            launch.send_signal(signal.SIGINT)
            try:
                launch.wait(15)
            except subprocess.TimeoutExpired:
                os.killpg(launch.pid, signal.SIGKILL)


def test_the_simulator_serves_every_row_and_the_layout(simulator: pathlib.Path) -> None:
    import rclpy
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
    from rosidl_runtime_py.utilities import get_message
    from tf2_msgs.msg import TFMessage

    table, layout = _table(), _layout_topics()
    topics, frames = [r for r in table if isinstance(r, Topic)], [r for r in table if isinstance(r, Frames)]
    rclpy.init(domain_id=DOMAIN)
    try:
        node = rclpy.create_node('car_interface_test')
        pairs: set[tuple[str, str]] = set()
        frame_of: dict[str, str] = {}

        def add_pairs(msg: TFMessage) -> None:
            pairs.update((t.header.frame_id, t.child_frame_id) for t in msg.transforms)

        node.create_subscription(TFMessage, '/tf', add_pairs, 100)
        node.create_subscription(TFMessage, '/tf_static', add_pairs, QoSProfile(depth=100, durability=DurabilityPolicy.TRANSIENT_LOCAL))

        def problems() -> list[str]:
            types = dict(node.get_topic_names_and_types())
            wrong = [f'no transform {f.parent} -> {f.child}' for f in frames if f not in pairs]
            wrong += [f'{t}: in the Foxglove layout, not in the simulator' for t in sorted(layout - set(types))]
            for t in topics:
                ends = node.get_subscriptions_info_by_topic(t.name) if t.down else node.get_publishers_info_by_topic(t.name)
                names = [end.node_name for end in ends if end.node_name != node.get_name()]
                if t.down:
                    names = [name for name in names if name != 'joy_shaper']   # it only looks: a stop keeps the last steering
                if names != [t.node]:
                    wrong.append(f'{t.name}: {"read" if t.down else "sent"} by {names}, not by {t.node} alone')
                elif [kind.split('/')[-1] for kind in types[t.name]] != [t.type]:
                    wrong.append(f'{t.name}: type {types[t.name]}, not {t.type}')
                elif t.frame and t.name not in frame_of:
                    frame_of[t.name] = ''
                    node.create_subscription(get_message(types[t.name][0]), t.name,
                                             lambda msg, name=t.name: frame_of.update({name: msg.header.frame_id}),
                                             QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT))
                if t.frame and frame_of.get(t.name) != t.frame:
                    wrong.append(f'{t.name}: frame {frame_of.get(t.name)!r}, not {t.frame!r}')
            return wrong

        end = time.monotonic() + START_S
        while (wrong := problems()) and time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=0.1)
        assert not wrong, '\n'.join([*wrong, 'The end of its log:', simulator.read_text()[-2000:]])
    finally:
        rclpy.shutdown()
