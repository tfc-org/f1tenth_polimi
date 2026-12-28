"""Game-style gamepad driving between /joy and joy_teleop, the same on the car and in the simulator: RT forward, LT
brake and reverse, left stick steering, RB emergency stop (start clears it), D-pad speed and steering limits, unless
joy_shaper.yaml gives an action another control.
Raw /joy stays as it is for anything else that reads it."""
from __future__ import annotations

import os
import time
from collections.abc import Callable

import rclpy
from ament_index_python.packages import get_package_share_directory
from rcl_interfaces.msg import SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import Joy

from polimi_bringup.gamepads import load_controls, load_reference, positions
from polimi_bringup.joy_shaping import arm, armed_after, drive, next_estop, step_limit

PARAMETERS = (
    ('speed_axis', 1), ('steer_axis', 2), ('enable_button', 6), ('speed_scale', 5.0),
    ('enable_threshold', 0.05),
    ('max_speed', 2.5), ('speed_step', 0.5), ('max_reverse', 1.0),
    ('max_steer', 1.0), ('steer_step', 0.1), ('steer_deadzone', 0.05), ('steer_expo', 0.6),
)


class JoyShaper(Node):

    def __init__(self) -> None:
        super().__init__('joy_shaper')
        for name, default in PARAMETERS:
            self.declare_parameter(name, default)
        self.add_on_set_parameters_callback(self._check)
        config = os.path.join(get_package_share_directory('polimi_bringup'), 'config')
        self._controls = load_controls(os.path.join(config, 'joy_shaper.yaml'))
        self._at = positions(self._controls, load_reference(os.path.join(config, 'joy_reference.yaml')))
        self._last_joy = 0.0
        self._last_dpad = 0.0
        self._last_dpad_x = 0.0
        self._estop = False
        self._armed = (False, False)
        self._pub = self.create_publisher(Joy, 'joy_shaped', 10)
        self.create_subscription(Joy, 'joy', self._shape, 10)
        c = self._controls
        self.get_logger().info(
            f"{c['drive_forward']} forward up to {self._p('max_speed'):.1f} m/s, "
            f"{c['brake_and_reverse']} brake / reverse up to {self._p('max_reverse'):.1f} m/s, "
            f"{c['steer']} steers up to {self._p('max_steer'):.0%} of full lock; "
            f"{c['emergency_stop']} emergency stop, {c['clear_emergency_stop']} clears it; "
            f"{c['change_speed_limit']} +-{self._p('speed_step')} m/s, {c['change_steering_limit']} +-{self._p('steer_step'):.0%}")

    def _p(self, name: str) -> bool | int | float:
        value: bool | int | float = self.get_parameter(name).value
        return value

    def _check(self, params: list[Parameter]) -> SetParametersResult:
        values: dict[str, bool | int | float] = {p.name: p.value for p in params}

        def now(name: str) -> bool | int | float:
            return values.get(name, self._p(name))

        problems = []
        if 'max_speed' in values and not now('speed_step') <= values['max_speed'] <= now('speed_scale'):
            problems.append(f"max_speed must be in [{now('speed_step')}, {now('speed_scale')}] m/s")
        if 'max_reverse' in values and not 0.0 <= values['max_reverse'] <= now('speed_scale'):
            problems.append(f"max_reverse must be in [0, {now('speed_scale')}] m/s")
        if 'max_steer' in values and not now('steer_step') <= values['max_steer'] <= 1.0:
            problems.append(f"max_steer must be in [{now('steer_step')}, 1.0]")
        if 'steer_expo' in values and not 0.0 <= values['steer_expo'] <= 1.0:
            problems.append('steer_expo must be in [0, 1]')
        if 'steer_deadzone' in values and not 0.0 <= values['steer_deadzone'] < 1.0:
            problems.append('steer_deadzone must be in [0, 1)')
        return SetParametersResult(successful=not problems, reason='; '.join(problems))

    def _shape(self, joy: Joy) -> None:
        # One /joy_shaped per /joy and nothing in between: when /joy stops, joy_teleop stops, as before.
        axes, buttons = list(joy.axes), list(joy.buttons)
        now = time.monotonic()
        self._armed = armed_after(self._armed, now - self._last_joy)
        self._last_joy = now

        def axis(action: str, rest: float) -> float:
            index = self._at[action]
            return axes[index] if index < len(axes) else rest

        def button(action: str) -> bool:
            index = self._at[action]
            return index < len(buttons) and buttons[index] == 1

        estop = next_estop(self._estop, button('emergency_stop'), button('clear_emergency_stop'))
        if estop != self._estop:
            self._estop = estop
            if estop:
                self.get_logger().warn(f"EMERGENCY STOP ({self._controls['emergency_stop']}): speed 0 until "
                                       f"{self._controls['clear_emergency_stop']} is pressed")
            else:
                self._armed = (False, False)  # a trigger held through the reset must be released first
                self.get_logger().info(f"emergency stop cleared ({self._controls['clear_emergency_stop']}): "
                                       'release the triggers, then drive')
        self._armed = (arm(self._armed[0], axis('drive_forward', 1.0)), arm(self._armed[1], axis('brake_and_reverse', 1.0)))

        self._step('max_speed', axis('change_speed_limit', 0.0), '_last_dpad', self._p('speed_step'), self._p('speed_scale'),
                   lambda v: f'max speed {v:.1f} m/s')
        # joy_node reports D-pad left as +1: right raises the steering limit, as up raises the speed.
        self._step('max_steer', -axis('change_steering_limit', 0.0), '_last_dpad_x', self._p('steer_step'), 1.0,
                   lambda v: f'max steer {v:.0%} of full lock')

        p = {name: self._p(name) for name, _ in PARAMETERS} | self._at
        joy.axes, joy.buttons = drive(axes, buttons, p, p['max_speed'], p['max_steer'], self._estop, self._armed)
        self._pub.publish(joy)

    def _step(self, param: str, dpad: float, last: str, step: float, top: float,
              message: Callable[[float], str]) -> None:
        value = step_limit(self._p(param), dpad, getattr(self, last), step, top)
        setattr(self, last, dpad)
        if value != self._p(param):
            self.set_parameters([Parameter(param, value=value)])
            self.get_logger().info(message(value))


def main(args: list[str] | None = None) -> None:
    rclpy.init(args=args)
    node = JoyShaper()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()  # no rclpy.shutdown(): after a signal the context is already down


if __name__ == '__main__':
    main()
