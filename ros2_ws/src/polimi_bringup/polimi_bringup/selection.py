"""What the launch files start, as plain data: tested on the host, where ROS is not installed."""
from __future__ import annotations

MUX: dict[str, str] = {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}
HARDWARE: dict[str, str] = {'sim': 'sim.launch.py'}
# Keyboard and Foxglove teleop enter the mux below the gamepad, which owns /teleop as on the car.
SIM_CAR_ARGUMENTS: dict[str, str] = {'teleop_topic': 'teleop_key'}
# Simulator only: joy_udp stands in for the car's joy_node (gamepad datagrams from the host).
JOY_UDP: dict[str, str] = {'package': 'polimi_bringup', 'executable': 'joy_udp', 'name': 'joy_udp'}
JOY_PORT = '8770'
# Common layer: /joy -> joy_shaper -> /joy_shaped -> joy_teleop (the car's file) -> /teleop, on the car and in the simulator.
JOY_SHAPER: dict[str, str] = {'package': 'polimi_bringup', 'executable': 'joy_shaper', 'name': 'joy_shaper'}
JOY_TELEOP: dict[str, str] = {'package': 'joy_teleop', 'executable': 'joy_teleop', 'name': 'joy_teleop'}
JOY_TELEOP_REMAPS = [('joy', 'joy_shaped')]
JOY_TELEOP_CONFIG = ('f1tenth_stack', 'config/joy_teleop.yaml')
# orbbec_camera's lidar.launch.py for our SL450; make lidar (scripts/jetson) gave it this address.
LIDAR_ARGUMENTS: dict[str, str] = {
    'lidar_format': 'LIDAR_SCAN', 'lidar_rate': '40',
    'enumerate_net_device': 'false', 'net_device_ip': '192.168.213.100', 'net_device_port': '2228',
}
LIDAR_FRAME = 'lidar_lidar_frame'  # the driver's name for it: <camera_name>_lidar_frame
# gemini_330_series.launch.py, only to look at: no depth. The camera is on USB, so it must not search the LiDAR's network.
CAMERA_VIEW_ARGUMENTS: dict[str, str] = {
    'enable_depth': 'false', 'enable_point_cloud': 'false', 'enumerate_net_device': 'false',
    'enable_accel': 'true', 'enable_gyro': 'true', 'enable_sync_output_accel_gyro': 'true',
    # With it on, and depth at 30 Hz, 360p90 came at 60 Hz.
    'enable_frame_sync': 'false',
}
# The Gemini 335L's colour modes to compare in make jet-view: width, height, rate, format. It has no YUYV at 720p60.
CAMERA_PROFILES: dict[str, tuple[str, str, str, str]] = {
    '720p30': ('1280', '720', '30', 'YUYV'),
    '720p60': ('1280', '720', '60', 'MJPG'),
    '480p60': ('848', '480', '60', 'YUYV'),
    '360p90': ('640', '360', '90', 'YUYV'),
}
# View only: loopback, no publishing from Foxglove, and only light topics (the raw colour image is 83 MB/s).
FOXGLOVE_VIEW: dict[str, object] = {
    'address': '127.0.0.1', 'port': 8765, 'capabilities': ['connectionGraph'],
    'topic_whitelist': ['/lidar/scan/points', '/camera/color/image_raw/compressed', '/camera/color/camera_info',
                        '/camera/gyro_accel/sample', '/tf', '/tf_static'],
}


def camera_view_arguments(profile: str) -> dict[str, str]:
    """gemini_330_series.launch.py's arguments for make jet-view with one of CAMERA_PROFILES."""
    names = ('color_width', 'color_height', 'color_fps', 'color_format')
    return {**CAMERA_VIEW_ARGUMENTS, **dict(zip(names, CAMERA_PROFILES[profile]))}


def hardware_launch(hw: str) -> str:
    """The hardware launch file for hw:=, checked before stack.launch.py starts the mux; the car's comes with car bringup."""
    if hw == 'car':
        raise RuntimeError('hw:=car: car.launch.py comes with car bringup (TDD_F1tenth plan step 7)')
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
