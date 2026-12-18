"""How joy_shaper turns /joy into /joy_shaped: plain functions, tested on the host, where ROS is not installed."""
from __future__ import annotations


def step_max_speed(max_speed: float, dpad: float, last_dpad: float, step: float, top: float) -> float:
    """One step per D-pad press (up faster, down slower), within one step and the car's full scale."""
    if dpad == last_dpad or dpad == 0.0:
        return max_speed
    return min(top, max(step, max_speed + (step if dpad > 0 else -step)))


def steer(value: float, deadzone: float, expo: float) -> float:
    """Stick to steering command: a deadzone rescaled so travel stays continuous, then expo, gentle near the centre."""
    if abs(value) <= deadzone:
        return 0.0
    x = (abs(value) - deadzone) / (1.0 - deadzone)
    x = (1.0 - expo) * x + expo * x ** 3
    return x if value > 0 else -x


def shape(axes: list[float], max_speed: float, speed_scale: float, speed_axis: int,
          steer_axis: int, deadzone: float, expo: float, swap_sticks: bool) -> list[float]:
    """Sticks swapped if asked, then the speed axis scaled so full stick is max_speed m/s and the steering axis through
    steer(); the rest untouched."""
    shaped = list(axes)
    if swap_sticks and len(shaped) >= 4:
        # /joy puts the left stick on axes 0, 1 and the right one on 2, 3 (joy_teleop.yaml's layout).
        shaped[0:4] = shaped[2:4] + shaped[0:2]
    if speed_axis < len(shaped):
        shaped[speed_axis] *= max_speed / speed_scale
    if steer_axis < len(shaped):
        shaped[steer_axis] = steer(shaped[steer_axis], deadzone, expo)
    return shaped
