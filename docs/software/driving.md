# Driving

How to drive the car and the simulator by hand: the inputs, their priorities, and the gamepad controls. The car and the simulator run the same chain (the stack's common layer, `polimi_bringup`), so everything here holds on both unless a line says otherwise. Running the simulator itself: [Simulator](simulator.md).

## Inputs

Every command goes through the stack's mux ([`mux.yaml`](../../ros2_ws/config/car/mux.yaml)). Four inputs, highest priority first:

| Input | Topic | Priority | From |
|---|---|---|---|
| Emergency stop | `/emergency/joy/stop` | 200 | `joy_shaper`, from RB until LB: speed 0. Silent otherwise |
| Gamepad | `/manual/joy/drive` | 100 | `joy_shaper`, from `/joy` ([Gamepad](#gamepad)) |
| Keyboard, Foxglove | `/manual/key/drive` | 99 | `teleop_bridge`, from `/cmd_vel` |
| Autonomy | `/auto/drive` | 10 | the stack |

- An input wins while its messages arrive and drops 0.2 s after the last one.
- The emergency stop beats everything; the gamepad beats the keyboard; both beat autonomy.
- On the car the keyboard has no source by default (keyboard teleop over the laptop link); in the simulator it is `make teleop` or the Foxglove panel ([Keyboard and Foxglove](#keyboard-and-foxglove)).

**Operating modes are planned, not built:** eight of them, IDLE at start, then mapping, DRIVE and laps, changed with a button; mapping and laps wait for A before they start (`RASD_F1tenth` FR-MOD; the figure is in `TDD_F1tenth`, Operating modes). Until then nothing below depends on a mode.

**Before the laps (planned):** in DRIVE, put the car on the track, facing the way it should go: the laps go in the direction closest to where the car points when A is pressed. Then press "+" (LAPS_WAITING) and A; driving before A goes back to DRIVE. **Nothing checks where the car is:** from far away A is accepted too, and the car crosses the room by itself to reach the track.

**Automatic mapping (planned, V1b):** the first A starts the map, and **some seconds later the car drives off by itself** along the lines (MAPPING_AUTO). Keep the floor around it free. To map by joystick, just drive: that cancels the lines, and the map goes on (MAPPING). A stops the lines, and A again plans the rest.

**Saved maps (planned):** a new map is saved in `maps/saved/` as `map_yyyymmdd.rr` (date, and a revision from 01). The latest is loaded, unless `map_name` in `map_store.yaml` names one. To rename one, for example to `my_house`: `make jet-stop`, rename the folder on the Jetson, set `map_name` in `ros2_ws/config/car/map_store.yaml` on the laptop, `make jet-sync jet-start`. Renamed while the stack runs, the map would be saved again under the old name. **Continuing a map overwrites it under the same name:** copy the folder first to keep the old one. Without internet the Jetson can restart in 1970, so run `make jet-clock` before mapping; a map saved with a wrong date is not loaded as the latest.

**"Map not saved" (planned):** when a save fails, for example because the disk is full, Foxglove shows this error with the reason. After X, Y or "+" the mode goes from MAPPING_SAVING back to MAPPING: free some disk space, then press again. It also shows while you map, when one of the saves every 30 s fails: the map goes on. In IDLE (after "-", an emergency stop or a lost joystick) it is saved again every few seconds, and A does nothing until then. **Do not restart the stack or unplug the battery until the error is gone:** the map is only in memory.

**Choosing the pose (planned):** when several poses fit, for example in a symmetric room, Foxglove shows them. Click near the right one with **Pose estimate**, in the direction the car faces. **Never use that tool during the laps or the automatic lines:** it moves the pose at any time, and the car would drive from the wrong place.

## Gamepad

Game style, like most driving games. `joy_shaper`, in [`polimi_joy`](../../ros2_ws/src/polimi_joy/README.md), turns each `/joy` into one driving command on `/manual/joy/drive` ([`joy_shaper.yaml`](../../ros2_ws/config/car/joy_shaper.yaml)). On the car `/joy` comes from `joy_node`, through `joy_remap`; in the simulator `make joy` sends it from the host ([Drive (gamepad)](simulator.md#drive-gamepad)).

| Control | Does |
|---|---|
| **RT** (analog) | Forward, up to the speed limit (2.5 m/s at start) |
| **LT** (analog) | **With RT pressed: brake.** Half LT halves the speed, full LT is speed 0, and it never reverses. **With RT released: reverse**, up to 1.0 m/s (`max_reverse`). So full LT held while RT is let go starts to reverse |
| **Left stick** left / right | Steering: 0.05 deadzone, expo 0.6 (about 0.12 of the lock at a third of the stick instead of 0.26), up to the steering limit |
| Release both triggers | Speed 0; the stick still steers, so a car rolling or braking in a curve can stay in it |
| **RB** | **Emergency stop**, latched: speed 0 above every other input, whatever the triggers do, and whoever was driving. The wheels keep the last steering the car got, so a car braking in a curve stays in it; the stick does nothing until the stop is cleared. If the stick was let go first, the wheels are already straight. The sim log prints `EMERGENCY STOP` |
| **LB** | Clears the emergency stop, on a new press with RB released: an LB already held does nothing. The car obeys again 0.2 s later. Release the triggers before driving again: a trigger held through the reset does nothing |
| **D-pad up / down** | Speed limit ±0.5 m/s per press, 0.5 to 5.0 m/s; the log prints `max speed 3.0 m/s` |
| **D-pad right / left** | Steering limit ±10% of full lock (0.34 rad) per press, 10% to 100% (start 100%); the log prints `max steer 80% of full lock` |
| Any other button, right stick | Nothing |

- Live: `ros2 param set /joy_shaper max_speed 3.0` (also `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused). It lasts until the node restarts. For good: edit [`joy_shaper.yaml`](../../ros2_ws/config/car/joy_shaper.yaml), then `make jet-sync jet-start` for the car. Write speeds with a decimal point, `3.0`: a wrong value stops the launch and is named. The car's ceiling is 5.0 m/s (`top_speed_mps` in `joy_shaper.yaml`; the VESC's `speed_max` allows about 5.04 m/s).
- A trigger drives only after it has once been seen released: SDL can report a trigger at half travel before its first event. Released means a travel of at most `enable_threshold` (0.05). **A worn trigger that does not come back that far never drives:** raise `enable_threshold` in [`joy_shaper.yaml`](../../ros2_ws/config/car/joy_shaper.yaml) above where it rests, below 0.5.
- **The emergency stop also holds without the gamepad:** after RB, a lost pad (or `make joy` stopped) changes nothing, and neither the keyboard nor autonomy can move the car. Only LB clears it: connect the pad again, any pad with a file. Without one, restart the stack (`make jet-start`, or the simulator): that clears it too.
- **Without RB, a lost pad stops nobody else:** autonomy (`/auto/drive`) could drive again after 0.2 s. **And if `joy_shaper` crashes during a stop, the stop is gone** after 0.2 s, and it starts again without it. The mode node will hold the car then (`TDD_F1tenth` DEC-22, plan step 3). Two more stops are planned: a lost gamepad stops autonomy and sets IDLE, so the keyboard stops too (`/auto/joy_lost/stop`, DEC-29), and a low battery stops everybody (`/emergency/battery/stop`, DEC-28), which only a restart clears, not LB.
- **While the pad is connected, neither the keyboard nor autonomy can drive:** with no trigger pressed the pad sends speed 0 at priority 100, whatever button is held. That speed 0 is all that holds autonomy back until `/auto/lock` is built (`TDD_F1tenth` DEC-22). To drive with the keyboard or try a controller, disconnect the pad (in the simulator: stop `make joy`).
- Pad lost (or `make joy` stopped): nothing is sent, `/joy` stops, the mux drops the input after 0.2 s and the car stops. Nothing repeats the last command, except the emergency stop.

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
| [`joy_node.yaml`](../../ros2_ws/config/car/joy_node.yaml) | The sticks' deadzone and how often `/joy` comes, for `joy_node` and `make joy` | `make jet-sync jet-start` |
| [`scripts/sim/gamepads/`](../../scripts/sim/gamepads) | The same for a pad on a Mac | Never |
| [`joy_reference.yaml`](../../ros2_ws/config/car/joy_reference.yaml) | What each number in `/joy` means. Not to be changed for a pad or a profile | `make jet-sync jet-start` |

- **Swap pads:** disconnect one, connect another. Nothing to restart. Release both triggers before driving: after a gap in `/joy` longer than the `joystick` timeout in `mux.yaml` (0.2 s) each trigger must be seen released again.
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

Simulator only: `teleop_bridge` turns `/cmd_vel` into `/manual/key/drive`. Use the Foxglove **Teleop** panel on `/cmd_vel` (up / down as `linear-x`, left / right as `angular-z`, which is the steering angle in rad), or the keyboard in a second shell (`make teleop`, or):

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
