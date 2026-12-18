"""How joy_shaper turns /joy into /joy_shaped: plain functions, tested on the host, where ROS is not installed."""
from __future__ import annotations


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


def shape(axes: list[float], max_speed: float, speed_scale: float, speed_axis: int,
          steer_axis: int, deadzone: float, expo: float, swap_sticks: bool, max_steer: float) -> list[float]:
    """Sticks swapped if asked, then the speed axis scaled so full stick is max_speed m/s and the steering axis through
    steer() and scaled so full stick is max_steer of full lock; the rest untouched."""
    shaped = list(axes)
    if swap_sticks and len(shaped) >= 4:
        # /joy puts the left stick on axes 0, 1 and the right one on 2, 3 (joy_teleop.yaml's layout).
        shaped[0:4] = shaped[2:4] + shaped[0:2]
    if speed_axis < len(shaped):
        shaped[speed_axis] *= max_speed / speed_scale
    if steer_axis < len(shaped):
        shaped[steer_axis] = steer(shaped[steer_axis], deadzone, expo) * max_steer
    return shaped
