"""Listens to the running car for 5 s and prints what works. Changes nothing; exits 1 if a line says FAIL. Run it with: make jet-status"""
from __future__ import annotations

import os
import socket
import sys
import time
from collections.abc import Callable

import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import CameraInfo, Imu, Joy, LaserScan
from tf2_msgs.msg import TFMessage

from polimi_bringup.car_config import camera_fps, lidar_rate
from polimi_bringup.selection import FOXGLOVE_ADDRESS
from polimi_bringup.status import CAMERA, IMU, JOY, SCAN, report

LISTEN_S = 5.0
# Only the last part counts: at first the publishers are still being found, then their queued messages come at once.
COUNT_S = 3.0
# The camera's info comes once per image, without the 70 MB/s of the images.
TOPICS = {SCAN: LaserScan, CAMERA: CameraInfo, IMU: Imu, JOY: Joy}


def _bridge_answers() -> bool:
    try:
        with socket.create_connection(FOXGLOVE_ADDRESS, timeout=1.0):
            return True
    except OSError:
        return False


def _note_time(seen: list[float]) -> Callable[[bytes], None]:
    return lambda _: seen.append(time.monotonic())


def main() -> None:
    rclpy.init()
    node = Node('car_status')
    arrivals: dict[str, list[float]] = {topic: [] for topic in TOPICS}
    frames: set[str] = set()

    def add_frames(msg: TFMessage) -> None:
        frames.update(t.child_frame_id for t in msg.transforms)

    for topic, kind in TOPICS.items():
        node.create_subscription(kind, topic, _note_time(arrivals[topic]),
                                 QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT), raw=True)
    node.create_subscription(TFMessage, '/tf_static', add_frames,
                             QoSProfile(depth=100, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    end = time.monotonic() + LISTEN_S
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=0.1)
    rates = {topic: sum(t > end - COUNT_S for t in seen) / COUNT_S for topic, seen in arrivals.items()}
    nodes = [f'{space.rstrip("/")}/{name}' for name, space in node.get_node_names_and_namespaces()]
    config_dir = os.path.expanduser('~/ws/config')
    lines = report(nodes, rates, frames, _bridge_answers(), lidar_rate(config_dir), camera_fps(config_dir))
    for good, name, text in lines:
        print(f'  \033[32mOK\033[0m    {name:<14} {text}' if good else f'  \033[31mFAIL\033[0m  {name:<14} {text}')
    sys.exit(0 if all(good for good, _, _ in lines) else 1)
