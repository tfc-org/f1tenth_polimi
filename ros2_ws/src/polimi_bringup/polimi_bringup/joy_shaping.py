"""How joy_shaper turns /joy into /joy_shaped: plain functions, tested on the host, where ROS is not installed."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

# A trigger counts as released below this much travel: arming, and the enable threshold's floor.
RELEASED = 0.05
# The mux's timeout for the gamepad.
LOST_S = 0.2
# joy_shaper's settings. Their values are only in joy_shaper.yaml.
INTEGERS = ('speed_axis', 'steer_axis', 'enable_button')
DECIMALS = ('speed_scale', 'enable_threshold', 'max_speed', 'speed_step', 'max_reverse', 'max_steer', 'steer_step',
            'steer_deadzone', 'steer_expo')


def setting_problems(p: Mapping[str, Any]) -> list[str]:
    """What is wrong with these settings, at the start and in ros2 param set."""
    rules = (
        (min(p[name] for name in INTEGERS) >= 0, 'speed_axis, steer_axis and enable_button must be 0 or more'),
        (0.0 < p['speed_step'] <= p['max_speed'] <= p['speed_scale'],
         f"max_speed must be in [speed_step, speed_scale], now [{p['speed_step']}, {p['speed_scale']}] m/s"),
        (0.0 <= p['max_reverse'] <= p['speed_scale'], f"max_reverse must be in [0, {p['speed_scale']}] m/s"),
        (0.0 < p['steer_step'] <= p['max_steer'] <= 1.0, f"max_steer must be in [steer_step, 1], now [{p['steer_step']}, 1]"),
        (0.0 <= p['steer_expo'] <= 1.0, 'steer_expo must be in [0, 1]'),
        (0.0 <= p['steer_deadzone'] < 1.0, 'steer_deadzone must be in [0, 1)'),
        (0.0 <= p['enable_threshold'] < 1.0, 'enable_threshold must be in [0, 1)'),
    )
    return [problem for good, problem in rules if not good]


def step_limit(limit: float, dpad: float, last_dpad: float, step: float, top: float) -> float:
    """One step per D-pad press (positive raises, negative lowers), within one step and top."""
    if dpad == last_dpad or dpad == 0.0:
        return limit
    # Rounded so that ten 0.1 steps land on 0.1, not 0.09999999999999987.
    return round(min(top, max(step, limit + (step if dpad > 0 else -step))), 6)


def steer(value: float, deadzone: float, expo: float) -> float:
    """Stick to steering command: a deadzone rescaled so travel stays continuous, then expo, gentle near the centre."""
    if abs(value) <= deadzone:
        return 0.0
    x = (abs(value) - deadzone) / (1.0 - deadzone)
    x = (1.0 - expo) * x + expo * x ** 3
    return x if value > 0 else -x


def pressed(trigger: float) -> float:
    """joy_node's trigger axis (+1 released, -1 fully pressed) as travel from 0 to 1."""
    return min(1.0, max(0.0, (1.0 - trigger) / 2.0))


def arm(armed: bool, trigger: float) -> bool:
    """A trigger drives only once it has been seen released: SDL can report 0 (half travel) before the first event."""
    return armed or pressed(trigger) < RELEASED


def armed_after(armed: tuple[bool, bool], gap_s: float) -> tuple[bool, bool]:
    """After a gap in /joy it may be another pad, whose triggers SDL can report at half travel at first: arm again."""
    return armed if gap_s <= LOST_S else (False, False)


def next_estop(latched: bool, estop: bool, reset: bool, reset_before: bool) -> bool:
    """The emergency stop latches on its button and clears only on a new press of the reset button, with its own released:
    a hand that squeezes both and lets go of one first does not clear it."""
    if estop:
        return True
    return latched and not (reset and not reset_before)


def drive(axes: list[float], buttons: list[int], p: dict[str, Any], max_speed: float, max_steer: float,
          estop: bool, armed: tuple[bool, bool]) -> tuple[list[float], list[int]]:
    """/joy in game layout to /joy_shaped in joy_teleop's layout.

    RT is forward up to max_speed. LT brakes RT's speed, down to 0 when fully pressed; with RT released it reverses up to
    max_reverse. The left stick steers up to max_steer of full lock. joy_teleop's enable button is set while a trigger is
    pressed; the latched emergency stop clears every button and axis that drives, so joy_teleop sends speed 0 (its default
    command)."""
    def axis(index: int, rest: float) -> float:
        return axes[index] if 0 <= index < len(axes) else rest

    throttle = pressed(axis(p['drive_forward'], 1.0)) if armed[0] else 0.0
    brake = pressed(axis(p['brake_and_reverse'], 1.0)) if armed[1] else 0.0
    out_axes = list(axes) + [0.0] * max(0, max(p['speed_axis'], p['steer_axis']) + 1 - len(axes))
    out_buttons = list(buttons) + [0] * max(0, p['enable_button'] + 1 - len(buttons))
    if estop:
        out_axes[p['speed_axis']] = out_axes[p['steer_axis']] = 0.0
        return out_axes, [0] * len(out_buttons)
    threshold = max(RELEASED, p['enable_threshold'])
    # A released trigger may still read a little travel: without the threshold LT would never reverse.
    speed = max_speed * throttle * (1.0 - brake) if throttle > threshold else -p['max_reverse'] * brake
    out_axes[p['speed_axis']] = speed / p['speed_scale']
    out_axes[p['steer_axis']] = steer(axis(p['steer'], 0.0), p['steer_deadzone'], p['steer_expo']) * max_steer
    out_buttons[p['enable_button']] = int(throttle > threshold or brake > threshold)
    return out_axes, out_buttons
