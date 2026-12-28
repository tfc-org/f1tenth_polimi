"""What the launch files start, as plain data: tested on the host, where ROS is not installed."""
from __future__ import annotations

from typing import TypedDict


class NodeId(TypedDict):
    package: str
    executable: str
    name: str


class Respawn(TypedDict):
    respawn: bool
    respawn_delay: float


# A program of ours that crashes starts again alone; the Orbbec drivers' launch files have no such option.
RESPAWN: Respawn = {'respawn': True, 'respawn_delay': 2.0}
MUX: NodeId = {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}
HARDWARE: dict[str, str] = {'car': 'car.launch.py', 'sim': 'sim.launch.py'}
# Keyboard and Foxglove teleop enter the mux below the gamepad, which owns /teleop as on the car.
SIM_CAR_ARGUMENTS: dict[str, str] = {'teleop_topic': 'teleop_key'}
# Car only: the gamepad on the Jetson. Its name is the one its parameters have in joy_teleop.yaml.
JOY_NODE: NodeId = {'package': 'joy', 'executable': 'joy_node', 'name': 'joy'}
# Simulator only: joy_udp stands in for the car's joy_node (gamepad datagrams from the host).
JOY_UDP: NodeId = {'package': 'polimi_bringup', 'executable': 'joy_udp', 'name': 'joy_udp'}
JOY_PORT = '8770'
# Common layer: /joy -> joy_shaper -> /joy_shaped -> joy_teleop (the car's file) -> /teleop, on the car and in the simulator.
JOY_SHAPER: NodeId = {'package': 'polimi_bringup', 'executable': 'joy_shaper', 'name': 'joy_shaper'}
JOY_TELEOP: NodeId = {'package': 'joy_teleop', 'executable': 'joy_teleop', 'name': 'joy_teleop'}
JOY_TELEOP_REMAPS = [('joy', 'joy_shaped')]
JOY_TELEOP_CONFIG = ('f1tenth_stack', 'config/joy_teleop.yaml')
# orbbec_camera's lidar.launch.py for our SL450; make lidar (scripts/jetson) gave it this address.
LIDAR_ARGUMENTS: dict[str, str] = {
    'lidar_format': 'LIDAR_SCAN', 'lidar_rate': '40',
    'enumerate_net_device': 'false', 'net_device_ip': '192.168.213.100', 'net_device_port': '2228',
}
# View only: loopback, and no publishing from Foxglove. Every topic, so a new one (the map, a path) needs no change here,
# but not the raw images: one is about 70 MB/s. Their compressed twins are offered.
FOXGLOVE_ADDRESS = ('127.0.0.1', 8765)
FOXGLOVE_VIEW: dict[str, object] = {
    'address': FOXGLOVE_ADDRESS[0], 'port': FOXGLOVE_ADDRESS[1],
    'capabilities': ['connectionGraph'], 'topic_whitelist': [r'(?!.*/image_raw$).*'],
}


def hardware_launch(hw: str) -> str:
    """The hardware launch file for hw:=, checked before stack.launch.py starts the mux."""
    if hw not in HARDWARE:
        raise RuntimeError(f"hw must be 'car' or 'sim', not '{hw}'")
    if hw == 'sim':
        sim_car_launch_file()
    return HARDWARE[hw]


def sim_car_launch_file() -> str:
    """polimi_sim's sim_car.launch.py, looked up only for hw:=sim: the jet image has no simulator."""
    from ament_index_python.packages import get_package_share_directory

    try:
        share = get_package_share_directory('polimi_sim')
    except KeyError as ex:
        raise RuntimeError('hw:=sim needs polimi_sim: the simulator runs in the arm and x86 images') from ex
    return f'{share}/launch/sim_car.launch.py'
