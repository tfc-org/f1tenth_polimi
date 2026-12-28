"""Game-style gamepad driving between /joy and joy_teleop, the same on the car and in the simulator: RT forward, LT
brake and reverse, left stick steering, RB emergency stop (Start clears it), D-pad speed and steering limits.
Raw /joy stays as it is for anything else that reads it."""
from __future__ import annotations

from collections.abc import Callable

import rclpy
from rcl_interfaces.msg import SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import Joy

from polimi_bringup.joy_shaping import arm, drive, next_estop, step_limit

PARAMETERS = (
    ('speed_axis', 1), ('steer_axis', 2), ('enable_button', 6), ('speed_scale', 5.0),
    ('throttle_axis', 4), ('brake_axis', 5), ('steer_source_axis', 0), ('estop_button', 7), ('reset_button', 11),
    ('dpad_axis', 7), ('dpad_x_axis', 6), ('enable_threshold', 0.05),
    ('max_speed', 2.5), ('speed_step', 0.5), ('max_reverse', 1.0),
    ('max_steer', 1.0), ('steer_step', 0.1), ('steer_deadzone', 0.05), ('steer_expo', 0.6),
)


class JoyShaper(Node):

    def __init__(self) -> None:
        super().__init__('joy_shaper')
        for name, default in PARAMETERS:
            self.declare_parameter(name, default)
        self.add_on_set_parameters_callback(self._check)
        self._last_dpad = 0.0
        self._last_dpad_x = 0.0
        self._estop = False
        self._armed = (False, False)
        self._pub = self.create_publisher(Joy, 'joy_shaped', 10)
        self.create_subscription(Joy, 'joy', self._shape, 10)
        self.get_logger().info(
            f"RT forward up to {self._p('max_speed'):.1f} m/s, LT brake / reverse up to {self._p('max_reverse'):.1f} m/s, "
            f"left stick steers up to {self._p('max_steer'):.0%} of full lock; RB emergency stop, Start clears it; "
            f"D-pad up / down +-{self._p('speed_step')} m/s, right / left +-{self._p('steer_step'):.0%}")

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

        def axis(param: str, rest: float) -> float:
            index = int(self._p(param))
            return axes[index] if 0 <= index < len(axes) else rest

        def button(param: str) -> bool:
            index = int(self._p(param))
            return 0 <= index < len(buttons) and buttons[index] == 1

        estop = next_estop(self._estop, button('estop_button'), button('reset_button'))
        if estop != self._estop:
            self._estop = estop
            if estop:
                self.get_logger().warn('EMERGENCY STOP (RB): speed 0 until Start is pressed')
            else:
                self._armed = (False, False)  # a trigger held through the reset must be released first
                self.get_logger().info('emergency stop cleared (Start): release the triggers, then drive')
        self._armed = (arm(self._armed[0], axis('throttle_axis', 1.0)), arm(self._armed[1], axis('brake_axis', 1.0)))

        self._step('max_speed', axis('dpad_axis', 0.0), '_last_dpad', self._p('speed_step'), self._p('speed_scale'),
                   lambda v: f'max speed {v:.1f} m/s')
        # joy_node reports D-pad left as +1: right raises the steering limit, as up raises the speed.
        self._step('max_steer', -axis('dpad_x_axis', 0.0), '_last_dpad_x', self._p('steer_step'), 1.0,
                   lambda v: f'max steer {v:.0%} of full lock')

        p = {name: self._p(name) for name, _ in PARAMETERS}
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
