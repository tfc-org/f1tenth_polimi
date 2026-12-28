# Driving

How to drive the car and the simulator by hand: the inputs, their priorities, and the gamepad controls. The car and the simulator run the same chain (the stack's common layer, `polimi_bringup`), so everything here holds on both unless a line says otherwise. Running the simulator itself: [Simulator](simulator.md).

## Inputs

Every command goes through the stack's mux (`polimi_bringup/config/mux.yaml`). Three inputs, highest priority first:

| Input | Topic | Priority | From |
|---|---|---|---|
| Gamepad | `/teleop` | 100 | `joy_shaper` then `joy_teleop` with the car's `joy_teleop.yaml`, on `/joy` ([Gamepad](#gamepad)) |
| Keyboard, Foxglove | `/teleop_key` | 90 | `teleop_bridge`, from `/cmd_vel` |
| Autonomy | `/drive` | 10 | the stack |

- An input wins while its messages arrive and drops 0.2 s after the last one.
- The gamepad beats the keyboard; both beat autonomy.
- On the car the keyboard has no source by default (keyboard teleop over the laptop link); in the simulator it is `make teleop` or the Foxglove panel ([Keyboard and Foxglove](#keyboard-and-foxglove)).

**Operating modes are planned, not built:** IDLE at start, then DRIVE, MAPPING and SELF-DRIVE, changed with a button (`RASD_F1tenth`, FR-MOD). Until then nothing below depends on a mode.

## Gamepad

Game style, like most driving games. `joy_shaper` turns `/joy` into `joy_teleop`'s layout ([`joy_shaper.yaml`](../../ros2_ws/src/polimi_bringup/config/joy_shaper.yaml)); the car's `joy_teleop.yaml` is unchanged. On the car `joy_node` publishes `/joy`; in the simulator `make joy` sends it from the host ([Drive (gamepad)](simulator.md#drive-gamepad)).

| Control | Does |
|---|---|
| **RT** (analog) | Forward, up to the speed limit (2.5 m/s at start). Pressed = drive enabled |
| **LT** (analog) | Brake, then reverse, up to 1.0 m/s backwards (`max_reverse`). Both triggers: they subtract |
| **Left stick** left / right | Steering: 0.05 deadzone, expo 0.6 (about 0.12 of the lock at a third of the stick instead of 0.26), up to the steering limit |
| Release both triggers | Speed 0: the drive enable is off and `joy_teleop` sends its `default` command |
| **RB** | **Emergency stop**, latched: speed 0 and steering 0 at the gamepad's priority 100, whatever the triggers do. The sim log prints `EMERGENCY STOP` |
| **Start** ("+") | Clears the emergency stop. Release the triggers before driving again: a trigger held through the reset does nothing |
| **D-pad up / down** | Speed limit ±0.5 m/s per press, 0.5 to 5.0 m/s; the log prints `max speed 3.0 m/s` |
| **D-pad right / left** | Steering limit ±10% of full lock (0.34 rad) per press, 10% to 100% (start 100%); the log prints `max steer 80% of full lock` |
| Right stick, "-", L4, R4 | Nothing |

- Live: `ros2 param set /joy_shaper max_speed 3.0` (also `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused). The car's ceiling is 5.0 m/s (`joy_teleop.yaml`; the VESC's `speed_max` allows about 5.04 m/s).
- A trigger drives only after it has once been seen released: SDL can report a trigger at half travel before its first event.
- **The emergency stop is the gamepad's, not the car's:** it holds speed 0 only while the pad keeps sending. Pad lost (or `make joy` stopped): the mux drops the gamepad after 0.2 s, and autonomy (`/drive`) could drive again. The car's latched e-stop is the mux lock of the safety step (`TDD_F1tenth` OI-09, plan step 3).
- While the pad is connected and no trigger or button is pressed, the pad sends speed 0 at priority 100: the car stays still and neither the keyboard nor autonomy can drive. **Hold a face button (A, B, X, Y)** to let autonomy drive: the car's indirect gate, `TDD_F1tenth` OI-09. LB, Start, Home and the stick presses do the same. Disconnect the pad (in the simulator: stop `make joy`) to drive with the keyboard.
- Pad lost (or `make joy` stopped): nothing is sent, `/joy` stops, the mux drops the input after 0.2 s and the car stops. Nothing repeats the last command.

### Button and axis numbers

The reference is how the Jetson numbers our pad, an 8BitDo Ultimate 2C. [`joy_shaper.yaml`](../../ros2_ws/src/polimi_bringup/config/joy_shaper.yaml) lists every axis and button, and is the only place that does. `/joy` always uses those numbers, on the car and in the simulator.

| Mapping | Says | Where |
|---|---|---|
| Driving profile | Which control does what, e.g. forward on RT. Change it here, and it changes on the car and in the simulator | `joy_shaper.yaml` |
| Pad numbering | How the Mac's numbers become the Jetson's: macOS numbers the same pad differently | `MACOS_AXES` and `MACOS_BUTTONS` in [`joy_bridge.py`](../../scripts/sim/joy_bridge.py) (`make joy`). The car needs none |

- **Forward and brake stay on the triggers.** A stick rests at 0, which reads as a trigger half pressed: the car could drive with the stick centred. Nothing refuses it.
- **The car gets a changed profile only with a new image:** [`make jet-build`, `jet-push`, `jet-deploy`](jetson.md).
- **Checked connections (28 Dec 2026):** the 2.4 GHz dongle on the Jetson, Bluetooth on the Mac. The other way round may give other numbers: check them first.
- **Another pad on the Mac, or the dongle:** see its numbers with `make joy JOY_ARGS="--show --axes= --buttons="`, then give its order in `local.mk`, e.g. `JOY_ARGS ?= --axes 0,1,5,2,3,4,6,7 --buttons 0,1,3,4,6,7,10,11`: slot *i* takes the pad's axis or button at position *i*. `--show` prints the pad's own numbers, before the conversion.
- **On a Linux computer** `make joy` converts nothing: the numbers should be the Jetson's already (not tested).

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
