"""Input shaping between /joy and joy_teleop, the same on the car and in the simulator: speed limit on the D-pad,
steering deadzone and expo. Raw /joy stays as it is for anything else that reads it."""
from __future__ import annotations

import rclpy
from rcl_interfaces.msg import SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import Joy

from polimi_bringup.joy_shaping import shape, step_limit


class JoyShaper(Node):

    def __init__(self) -> None:
        super().__init__('joy_shaper')
        for name, default in (('speed_axis', 1), ('steer_axis', 2), ('dpad_axis', 7), ('dpad_x_axis', 6),
                              ('speed_scale', 5.0), ('max_speed', 2.5), ('speed_step', 0.5), ('max_steer', 1.0),
                              ('steer_step', 0.1), ('steer_deadzone', 0.05), ('steer_expo', 0.6), ('swap_sticks', False)):
            self.declare_parameter(name, default)
        self.add_on_set_parameters_callback(self._check)
        self._last_dpad = 0.0
        self._last_dpad_x = 0.0
        self._pub = self.create_publisher(Joy, 'joy_shaped', 10)
        self.create_subscription(Joy, 'joy', self._shape, 10)
        self.get_logger().info(f"max speed {self._p('max_speed'):.1f} m/s at full stick; D-pad up / down "
                               f"+-{self._p('speed_step')} m/s")
        self.get_logger().info(f"max steer {self._p('max_steer'):.0%} of full lock; D-pad right / left "
                               f"+-{self._p('steer_step'):.0%}")

    def _p(self, name: str) -> float:
        return self.get_parameter(name).value

    def _axis(self, axes: list[float], param: str) -> float:
        index = self._p(param)
        return axes[index] if 0 <= index < len(axes) else 0.0

    def _check(self, params: list[Parameter]) -> SetParametersResult:
        values = {p.name: p.value for p in params}
        top = values.get('speed_scale', self._p('speed_scale'))
        step = values.get('speed_step', self._p('speed_step'))
        problems = []
        if 'max_speed' in values and not step <= values['max_speed'] <= top:
            problems.append(f'max_speed must be in [{step}, {top}] m/s')
        steer_step = values.get('steer_step', self._p('steer_step'))
        if 'max_steer' in values and not steer_step <= values['max_steer'] <= 1.0:
            problems.append(f'max_steer must be in [{steer_step}, 1.0]')
        if 'steer_expo' in values and not 0.0 <= values['steer_expo'] <= 1.0:
            problems.append('steer_expo must be in [0, 1]')
        if 'steer_deadzone' in values and not 0.0 <= values['steer_deadzone'] < 1.0:
            problems.append('steer_deadzone must be in [0, 1)')
        return SetParametersResult(successful=not problems, reason='; '.join(problems))

    def _shape(self, joy: Joy) -> None:
        # One /joy_shaped per /joy and nothing in between: when /joy stops, joy_teleop stops, as before.
        axes = list(joy.axes)
        dpad = self._axis(axes, 'dpad_axis')
        max_speed = step_limit(self._p('max_speed'), dpad, self._last_dpad, self._p('speed_step'), self._p('speed_scale'))
        self._last_dpad = dpad
        if max_speed != self._p('max_speed'):
            self.set_parameters([Parameter('max_speed', value=max_speed)])
            self.get_logger().info(f'max speed {max_speed:.1f} m/s')
        # joy_node reports D-pad left as +1: right raises the steering limit, as up raises the speed.
        dpad_x = -self._axis(axes, 'dpad_x_axis')
        max_steer = step_limit(self._p('max_steer'), dpad_x, self._last_dpad_x, self._p('steer_step'), 1.0)
        self._last_dpad_x = dpad_x
        if max_steer != self._p('max_steer'):
            self.set_parameters([Parameter('max_steer', value=max_steer)])
            self.get_logger().info(f'max steer {max_steer:.0%} of full lock')
        joy.axes = shape(axes, self._p('max_speed'), self._p('speed_scale'), self._p('speed_axis'),
                         self._p('steer_axis'), self._p('steer_deadzone'), self._p('steer_expo'),
                         self._p('swap_sticks'), self._p('max_steer'))
        self._pub.publish(joy)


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
