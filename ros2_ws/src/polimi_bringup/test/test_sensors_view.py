"""make jet-view: Foxglove can only look, its layout asks only for topics the bridge offers, one LiDAR address."""
import json
import pathlib
import re

import pytest

from polimi_bringup.selection import CAMERA_PROFILES, FOXGLOVE_VIEW, LIDAR_ARGUMENTS, LIDAR_FRAME, camera_view_arguments

REPO = pathlib.Path(__file__).parents[4]
LAYOUT = REPO / 'ros2_ws' / 'config' / 'foxglove' / 'sensors.json'
JETSON = REPO / 'scripts' / 'jetson' / 'home' / 'jetson' / 'common.sh'


def test_foxglove_cannot_publish_and_is_not_on_the_network() -> None:
    assert FOXGLOVE_VIEW['address'] == '127.0.0.1'
    assert FOXGLOVE_VIEW['capabilities'] == ['connectionGraph']


def test_the_layout_shows_only_offered_topics() -> None:
    if not LAYOUT.exists():
        pytest.skip('only src is mounted')
    used = set(re.findall(r'"(/(?:lidar|camera)/[\w/]+)', LAYOUT.read_text()))
    assert len(used) == 4
    assert used <= set(FOXGLOVE_VIEW['topic_whitelist'])  # type: ignore[call-overload]
    config = json.loads(LAYOUT.read_text())
    assert set(re.findall(r'\w+!\w+', json.dumps(config['layout']))) == set(config['configById'])


def test_the_laser_panel_follows_the_published_frame() -> None:
    if not LAYOUT.exists():
        pytest.skip('only src is mounted')
    assert json.loads(LAYOUT.read_text())['configById']['3D!laser']['followTf'] == LIDAR_FRAME


def test_the_lidar_is_where_make_lidar_puts_it() -> None:
    if not JETSON.exists():
        pytest.skip('only src is mounted')
    assert f"lidar_ip={LIDAR_ARGUMENTS['net_device_ip']}\n" in JETSON.read_text()


def test_the_camera_does_not_search_the_lidars_network() -> None:
    assert camera_view_arguments('720p30')['enumerate_net_device'] == 'false'


def test_a_profile_sets_the_colour_mode() -> None:
    arguments = camera_view_arguments('480p60')
    assert [arguments[f'color_{k}'] for k in ('width', 'height', 'fps', 'format')] == ['848', '480', '60', 'YUYV']


def test_make_help_and_the_docs_list_every_profile() -> None:
    if not JETSON.exists():
        pytest.skip('only src is mounted')
    help_line = next(line for line in (REPO / 'Makefile').read_text().splitlines() if line.startswith('\t\tPROFILE '))
    docs = (REPO / 'docs' / 'software' / 'docker.md').read_text()
    for name, (width, height, rate, mode) in CAMERA_PROFILES.items():
        assert name in help_line
        assert f'| `{name}` | {width}×{height} at {rate} | {mode} |' in docs
