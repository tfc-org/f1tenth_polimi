"""The emergency stop through the real joy_shaper and mux (common.launch.py): it holds without the gamepad, above every input."""
import os
import pathlib
import signal
import subprocess
import time
from collections.abc import Iterator

import pytest

CONFIG = pathlib.Path(__file__).parents[3] / 'config'
# Its own network: a simulator that already runs is not seen, and not disturbed.
DOMAIN = 96
RB, LB = 5, 4


@pytest.fixture
def stack() -> Iterator[None]:
    packages = pytest.importorskip('ament_index_python.packages', reason='needs ROS: run it in the container')
    try:
        packages.get_package_share_directory('polimi_joy')
    except packages.PackageNotFoundError:
        pytest.skip('polimi_joy is not built: cb')
    launch = subprocess.Popen(['ros2', 'launch', 'polimi_bringup', 'common.launch.py', f'config_dir:={CONFIG}'],
                              env={**os.environ, 'ROS_DOMAIN_ID': str(DOMAIN)}, start_new_session=True)
    try:
        yield
    finally:
        launch.send_signal(signal.SIGINT)
        try:
            launch.wait(15)
        except subprocess.TimeoutExpired:
            os.killpg(launch.pid, signal.SIGKILL)


def test_the_stop_holds_without_the_gamepad_until_lb(stack: None) -> None:
    import rclpy
    from ackermann_msgs.msg import AckermannDriveStamped
    from sensor_msgs.msg import Joy

    rclpy.init(domain_id=DOMAIN)
    try:
        node = rclpy.create_node('emergency_stop_test')
        got: list[tuple[float, float]] = []
        node.create_subscription(AckermannDriveStamped, 'ackermann_cmd',
                                 lambda m: got.append((round(m.drive.speed, 3), round(m.drive.steering_angle, 3))), 50)
        pads = node.create_publisher(Joy, 'joy', 10)
        others = [(node.create_publisher(AckermannDriveStamped, topic, 1), speed, steering)
                  for topic, speed, steering in (('auto/drive', 1.0, 0.2), ('manual/key/drive', 2.0, -0.1))]

        def run(seconds: float, *held: int, pad: bool = False, keyboard: bool = False) -> list[tuple[float, float]]:
            """What the car gets while the autonomy, and the pad and the keyboard if asked, send at 20 Hz."""
            got.clear()
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                for publisher, speed, steering in others[:1 + keyboard]:
                    msg = AckermannDriveStamped()
                    msg.drive.speed, msg.drive.steering_angle = speed, steering
                    publisher.publish(msg)
                if pad:
                    pads.publish(Joy(axes=[0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0], buttons=[int(i in held) for i in range(11)]))
                tick = time.monotonic() + 0.05
                while (left := tick - time.monotonic()) > 0:
                    rclpy.spin_once(node, timeout_sec=left)
            return list(got)

        ready = time.monotonic() + 20.0
        while (1.0, 0.2) not in run(0.2) or not pads.get_subscription_count() or not node.count_publishers('emergency/joy/stop'):
            assert time.monotonic() < ready, 'the stack did not start'
        assert set(run(0.5)) == {(1.0, 0.2)}
        run(0.3, RB, pad=True)
        lost = run(1.5, keyboard=True)
        assert set(lost) == {(0.0, 0.2)}   # speed 0, in the curve the autonomy was in
        assert len(lost) > 15              # at least as often as the mux needs it
        run(0.3, LB, pad=True)
        run(0.5)
        assert set(run(0.5)) == {(1.0, 0.2)}
    finally:
        rclpy.shutdown()
