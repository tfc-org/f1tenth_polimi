"""/joy to /manual/joy/drive, the same on the car and in the simulator: the gamepad's driving command, one for each /joy. And the
emergency stop on /emergency/joy/stop, as long as it is on, with or without /joy."""
from __future__ import annotations

import time

import rclpy
from ackermann_msgs.msg import AckermannDriveStamped
from rcl_interfaces.msg import SetParametersResult
from rclpy.clock import Clock
from rclpy.clock_type import ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.publisher import Publisher
from sensor_msgs.msg import Joy

from polimi_joy.config import controls, gamepad_timeout, joy_reference, stop_timeout
from polimi_joy.gamepads import positions
from polimi_joy.joy_shaping import SETTINGS, Command, Shaper, setting_problems


class JoyShaper(Node):

    def __init__(self) -> None:
        super().__init__('joy_shaper')
        for name in SETTINGS:
            self.declare_parameter(name, Parameter.Type.DOUBLE)
        self.add_on_set_parameters_callback(self._check)
        config_dir: str = self.declare_parameter('config_dir', Parameter.Type.STRING).value
        self._controls = c = controls(config_dir)
        self._shaper = Shaper(positions(c, joy_reference(config_dir)), gamepad_timeout(config_dir))
        self._pub = self.create_publisher(AckermannDriveStamped, 'manual/joy/drive', 1)
        self._stop_pub = self.create_publisher(AckermannDriveStamped, 'emergency/joy/stop', 1)
        self.create_subscription(Joy, 'joy', self._on_joy, 10)
        self.create_subscription(AckermannDriveStamped, 'ackermann_cmd', self._on_command, 1)
        # Steady: the Jetson's clock can be set back while the stop is on. Four in one timeout: a late one does not free the car.
        self.create_timer(stop_timeout(config_dir) / 4, self._hold_stop, clock=Clock(clock_type=ClockType.STEADY_TIME))
        p = self._settings()
        self.get_logger().info(
            f"{c['drive_forward']} forward up to {p['max_speed']:.1f} m/s, "
            f"{c['brake_and_reverse']} brake / reverse up to {p['max_reverse']:.1f} m/s, "
            f"{c['steer']} steers up to {p['max_steer']:.0%} of full lock; "
            f"{c['emergency_stop']} emergency stop, {c['clear_emergency_stop']} clears it; "
            f"{c['change_speed_limit']} +-{p['speed_step']} m/s, {c['change_steering_limit']} +-{p['steer_step']:.0%}")

    def _settings(self) -> dict[str, float]:
        return {name: self.get_parameter(name).value for name in SETTINGS}

    def _check(self, params: list[Parameter]) -> SetParametersResult:
        problems = setting_problems(self._settings() | {p.name: p.value for p in params})
        return SetParametersResult(successful=not problems, reason='; '.join(problems))

    def _on_joy(self, joy: Joy) -> None:
        # Nothing between two /joy: when the gamepad is lost, /manual/joy/drive stops and the mux drops it.
        settings = self._settings()
        limits = self._shaper.limits(joy.axes, settings)
        if changed := [Parameter(name, value=value) for name, value in limits.items() if value != settings[name]]:
            self.set_parameters(changed)
            self.get_logger().info(f"max speed {limits['max_speed']:.1f} m/s, max steer {limits['max_steer']:.0%} of full lock")
        was_stopped = self._shaper.stopped
        command = self._shaper.command(joy.axes, joy.buttons, settings | limits, time.monotonic())
        if self._shaper.stopped and not was_stopped:
            self._hold_stop()
            self.get_logger().warn(f"EMERGENCY STOP ({self._controls['emergency_stop']}): speed 0 until "
                                   f"{self._controls['clear_emergency_stop']} is pressed")
        elif was_stopped and not self._shaper.stopped:
            self.get_logger().info(f"emergency stop cleared ({self._controls['clear_emergency_stop']}): "
                                   'release the triggers, then drive')
        self._send(self._pub, command)

    def _on_command(self, command: AckermannDriveStamped) -> None:
        self._shaper.driven(command.drive.steering_angle)

    def _hold_stop(self) -> None:
        if self._shaper.stopped:
            self._send(self._stop_pub, self._shaper.stop())

    def _send(self, publisher: Publisher, command: Command) -> None:
        msg = AckermannDriveStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.drive.speed, msg.drive.steering_angle = command
        publisher.publish(msg)


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = JoyShaper()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()  # no rclpy.shutdown(): after a signal the context is already down
