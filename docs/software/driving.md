# Driving

How to drive the car and the simulator by hand: the inputs, their priorities, and the gamepad controls. The car and the simulator run the same chain (the stack's common layer, `polimi_bringup`), so everything here holds on both unless a line says otherwise. Running the simulator itself: [Simulator](simulator.md).

## Inputs

Every command goes through the stack's mux ([`mux.yaml`](../../ros2_ws/config/car/mux.yaml)). Three inputs, highest priority first:

| Input | Topic | Priority | From |
|---|---|---|---|
| Gamepad | `/teleop` | 100 | `joy_shaper` then `joy_teleop` with the car's `joy_teleop.yaml`, on `/joy` ([Gamepad](#gamepad)) |
| Keyboard, Foxglove | `/teleop_key` | 90 | `teleop_bridge`, from `/cmd_vel` |
| Autonomy | `/drive` | 10 | the stack |

- An input wins while its messages arrive and drops 0.2 s after the last one.
- The gamepad beats the keyboard; both beat autonomy.
- On the car the keyboard has no source by default (keyboard teleop over the laptop link); in the simulator it is `make teleop` or the Foxglove panel ([Keyboard and Foxglove](#keyboard-and-foxglove)).

**Operating modes are planned, not built:** IDLE at start, then DRIVE, MAPPING and LAPS, changed with a button (`RASD_F1tenth`, FR-MOD). Until then nothing below depends on a mode.

## Gamepad

Game style, like most driving games. `joy_shaper` turns `/joy` into `joy_teleop`'s layout ([`joy_shaper.yaml`](../../ros2_ws/config/car/joy_shaper.yaml)); the car's `joy_teleop.yaml` is unchanged. On the car `/joy` comes from `joy_node`, through `joy_remap`; in the simulator `make joy` sends it from the host ([Drive (gamepad)](simulator.md#drive-gamepad)).

| Control | Does |
|---|---|
| **RT** (analog) | Forward, up to the speed limit (2.5 m/s at start). Pressed = drive enabled |
| **LT** (analog) | **With RT pressed: brake.** Half LT halves the speed, full LT is speed 0, and it never reverses. **With RT released: reverse**, up to 1.0 m/s (`max_reverse`). So full LT held while RT is let go starts to reverse |
| **Left stick** left / right | Steering: 0.05 deadzone, expo 0.6 (about 0.12 of the lock at a third of the stick instead of 0.26), up to the steering limit |
| Release both triggers | Speed 0: the drive enable is off and `joy_teleop` sends its `default` command |
| **RB** | **Emergency stop**, latched: speed 0 and steering 0 at the gamepad's priority 100, whatever the triggers do. The sim log prints `EMERGENCY STOP` |
| **LB** | Clears the emergency stop, on a new press with RB released: an LB already held does nothing. Release the triggers before driving again: a trigger held through the reset does nothing |
| **D-pad up / down** | Speed limit ±0.5 m/s per press, 0.5 to 5.0 m/s; the log prints `max speed 3.0 m/s` |
| **D-pad right / left** | Steering limit ±10% of full lock (0.34 rad) per press, 10% to 100% (start 100%); the log prints `max steer 80% of full lock` |
| Right stick, "-", "+", L4, R4 | Nothing |

- Live: `ros2 param set /joy_shaper max_speed 3.0` (also `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused). It lasts until the node restarts. For good: edit [`joy_shaper.yaml`](../../ros2_ws/config/car/joy_shaper.yaml), then `make jet-sync jet-start` for the car. Write speeds with a decimal point, `3.0`: a wrong value stops the launch and is named. The car's ceiling is 5.0 m/s (the scale in `joy_teleop.yaml` and `joy_shaper.yaml`; the VESC's `speed_max` allows about 5.04 m/s).
- A trigger drives only after it has once been seen released: SDL can report a trigger at half travel before its first event.
- **The emergency stop is the gamepad's, not the car's:** it holds speed 0 only while the pad keeps sending. Pad lost (or `make joy` stopped): the mux drops the gamepad after 0.2 s, and autonomy (`/drive`) could drive again. The car's latched e-stop is the mux lock of the safety step (`TDD_F1tenth` OI-09, plan step 3).
- While the pad is connected and no trigger or button is pressed, the pad sends speed 0 at priority 100: the car stays still and neither the keyboard nor autonomy can drive. **Hold a face button (A, B, X, Y)** to let autonomy drive: the car's indirect gate, `TDD_F1tenth` OI-09. LB, Start, Home and the stick presses do the same. Disconnect the pad (in the simulator: stop `make joy`) to drive with the keyboard.
- Pad lost (or `make joy` stopped): nothing is sent, `/joy` stops, the mux drops the input after 0.2 s and the car stops. Nothing repeats the last command.

### Button and axis numbers

Every gamepad numbers its controls in its own way, and Linux and macOS number the same one differently. `/joy` always has the same numbers, on the car and in the simulator: those the Jetson gives our 8BitDo Ultimate 2C on its dongle. Each pad has a file, found by the pad's ID when it connects, that says how to convert it.

```
car        gamepad ─> joy_node ─ /joy_raw ─> joy_remap ─ /joy ─> joy_shaper
simulator  gamepad ─> joy_bridge.py ─ UDP ─> joy_udp ─ /joy ─> joy_shaper
```

| File | Says | Reaches the car with |
|---|---|---|
| [`joy_shaper.yaml`](../../ros2_ws/config/car/joy_shaper.yaml) | The speed and steering limits and feel, and under `controls` the driving profile: which control does what, by name, e.g. `drive_forward: RT` | `make jet-sync jet-start` |
| [`ros2_ws/config/car/gamepads/`](../../ros2_ws/config/car/gamepads) | One file per pad: its ID and the numbers it sends on the Jetson | `make jet-sync jet-start` |
| `joy_teleop.yaml`: `f1tenth_stack`'s, or [ours](../../ros2_ws/config/car/f1tenth_stack/README.md) if it is there | The deadzone and rate of `joy_node`, and what `joy_teleop` sends for `joy_shaper`'s axes and enable button | Ours: `make jet-sync jet-start` |
| [`scripts/sim/gamepads/`](../../scripts/sim/gamepads) | The same for a pad on a Mac | Never |
| [`joy_reference.yaml`](../../ros2_ws/config/car/joy_reference.yaml) | What each number in `/joy` means. Not to be changed for a pad or a profile | `make jet-sync jet-start` |

- **Swap pads:** disconnect one, connect another. Nothing to restart. Release both triggers before driving: after a gap of 0.2 s in `/joy` each trigger must be seen released again.
- **Forward and brake stay on the triggers.** A stick rests at 0, which reads as a trigger half pressed: the car could drive with the stick centred. Nothing refuses it.
- **Only pads like ours:** analog triggers, and the D-pad as axes.

| Case | What happens |
|---|---|
| The pad has no file | Ignored: nothing on `/joy`, and the log gives its name and ID. **Its emergency stop does nothing**, and autonomy could drive, as with no pad |
| Its file says `none` for a control the profile uses | Ignored in the same way, and the log names the control |
| Two pads are connected | Neither is used: `joy_node` does not say which one it opened. Disconnect both, then connect one |
| The pad sends fewer axes or buttons than its file says | Nothing on `/joy`, and an error in the log (`make joy` stops) |
| A file has an unknown or missing control, a number twice, or the ID of another file; or the profile has a wrong name | The launch stops and names it, also for a pad that is not connected |
| `joy_remap` crashes | As a lost pad, and it starts again after 2 s |
| **Two pads with the same ID but different numbers** | **Wrong controls with no warning: RB may not stop the car.** Cheap pads can copy Xbox's ID |

**Checked (28 Dec 2026):** the 8BitDo Ultimate 2C on its 2.4 GHz dongle on the Jetson (`2dc8:310a`), and over Bluetooth on a Mac (`2dc8:301b`). On a Linux computer `make joy` uses the Jetson's files (not tested).

### Add a gamepad

Keep the motor driver disconnected until every control is checked.

1. **ID.** Connect it. On the Jetson (`make jet-ssh`), the log gives the ID: `cd ~/f1tenth && docker compose logs bringup | grep joy_remap | tail -1`. On a Mac, `make joy` prints it.
2. **Numbers.** On a Mac, `make joy JOY_ARGS=--show`. On the Jetson, press both triggers fully once, then paste the block below: it prints one line per press, e.g. `button 5` or `axis 2 -`, and changes nothing.
3. **File.** Copy one in `ros2_ws/config/car/gamepads/` (or `scripts/sim/gamepads/` for a Mac), and change `name`, `id` and the numbers. Every control must be there; `none` for one the pad does not have.
4. **Send it** to the car: `make jet-sync jet-start`.
5. **Check** each control, RB first: the log says `EMERGENCY STOP`.

```bash
cd ~/f1tenth
CODE='
import rclpy
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import Joy
rest, held = [], set()
def show(m):
    global rest, held
    rest = rest or list(m.axes)
    now = {"button %d" % i for i, b in enumerate(m.buttons) if b}
    now |= {"axis %d %s" % (i, "+" if a > r else "-") for i, (a, r) in enumerate(zip(m.axes, rest)) if abs(a - r) > 0.6}
    if now - held:
        print("  ".join(sorted(now - held)), flush=True)
    held = now
rclpy.init()
node = rclpy.create_node("joy_show")
node.create_subscription(Joy, "joy_raw", show, 10)
print("Press one control at a time. Ctrl+C quits.", flush=True)
try:
    rclpy.spin(node)
except (KeyboardInterrupt, ExternalShutdownException):
    pass
'
docker compose exec bringup bash -c 'source /etc/bashrc_polimi && exec python3 -u -c "$0"' "$CODE"
```

## Keyboard and Foxglove

Simulator only: `teleop_bridge` turns `/cmd_vel` into `/teleop_key`. Use the Foxglove **Teleop** panel on `/cmd_vel` (up / down as `linear-x`, left / right as `angular-z`, which is the steering angle in rad), or the keyboard in a second shell (`make teleop`, or):

```bash
docker compose exec arm bash \
  -c "source /etc/bashrc_polimi && ros2 run teleop_twist_keyboard teleop_twist_keyboard"
```

- While teleop messages arrive, they beat autonomy. The gamepad beats the keyboard.
- The mux input times out after 0.2 s: **hold** the key or the panel button. One key press does not keep driving until `k`, as it does with the gym alone.
- Let go: autonomy takes over again. With no autonomy the car stops 0.5 s later (VESC timeout).
- Keyboard: keys work only while that terminal has focus. No arrow keys (they send zeros).
- `i` forward · `,` reverse · `k` stop · `u` / `o` forward-left / forward-right. `q` / `z`: speed ±10% (starts at 0.5 m/s).
- Keyboard `angular.z` is 1.0, so `u` / `o` give full lock (clamped to 0.4189 rad).
- A command that is not a finite number (NaN, infinity) stops the car.
