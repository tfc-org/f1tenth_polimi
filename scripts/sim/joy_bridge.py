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

# The 8BitDo Ultimate 2C as macOS numbers it over Bluetooth, in the Jetson's order (listed in polimi_bringup's joy_shaper.yaml).
# Left out, as the Jetson does not have them: buttons 2 and 5 (L4, R4), 8 and 9 (LT and RT, already axes).
MACOS_AXES = [0, 1, 5, 2, 3, 4, 6, 7]
MACOS_BUTTONS = [0, 1, 3, 4, 6, 7, 10, 11, 12, 13, 14]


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
    macos = sys.platform == 'darwin'
    parser.add_argument('--axes', type=indices, default=MACOS_AXES if macos else [],
                        help="this pad's axis for each of the car's, e.g. 0,1,3,2; empty: as they come "
                             "(default: the 8BitDo Ultimate 2C's on macOS, as they come elsewhere)")
    parser.add_argument('--buttons', type=indices, default=MACOS_BUTTONS if macos else [],
                        help="this pad's button for each of the car's; empty and default: as for --axes")
    parser.add_argument('--show', action='store_true',
                        help='print moved axes and pressed buttons, before --axes / --buttons, to find the mapping')
    args = parser.parse_args()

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
                if args.show:
                    show(axes, buttons)
                packet = {'axes': reorder(axes, args.axes, 'axes'), 'buttons': reorder(buttons, args.buttons, 'buttons')}
                try:
                    sock.sendto(json.dumps(packet).encode(), target)
                except OSError:
                    pass  # simulator not running yet: UDP has no one to tell, keep trying
            time.sleep(1.0 / RATE_HZ)
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
