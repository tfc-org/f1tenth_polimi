"""Input shaping between /joy and joy_teleop, the same on the car and in the simulator: speed limit on the D-pad,
steering deadzone and expo. Raw /joy stays as it is for anything else that reads it."""
from __future__ import annotations

import rclpy
from rcl_interfaces.msg import SetParametersResult
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import Joy

from polimi_bringup.joy_shaping import shape, step_max_speed


class JoyShaper(Node):

    def __init__(self) -> None:
        super().__init__('joy_shaper')
        for name, default in (('speed_axis', 1), ('steer_axis', 2), ('dpad_axis', 7), ('speed_scale', 5.0),
                              ('max_speed', 2.5), ('speed_step', 0.5), ('steer_deadzone', 0.05), ('steer_expo', 0.6),
                              ('swap_sticks', False)):
            self.declare_parameter(name, default)
        self.add_on_set_parameters_callback(self._check)
        self._last_dpad = 0.0
        self._pub = self.create_publisher(Joy, 'joy_shaped', 10)
        self.create_subscription(Joy, 'joy', self._shape, 10)
        self.get_logger().info(f"max speed {self._p('max_speed'):.1f} m/s at full stick; D-pad up / down "
                               f"+-{self._p('speed_step')} m/s")

    def _p(self, name: str) -> float:
        return self.get_parameter(name).value

    def _check(self, params: list[Parameter]) -> SetParametersResult:
        values = {p.name: p.value for p in params}
        top = values.get('speed_scale', self._p('speed_scale'))
        step = values.get('speed_step', self._p('speed_step'))
        problems = []
        if 'max_speed' in values and not step <= values['max_speed'] <= top:
            problems.append(f'max_speed must be in [{step}, {top}] m/s')
        if 'steer_expo' in values and not 0.0 <= values['steer_expo'] <= 1.0:
            problems.append('steer_expo must be in [0, 1]')
        if 'steer_deadzone' in values and not 0.0 <= values['steer_deadzone'] < 1.0:
            problems.append('steer_deadzone must be in [0, 1)')
        return SetParametersResult(successful=not problems, reason='; '.join(problems))

    def _shape(self, joy: Joy) -> None:
        # One /joy_shaped per /joy and nothing in between: when /joy stops, joy_teleop stops, as before.
        axes = list(joy.axes)
        dpad_axis = self._p('dpad_axis')
        dpad = axes[dpad_axis] if 0 <= dpad_axis < len(axes) else 0.0
        max_speed = step_max_speed(self._p('max_speed'), dpad, self._last_dpad, self._p('speed_step'),
                                   self._p('speed_scale'))
        self._last_dpad = dpad
        if max_speed != self._p('max_speed'):
            self.set_parameters([Parameter('max_speed', value=max_speed)])
            self.get_logger().info(f'max speed {max_speed:.1f} m/s')
        joy.axes = shape(axes, self._p('max_speed'), self._p('speed_scale'), self._p('speed_axis'),
                         self._p('steer_axis'), self._p('steer_deadzone'), self._p('steer_expo'),
                         self._p('swap_sticks'))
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
