# /// script
# requires-python = ">=3.11"
# dependencies = ["pygame-ce>=2.5", "pyyaml>=6"]
# ///
# Runs on the host (make joy): Docker Desktop on macOS can't pass a gamepad into the container, so this reads it here
# and sends it to joy_udp in the simulator, which publishes /joy. It makes the /joy the car has:
# joy_node's values, in the numbers of joy_reference.yaml, from the pad's own file.
from __future__ import annotations

import argparse
import json
import os
import pathlib
import socket
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ros2_ws' / 'src' / 'polimi_bringup'))
import yaml

from polimi_bringup.car_config import joy_teleop_file
from polimi_bringup.gamepads import convert, load_controls, load_gamepads, load_reference, pick

CONFIG = ROOT / 'ros2_ws' / 'src' / 'polimi_bringup' / 'config'
# macOS numbers a pad in its own way. On Linux the numbers should be the Jetson's, so its files are used.
GAMEPADS = ROOT / ('scripts/sim/gamepads' if sys.platform == 'darwin' else 'ros2_ws/config/car/gamepads')
JOY_TELEOP = ROOT / 'ros2_ws' / 'src' / 'f1tenth_system' / 'f1tenth_stack' / 'config' / 'joy_teleop.yaml'


def joy_node_values(config_dir: pathlib.Path) -> tuple[float, float]:
    """joy_node's deadzone and rate on the car, or its own defaults. The rate matters: a held stick must keep sending."""
    path = joy_teleop_file(str(config_dir), str(JOY_TELEOP), str(CONFIG / 'joy_shaper.yaml'))
    values = yaml.safe_load(pathlib.Path(path).read_text())['joy']['ros__parameters']
    return float(values.get('deadzone', 0.05)), float(values.get('autorepeat_rate') or 20.0)


def gamepad_id(guid: str) -> str:
    """vendor:product, as in the pad files, from SDL's GUID: 16-bit little-endian numbers, bytes 4-5 and 8-9."""
    raw = bytes.fromhex(guid)
    return f'{int.from_bytes(raw[4:6], "little"):04x}:{int.from_bytes(raw[8:10], "little"):04x}'


def ros_axis(value: float, deadzone: float) -> float:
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


def joy_state(pad, deadzone: float) -> tuple[list[float], list[int]]:
    axes = [ros_axis(pad.get_axis(i), deadzone) for i in range(pad.get_numaxes())]
    for hat in range(pad.get_numhats()):
        axes += hat_axes(*pad.get_hat(hat))
    return axes, [int(pad.get_button(i)) for i in range(pad.get_numbuttons())]


def show(axes: list[float], buttons: list[int]) -> None:
    moved = ' '.join(f'{i}:{a:+.2f}' for i, a in enumerate(axes) if a)
    pressed = ' '.join(str(i) for i, b in enumerate(buttons) if b)
    print(f'\r\033[Kaxes {moved or "-"} | buttons {pressed or "-"}', end='', flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description='Gamepad on this computer to /joy in the simulator.')
    parser.add_argument('--port', type=int, default=int(os.environ.get('JOY_PORT', '8770')),
                        help='UDP port of joy_udp, published by docker-compose (default: JOY_PORT or 8770)')
    parser.add_argument('--show', action='store_true',
                        help="print moved axes and pressed buttons in the pad's own numbers, to write its file")
    args = parser.parse_args()
    try:
        reference = load_reference(CONFIG / 'joy_reference.yaml')
        used = set(load_controls(CONFIG / 'joy_shaper.yaml').values())
        gamepads = load_gamepads(GAMEPADS, reference)
        deadzone, rate = joy_node_values(ROOT / 'ros2_ws' / 'config')
    except RuntimeError as ex:
        sys.exit(str(ex))

    # Keep reading while Foxglove or the browser has the focus, not this terminal.
    os.environ['SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS'] = '1'
    # macOS: SDL's Game Controller backend claims the pad but never reports it to a terminal program; IOKit does.
    os.environ['SDL_JOYSTICK_MFI'] = '0'
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    import pygame

    pygame.init()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    target = ('127.0.0.1', args.port)
    pad = known = None
    print(f'Waiting for a gamepad; sending to joy_udp on udp://{target[0]}:{target[1]}. Ctrl-C quits.')
    try:
        while True:
            if any(event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED) for event in pygame.event.get()):
                # No gamepad, or one that is not used: nothing is sent, so /joy stops and the car stops. No zeros, as joy_node does.
                connected = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
                known, text = pick([(gamepad_id(p.get_guid()), p.get_name()) for p in connected], gamepads, used)
                pad = connected[0] if len(connected) == 1 else None
                print(f'\n{text}')
                if pad:
                    print(f'id {gamepad_id(pad.get_guid())}, {pad.get_numaxes()} axes, {pad.get_numhats()} hats, '
                          f'{pad.get_numbuttons()} buttons')
            if pad is not None:
                axes, buttons = joy_state(pad, deadzone)
                if args.show:
                    show(axes, buttons)
                if known:
                    try:
                        axes, buttons = convert(known, reference, axes, buttons)
                    except ValueError as ex:
                        sys.exit(f'\n{ex}: correct its file in {GAMEPADS}')
                    try:
                        sock.sendto(json.dumps({'axes': axes, 'buttons': buttons}).encode(), target)
                    except OSError:
                        pass  # simulator not running yet: UDP has no one to tell, keep trying
            time.sleep(1.0 / rate)
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
