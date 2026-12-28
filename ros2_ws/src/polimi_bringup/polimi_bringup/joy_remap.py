"""The car's gamepad to /joy: joy_node's /joy_raw has the pad's own numbers, /joy always joy_reference.yaml's. The pad's file
is found by its ID, so pads can be swapped while the car runs."""
from __future__ import annotations

import os
import time

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from sensor_msgs.msg import Joy

from polimi_bringup.gamepads import Gamepad, connected_gamepads, convert, load_controls, load_gamepads, load_reference, pick

# joy_node does not say which pad it opened, so Linux is asked. Shorter than any swap by hand.
LOOK_S = 0.1


class JoyRemap(Node):

    def __init__(self) -> None:
        super().__init__('joy_remap')
        config = os.path.join(get_package_share_directory('polimi_bringup'), 'config')
        self._reference = load_reference(os.path.join(config, 'joy_reference.yaml'))
        self._used = set(load_controls(os.path.join(config, 'joy_shaper.yaml')).values())
        self._pads = load_gamepads(self.declare_parameter('gamepads', '').value, self._reference)
        self._pad: Gamepad | None = None
        self._said = ''
        self._looked = 0.0
        self._pub = self.create_publisher(Joy, 'joy', 10)
        self.create_subscription(Joy, 'joy_raw', self._remap, 10)
        self.get_logger().info(f'gamepads with a file: {"; ".join(p.name for p in self._pads.values())}')

    def _remap(self, joy: Joy) -> None:
        # One /joy per /joy_raw and nothing in between: when joy_node stops, /joy stops.
        now = time.monotonic()
        if now - self._looked > LOOK_S:
            self._looked = now
            self._pad, text = pick(connected_gamepads(), self._pads, self._used)
            if text != self._said:
                self._said = text
                if self._pad:
                    self.get_logger().info(text)
                else:
                    self.get_logger().warning(text)
        if self._pad is None:
            return
        try:
            joy.axes, joy.buttons = convert(self._pad, self._reference, joy.axes, joy.buttons)
        except ValueError as ex:
            self.get_logger().error(f'nothing on /joy: {ex}', throttle_duration_sec=5.0)
            return
        self._pub.publish(joy)


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = JoyRemap()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()  # no rclpy.shutdown(): after a signal the context is already down


if __name__ == '__main__':
    main()
