"""How /joy becomes a driving command: no ROS here, so it is tested on the host."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

# A trigger counts as released up to this much travel, or up to enable_threshold when that is more.
RELEASED = 0.05
# joy_shaper's settings. Their values are only in joy_shaper.yaml.
SETTINGS = ('top_speed_mps', 'full_lock_rad', 'max_speed', 'speed_step', 'max_reverse', 'max_steer', 'steer_step',
            'steer_deadzone', 'steer_expo', 'enable_threshold')


class Command(NamedTuple):
    speed: float      # m/s, negative backwards
    steering: float   # rad, positive to the left


def setting_problems(p: Mapping[str, Any]) -> list[str]:
    """What is wrong with these settings, at the start and in ros2 param set."""
    rules = (
        (0.0 < p['speed_step'] <= p['max_speed'] <= p['top_speed_mps'],
         f"max_speed must be in [speed_step, top_speed_mps], now [{p['speed_step']}, {p['top_speed_mps']}] m/s"),
        (0.0 <= p['max_reverse'] <= p['top_speed_mps'], f"max_reverse must be in [0, {p['top_speed_mps']}] m/s"),
        (p['full_lock_rad'] > 0.0, 'full_lock_rad must be above 0'),
        (0.0 < p['steer_step'] <= p['max_steer'] <= 1.0, f"max_steer must be in [steer_step, 1], now [{p['steer_step']}, 1]"),
        (0.0 <= p['steer_expo'] <= 1.0, 'steer_expo must be in [0, 1]'),
        (0.0 <= p['steer_deadzone'] < 1.0, 'steer_deadzone must be in [0, 1)'),
        (0.0 <= p['enable_threshold'] < 0.5, 'enable_threshold must be in [0, 0.5)'),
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


def released_up_to(p: Mapping[str, float]) -> float:
    return max(RELEASED, p['enable_threshold'])


def drive(throttle: float, brake: float, stick: float, p: Mapping[str, float]) -> Command:
    """RT is forward up to max_speed. LT brakes RT's speed, down to 0 when fully pressed; with RT released it reverses up to
    max_reverse. The stick steers up to max_steer of full lock. Both triggers released: speed 0, and the stick
    still steers."""
    # A released trigger may still read a little travel: without the threshold LT would never reverse.
    threshold = released_up_to(p)
    if throttle > threshold:
        speed = p['max_speed'] * throttle * (1.0 - brake)
    elif brake > threshold:
        speed = -p['max_reverse'] * brake
    else:
        speed = 0.0
    return Command(speed, steer(stick, p['steer_deadzone'], p['steer_expo']) * p['max_steer'] * p['full_lock_rad'])


class Shaper:
    """What has to be remembered from one /joy to the next."""

    def __init__(self, at: Mapping[str, int], lost_s: float) -> None:
        self._at = at   # each action's place in /joy
        self._lost_s = lost_s   # the mux's timeout for the gamepad
        self.stopped = False
        self.steering = 0.0   # of the last /ackermann_cmd, held while stopped
        self._clear_was_held = False
        self._armed = dict.fromkeys(('drive_forward', 'brake_and_reverse'), False)
        self._last_dpad = dict.fromkeys(('change_speed_limit', 'change_steering_limit'), 0.0)
        self._last_joy = 0.0

    def limits(self, axes: Sequence[float], p: Mapping[str, float]) -> dict[str, float]:
        """max_speed and max_steer after the D-pad."""
        # joy_node reports D-pad left as +1: right raises the steering limit, as up raises the speed.
        return {'max_speed': self._step('change_speed_limit', self._axis(axes, 'change_speed_limit'),
                                        p['max_speed'], p['speed_step'], p['top_speed_mps']),
                'max_steer': self._step('change_steering_limit', -self._axis(axes, 'change_steering_limit'),
                                        p['max_steer'], p['steer_step'], 1.0)}

    def command(self, axes: Sequence[float], buttons: Sequence[int], p: Mapping[str, float], now_s: float) -> Command:
        if now_s - self._last_joy > self._lost_s:
            self._release_first()   # it may be another pad
        self._last_joy = now_s
        self._update_stop(self._button(buttons, 'emergency_stop'), self._button(buttons, 'clear_emergency_stop'))
        throttle, brake = (self._trigger(axes, action, p) for action in ('drive_forward', 'brake_and_reverse'))
        return self.stop() if self.stopped else drive(throttle, brake, self._axis(axes, 'steer'), p)

    def stop(self) -> Command:
        return Command(0.0, self.steering)   # straight wheels would take a car braking in a curve off the track

    def driven(self, steering: float) -> None:
        """The car got this steering, whoever drives: the autonomy can be in a curve when the stop comes."""
        if not self.stopped:
            self.steering = steering

    def _update_stop(self, stop: bool, clear: bool) -> None:
        """Only a new press clears: a hand that squeezes both bumpers and lets go of the stop first does not."""
        if stop:
            self.stopped = True
        elif self.stopped and clear and not self._clear_was_held:
            self.stopped = False
            self._release_first()
        self._clear_was_held = clear

    def _release_first(self) -> None:
        self._armed = dict.fromkeys(self._armed, False)

    def _trigger(self, axes: Sequence[float], action: str, p: Mapping[str, float]) -> float:
        """A trigger drives only once it has been seen released: SDL can report 0 (half travel) before the first event."""
        travel = pressed(self._axis(axes, action, rest=1.0))
        self._armed[action] = self._armed[action] or travel <= released_up_to(p)
        return travel if self._armed[action] else 0.0

    def _step(self, action: str, dpad: float, limit: float, step: float, top: float) -> float:
        last, self._last_dpad[action] = self._last_dpad[action], dpad
        return step_limit(limit, dpad, last, step, top)

    def _axis(self, axes: Sequence[float], action: str, rest: float = 0.0) -> float:
        index = self._at[action]
        return axes[index] if index < len(axes) else rest

    def _button(self, buttons: Sequence[int], action: str) -> bool:
        index = self._at[action]
        return index < len(buttons) and buttons[index] == 1
