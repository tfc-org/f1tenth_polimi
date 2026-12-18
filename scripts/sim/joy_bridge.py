# /// script
# requires-python = ">=3.11"
# dependencies = ["pygame-ce>=2.5"]
# ///
# Runs on the host (make joy): Docker Desktop on macOS can't pass a gamepad into the container, so this reads it here
# and sends it to joy_udp in the simulator, which publishes /joy. It makes the /joy joy_node makes on the car.
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time

DEADZONE = 0.01  # the car's joy_teleop.yaml
RATE_HZ = 20.0  # the car's autorepeat_rate: joy_teleop publishes once per /joy, so a held stick must keep sending
# Speed limit, sim only: the car's joy_teleop.yaml maps axis 1 to speed at 5.0 m/s per unit; the D-pad scales that axis.
SPEED_AXIS = 1
SPEED_SCALE = 5.0
SPEED_STEP = 0.5
MAX_SPEED = 2.5


def ros_axis(value: float, deadzone: float = DEADZONE) -> float:
    """joy_node's convertRawAxisValueToROS on SDL's value: sign flipped (up and left positive), smooth deadzone."""
    raw = max(-32767.0, min(32767.0, round(value * 32768.0)))
    unscaled = 32767.0 * deadzone
    if raw > unscaled:
        raw -= unscaled
    elif raw < -unscaled:
        raw += unscaled
    else:
        return 0.0
    # Clamped: full travel computes to 1.0000000000000002 in doubles (joy_node's float32 rounds it), and joy_udp drops > 1.
    return max(-1.0, min(1.0, raw * -1.0 / (1.0 - deadzone) / 32767.0))


def hat_axes(x: int, y: int) -> list[float]:
    """joy_node appends each hat as two axes: left +1 / right -1, then up +1 / down -1."""
    return [float(-x), float(y)]


def reorder(values: list, order: list[int], what: str) -> list:
    """values[order[i]] in slot i, so slot i is what joy_node on the car reports at index i; no order keeps them."""
    if not order:
        return list(values)
    if max(order) >= len(values):
        sys.exit(f'--{what} uses {what[:-1]} {max(order)}, this pad has {len(values)} (0..{len(values) - 1})')
    return [values[i] for i in order]


def joy_state(pad) -> tuple[list[float], list[int]]:
    axes = [ros_axis(pad.get_axis(i)) for i in range(pad.get_numaxes())]
    for hat in range(pad.get_numhats()):
        axes += hat_axes(*pad.get_hat(hat))
    return axes, [int(pad.get_button(i)) for i in range(pad.get_numbuttons())]


def step_max_speed(max_speed: float, hat_y: int, last_hat_y: int) -> float:
    """One SPEED_STEP per D-pad press (up faster, down slower), within one step and the car's full scale."""
    if hat_y == last_hat_y or hat_y == 0:
        return max_speed
    return min(SPEED_SCALE, max(SPEED_STEP, max_speed + hat_y * SPEED_STEP))


def limit_speed(axes: list[float], max_speed: float) -> list[float]:
    """The car's speed axis scaled so that full stick is max_speed m/s; the other axes untouched."""
    if len(axes) <= SPEED_AXIS:
        return axes
    limited = list(axes)
    limited[SPEED_AXIS] *= max_speed / SPEED_SCALE
    return limited


def show(axes: list[float], buttons: list[int]) -> None:
    moved = ' '.join(f'{i}:{a:+.2f}' for i, a in enumerate(axes) if a)
    pressed = ' '.join(str(i) for i, b in enumerate(buttons) if b)
    print(f'\r\033[Kaxes {moved or "-"} | buttons {pressed or "-"}', end='', flush=True)


def indices(text: str) -> list[int]:
    order = [int(i) for i in text.split(',')] if text else []
    if any(i < 0 for i in order):
        raise argparse.ArgumentTypeError(f'indices start at 0: {text}')
    return order


def main() -> None:
    parser = argparse.ArgumentParser(description='Gamepad on this computer to /joy in the simulator.')
    parser.add_argument('--port', type=int, default=int(os.environ.get('JOY_PORT', '8770')),
                        help='UDP port of joy_udp, published by docker-compose (default: JOY_PORT or 8770)')
    parser.add_argument('--axes', type=indices, default=[],
                        help="this pad's axis for each of the car's, e.g. 0,1,3,2 (default: as they come)")
    parser.add_argument('--buttons', type=indices, default=[],
                        help="this pad's button for each of the car's (default: as they come)")
    parser.add_argument('--max-speed', type=float, default=MAX_SPEED,
                        help=f'speed at full stick at start, in m/s; the D-pad changes it by {SPEED_STEP} '
                             f'(default: {MAX_SPEED}, at most {SPEED_SCALE})')
    parser.add_argument('--show', action='store_true',
                        help='print moved axes and pressed buttons, before --axes / --buttons, to find the mapping')
    args = parser.parse_args()
    if not SPEED_STEP <= args.max_speed <= SPEED_SCALE:
        parser.error(f'--max-speed must be between {SPEED_STEP} and {SPEED_SCALE} m/s')
    max_speed, last_hat_y = args.max_speed, 0

    # Keep reading while Foxglove or the browser has the focus, not this terminal.
    os.environ['SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS'] = '1'
    # macOS: SDL's Game Controller backend claims the pad but never reports it to a terminal program; IOKit does.
    os.environ['SDL_JOYSTICK_MFI'] = '0'
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    import pygame

    pygame.init()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    target = ('127.0.0.1', args.port)
    pad = None
    print(f'Waiting for a gamepad; sending to joy_udp on udp://{target[0]}:{target[1]}. Ctrl-C quits.')
    print(f'Max speed {max_speed:.1f} m/s at full stick; D-pad up / down: +/- {SPEED_STEP} m/s.')
    try:
        while True:
            for event in pygame.event.get():
                if event.type == pygame.JOYDEVICEADDED and pad is None:
                    pad = pygame.joystick.Joystick(event.device_index)
                    print(f'\nConnected: {pad.get_name()}, {pad.get_numaxes()} axes, {pad.get_numhats()} hats, '
                          f'{pad.get_numbuttons()} buttons')
                elif event.type == pygame.JOYDEVICEREMOVED and pad is not None \
                        and event.instance_id == pad.get_instance_id():
                    # Nothing is sent from here on, so /joy stops and the car stops: no zeros, as joy_node does.
                    pad = None
                    print('\nGamepad lost: sending nothing, the car stops. Waiting for it to come back.')
            if pad is not None:
                axes, buttons = joy_state(pad)
                hat_y = pad.get_hat(0)[1] if pad.get_numhats() else 0
                stepped = step_max_speed(max_speed, hat_y, last_hat_y)
                if stepped != max_speed:
                    max_speed = stepped
                    print(f'\nMax speed {max_speed:.1f} m/s')
                last_hat_y = hat_y
                if args.show:
                    show(axes, buttons)
                packet = {'axes': limit_speed(reorder(axes, args.axes, 'axes'), max_speed),
                          'buttons': reorder(buttons, args.buttons, 'buttons')}
                try:
                    sock.sendto(json.dumps(packet).encode(), target)
                except OSError:
                    pass  # simulator not running yet: UDP has no one to tell, keep trying
            time.sleep(1.0 / RATE_HZ)
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
