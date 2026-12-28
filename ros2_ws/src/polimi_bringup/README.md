# polimi_bringup

How the stack starts, and the contract it is built against: the **car interface**. The stack talks to the car only through the topics and frames below. On the car, our `f1tenth_system` fork serves them ([`polimi_car`](https://github.com/tfc-org/f1tenth_system_polimi/blob/jazzy-polimi/polimi_car/README.md)); in the simulator, `polimi_sim` serves the same ones. The stack cannot tell which one it runs on. The design is in `TDD_F1tenth` (*Architecture*, *Interfaces*, DEC-03 to DEC-10), under `docs/software/PDF_Documentation/car/`.

## Start

```bash
ros2 launch polimi_bringup stack.launch.py hw:=sim [map:=demo_room] [any sim_car.launch.py argument]
```

`simcar` (from `docker/ros/bashrc_polimi`) is the shortcut, and `make sim` calls it.

| `hw` | Starts |
|---|---|
| `sim` | `common.launch.py` and `sim.launch.py`: `joy_udp` (below), and `polimi_sim`'s `sim_car.launch.py` with `teleop_topic:=teleop_key` and `config_dir` defaulting to `~/ws/config` (the car's measured files). Every other argument (`map`, `ideal`, `camera`, `debug_map_to_odom`, ...) passes through; `--show-args` lists only `hw`, so see `ros2 launch polimi_sim sim_car.launch.py --show-args`. Only in the `arm` and `x86` images; elsewhere it stops with `hw:=sim needs polimi_sim` |
| `car` | `common.launch.py` and `car.launch.py`: `polimi_car`'s `hardware.launch.py` with our car's values, which starts the SL450 (`/scan`, frame `laser`), the Gemini 335L (colour and IMU, depth off) and `joy_node`, whose topic becomes `/joy_raw`; `joy_remap`, from `/joy_raw` to `/joy`; then `base_link → laser` and `base_link → camera_link`, and a view-only `foxglove_bridge` for [`make jet-view`](../../../docs/software/docker.md#see-the-car-make-jet-view). It reads `config_dir` (default `~/ws/config`): only [`car/`](../../config/car): the two mounts, `lidar.yaml` (address, rate, `front_deg`), the camera's settings in [`camera.yaml`](../../../docs/hardware/electronics/camera_gemini_335l.md#settings), and one file per gamepad in `gamepads/`. A missing file, an unknown camera setting, a wrong mount or LiDAR value or a wrong gamepad file stops it with its name. A node that crashes starts again alone after 2 s, except the two Orbbec drivers. **Not yet:** the VESC, so no `/odom` and no motor. On the car it runs in [its own container](../../../docs/software/docker.md#car-bringup-jet) |

`hw` has no default: the hardware is always said out loud. The logic (SLAM, localization, line detection, control) joins `stack.launch.py` as it is written.

## The car interface

Only `/ackermann_cmd` goes from the stack to the hardware; every other row comes from the hardware.

| Topic / frame | Type | Car | Simulator |
|---|---|---|---|
| `/ackermann_cmd` | `AckermannDriveStamped` | `ackermann_to_vesc`, planned | `actuation_model` |
| `/teleop_key` | `AckermannDriveStamped` | none by default (keyboard teleop over the laptop link) | `teleop_bridge` (keyboard, Foxglove) |
| `/joy`, numbers in [`joy_reference.yaml`](config/joy_reference.yaml) | `Joy` | `joy_node`, then `joy_remap` | `joy_udp`, from `make joy` on the host (T-01) |
| `/scan`, frame `laser`; SL450: front at 180°, no echo is `0.0` | `LaserScan` | `orbbec_camera` LiDAR | `lidar_model` |
| `/odom` | `Odometry` | `vesc_to_odom`, planned | `odom_model` |
| TF `odom → base_link` | TF | `vesc_to_odom`, planned | `odom_model` |
| camera image, info | `Image`, `CameraInfo` | `orbbec_camera` | `camera_model` |
| IMU | `Imu` | `orbbec_camera` | `imu_model`, planned |
| TF `base_link → laser`, `camera_link` | static TF | `car.launch.py`, from `config/car/*.yaml` | `polimi_sim`, from the same files |

`/drive` (`AckermannDriveStamped`) is inside the stack, not part of the interface: any controller writes it, and it enters the mux at priority 10. The simulator's own topics (`/sim/*`, `ego_racecar/*`, the `sim_world` frame) are for debugging and scoring; the stack never reads them.

## The common layer

`common.launch.py` starts what runs unchanged on the car and in the simulator (DEC-03): `ackermann_mux` with [`config/mux.yaml`](config/mux.yaml), and the joystick chain from `/joy`:

```
/joy ─> joy_shaper ─ /joy_shaped ─> joy_teleop ─ /teleop ─> ackermann_mux
```

| Node | Does | Config |
|---|---|---|
| `joy_shaper` | Game-style driving: **RT** forward up to `max_speed` (2.5 m/s at start), **LT** brake and reverse up to `max_reverse` (1.0 m/s), **left stick** steering (deadzone 0.05, expo 0.6) up to `max_steer` of full lock (100% at start). A pressed trigger sets `joy_teleop`'s enable button (6); both released: speed 0. **RB** latches an emergency stop (every driving axis and button cleared, so `joy_teleop` sends speed 0), **Start** clears it. **D-pad** up / down ±0.5 m/s, right / left ±10% of lock. `controls` in its file gives each action its control, by name. After 0.2 s without `/joy` each trigger must be seen released again. Raw `/joy` stays as it is for anything else that reads it | [`config/joy_shaper.yaml`](config/joy_shaper.yaml); live: `ros2 param set /joy_shaper max_speed 3.0`, `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused |
| `joy_teleop` | The car's: enable button 6, `/joy_shaped` to `/teleop` (axis 1 × 5.0 m/s, axis 2 × 0.34 rad) | `f1tenth_stack/config/joy_teleop.yaml`, unchanged; a test checks `joy_shaper`'s axes, scale and enable button against it |

The shaping is input logic, not driving logic: it lives here so the car and the simulator drive the same. `/joy` has the numbers of `joy_reference.yaml` for every pad: `joy_remap` on the car and `make joy` on the host convert each pad's own, with `polimi_bringup/gamepads.py` ([Driving](../../../docs/software/driving.md#button-and-axis-numbers)). The RB stop is the gamepad's: it holds only while `/joy` flows; the car's e-stop is the mux lock of the safety step (OI-09).

| Input | Topic | Priority | Timeout |
|---|---|---|---|
| `joystick` | `/teleop` | 100 | 0.2 s |
| `keyboard` | `/teleop_key` | 90 | 0.2 s |
| `navigation` | `/drive` | 10 | 0.2 s |

The mux publishes `/ackermann_cmd`. Hold teleop to drive: it wins while it sends, and the input drops 0.2 s after the last message. `joystick` and `navigation` keep `f1tenth_stack`'s values; `keyboard` is ours, below the gamepad so the gamepad always takes over.

## The gamepad in the simulator

Docker Desktop on macOS cannot pass a gamepad into the container, so `sim.launch.py` replaces the car's `joy_node` and `joy_remap` with `joy_udp`: it publishes one `/joy` per UDP datagram from `scripts/sim/joy_bridge.py` on the host (`make joy`), on port `JOY_PORT` (default 8770). From `/joy` on it is the common layer above, as on the car.

- No datagram, no `/joy`: when the host stops sending, `joy_teleop` stops and the mux drops the gamepad after 0.2 s. `joy_udp` never repeats the last one.
- A datagram that `polimi_bringup/joy_packet.py` rejects (not JSON, axes outside [-1, 1], buttons not 0 / 1, more than 64 entries) is dropped with a warning. Float rounding past full travel (within 1e-6) is clamped to ±1, not dropped: a value further out is a sender bug, and clamping it would turn the bug into full throttle.
- The car's `joy_teleop.yaml` sends speed 0 on `/teleop` whenever no button is held: with the pad connected, autonomy drives only while a face button is held (any button but the enable 6, which `joy_shaper` drives from the triggers), and the keyboard not at all. How to drive and map the buttons: [Driving](../../../docs/software/driving.md). The e-stop and deadman locks and the AEB input (OI-09) join `mux.yaml` and this layer with the safety step (`TDD_F1tenth` plan step 3).

## Tests

The launch files' choices are plain data in `polimi_bringup/selection.py`, so the tests run without ROS:

```bash
cd ros2_ws/src/polimi_bringup && python3 -m pytest test -q
```

Style and types: `make lint`, from the repo root ([Docker](../../../docs/software/docker.md#check-the-python-code-make-lint)).
