# polimi_joy

From the gamepad to driving commands. [`polimi_bringup`](../polimi_bringup/README.md) starts both nodes; this package knows nothing about it.

```
car        joy_node ─ /joy_raw ─> joy_remap ─ /joy ─> joy_shaper ─ /manual/joy/drive ─> ackermann_mux
simulator                          joy_udp ─ /joy ─> joy_shaper ─ /manual/joy/drive ─> ackermann_mux
RB stop on, both                                     joy_shaper ─ /emergency/joy/stop ─> ackermann_mux
```

| Node | Does | Config |
|---|---|---|
| `joy_shaper` | Game-style driving: **RT** forward up to `max_speed` (2.5 m/s at start), **LT** brakes RT's speed down to 0, and with RT released reverses up to `max_reverse` (1.0 m/s), **left stick** steering (deadzone 0.05, expo 0.6) up to `max_steer` of full lock (0.34 rad; 100% at start). Both triggers released: speed 0. **RB** latches an emergency stop until a new press of **LB**: speed 0 on `/emergency/joy/stop`, above every other input, with the steering of the last `/ackermann_cmd`. It is sent four times in the `emergency` timeout of `mux.yaml`, also without `/joy`, and never while the stop is off. No other button changes what it sends. **D-pad** up / down ±0.5 m/s, right / left ±10% of lock. `controls` in its file gives each action its control, by name. One `/manual/joy/drive` for each `/joy`, and none without. After the mux's `joystick` timeout (0.2 s) without `/joy` each trigger must be seen released again. Raw `/joy` stays as it is for anything else that reads it | [`car/joy_shaper.yaml`](../../config/car/joy_shaper.yaml); live: `ros2 param set /joy_shaper max_speed 3.0`, `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused |
| `joy_remap` (car only) | Finds the connected pad's file by its ID and gives `/joy` the same numbers for every pad. One `/joy` for each `/joy_raw`. A pad without a file, or two pads: nothing on `/joy`, and the log says why | [`car/gamepads/`](../../config/car/gamepads), [`car/joy_reference.yaml`](../../config/car/joy_reference.yaml) |

The shaping is input logic, not driving logic: it is the same package on both sides, so the car and the simulator drive the same. `/joy` has the numbers of `joy_reference.yaml` for every pad: `joy_remap` on the car and `make joy` on the host convert each pad's own, with `gamepads.py` ([Driving](../../../docs/software/driving.md#button-and-axis-numbers)). If `joy_shaper` crashes during a stop, it starts again without it: the mode node will cover that (`TDD_F1tenth` DEC-22).

How to drive, what happens when the gamepad is lost, and how to add one: [Driving](../../../docs/software/driving.md#gamepad).

## Files

| File | Holds | Needs ROS |
|---|---|---|
| `joy_shaper.py`, `joy_remap.py` | The nodes: topics and parameters | Yes |
| `joy_shaping.py` | From axes and buttons to a speed and a steering angle, the RB stop, the D-pad limits | No |
| `gamepads.py` | The gamepads' files, and the conversion between their numbers | No |
| `config.py` | Reads and checks the joystick's files in `config_dir`, and the timeouts and priorities of the emergency stop and the gamepad in `mux.yaml`. A wrong one stops the launch and is named. `make joy` and `polimi_bringup` read through it too | No |

The configs are in `ros2_ws/config/car/`, none in this package: a change needs no new image.

## Tests

```bash
cd ros2_ws/src/polimi_joy && python3 -m pytest test -q
```

They run without ROS. The stop through the real node and mux, with the gamepad gone: `test_emergency_stop.py` in [`polimi_sim_bringup`](../polimi_sim_bringup/README.md#tests), which runs in the container. Every test of the repo: `make test`; style and types: `make lint` ([Docker](../../../docs/software/docker.md#run-the-tests-make-test)).
