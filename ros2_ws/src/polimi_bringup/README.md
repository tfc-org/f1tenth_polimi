# polimi_bringup

How the stack starts, and the contract it is built against: the **car interface**. The stack talks to the car only through the topics and frames below. On the car, `f1tenth_system`'s drivers and `orbbec_camera` serve them; in the simulator, `polimi_sim` serves the same ones. The stack cannot tell which one it runs on. The design is in `TDD_F1tenth` (*Architecture*, *Interfaces*, DEC-03 to DEC-10), under `docs/software/PDF_Documentation/car/`.

## Start

```bash
ros2 launch polimi_bringup stack.launch.py hw:=sim [map:=demo_room] [any sim_car.launch.py argument]
```

`simcar` (from `docker/ros/bashrc_polimi`) is the shortcut, and `make sim` calls it.

| `hw` | Starts |
|---|---|
| `sim` | `common.launch.py` and `sim.launch.py`: `joy_udp` (below), and `polimi_sim`'s `sim_car.launch.py` with `teleop_topic:=teleop_key` and `config_dir` defaulting to `~/ws/config` (the car's measured files). Every other argument (`map`, `ideal`, `camera`, `debug_map_to_odom`, ...) passes through; `--show-args` lists only `hw`, so see `ros2 launch polimi_sim sim_car.launch.py --show-args`. Only in the `arm` and `x86` images; elsewhere it stops with `hw:=sim needs polimi_sim` |
| `car` | Not yet: stops with `car.launch.py comes with car bringup (TDD_F1tenth plan step 7)`. Until then the car starts with `f1tenth_stack`'s `no_lidar_bringup_launch.py` ([Docker](../../../docs/software/docker.md)) |

`hw` has no default: the hardware is always said out loud. The logic (SLAM, localization, line detection, control) joins `stack.launch.py` as it is written.

## The car interface

Only `/ackermann_cmd` goes from the stack to the hardware; every other row comes from the hardware.

| Topic / frame | Type | Car | Simulator |
|---|---|---|---|
| `/ackermann_cmd` | `AckermannDriveStamped` | `ackermann_to_vesc` | `actuation_model` |
| `/teleop_key` | `AckermannDriveStamped` | none by default (keyboard teleop over the laptop link) | `teleop_bridge` (keyboard, Foxglove) |
| `/joy` | `Joy` | `joy_node` | `joy_udp`, from `make joy` on the host (T-01) |
| `/scan`, frame `laser` | `LaserScan` | `orbbec_camera` LiDAR | `lidar_model` |
| `/odom` | `Odometry` | `vesc_to_odom` | `odom_model` |
| TF `odom → base_link` | TF | `vesc_to_odom` | `odom_model` |
| camera image, info | `Image`, `CameraInfo` | `orbbec_camera` | `camera_model` |
| IMU | `Imu` | `orbbec_camera` | `imu_model`, deferred until OI-08 |
| TF `base_link → laser`, `camera_link` | static TF | `car.launch.py`, from `config/car/*.yaml` | `polimi_sim`, from the same files |

`/drive` (`AckermannDriveStamped`) is inside the stack, not part of the interface: any controller writes it, and it enters the mux at priority 10. The simulator's own topics (`/sim/*`, `ego_racecar/*`, the `sim_world` frame) are for debugging and scoring; the stack never reads them.

## The common layer

`common.launch.py` starts what runs unchanged on the car and in the simulator (DEC-03): `ackermann_mux` with [`config/mux.yaml`](config/mux.yaml), and the joystick chain from `/joy`:

```
/joy ─> joy_shaper ─ /joy_shaped ─> joy_teleop ─ /teleop ─> ackermann_mux
```

| Node | Does | Config |
|---|---|---|
| `joy_shaper` | Stick swap (`swap_sticks: true`): speed on the right stick, steering on the left. Speed limit: full stick = `max_speed` (2.5 m/s at start), **D-pad up / down** ±0.5 m/s per press, 0.5 to 5.0. Steering limit: full stick = `max_steer` of full lock (100% at start), **D-pad right / left** ±10% per press, 10% to 100%. Steering feel: deadzone 0.05, then expo 0.6 (gentle near the centre). Raw `/joy` stays as it is for anything else that reads it | [`config/joy_shaper.yaml`](config/joy_shaper.yaml); live: `ros2 param set /joy_shaper max_speed 3.0`, `max_steer`, `steer_deadzone`, `steer_expo`, `swap_sticks`; out-of-range values are refused |
| `joy_teleop` | The car's: deadman, `/joy_shaped` to `/teleop` (axis 1 × 5.0 m/s, axis 2 × 0.34 rad) | `f1tenth_stack/config/joy_teleop.yaml`, unchanged; a test checks `joy_shaper`'s axes and scale against it |

The shaping is input logic, not driving logic: it lives here so the car and the simulator drive the same. On the car it runs once the car starts through `stack.launch.py hw:=car` (car bringup, plan step 7); until then upstream's bringup starts its own `joy_teleop`, without shaping. `dpad_axis: 7` is where `joy_node` puts the D-pad after this pad's 6 axes: verify it on the Jetson.

| Input | Topic | Priority | Timeout |
|---|---|---|---|
| `joystick` | `/teleop` | 100 | 0.2 s |
| `keyboard` | `/teleop_key` | 90 | 0.2 s |
| `navigation` | `/drive` | 10 | 0.2 s |

The mux publishes `/ackermann_cmd`. Hold teleop to drive: it wins while it sends, and the input drops 0.2 s after the last message. `joystick` and `navigation` keep `f1tenth_stack`'s values; `keyboard` is ours, below the gamepad so the gamepad always takes over.

## The gamepad in the simulator

Docker Desktop on macOS cannot pass a gamepad into the container, so `sim.launch.py` replaces the car's `joy_node` with `joy_udp`: it publishes one `/joy` per UDP datagram from `scripts/sim/joy_bridge.py` on the host (`make joy`), on port `JOY_PORT` (default 8770). From `/joy` on it is the common layer above, as on the car.

- No datagram, no `/joy`: when the host stops sending, `joy_teleop` stops and the mux drops the gamepad after 0.2 s. `joy_udp` never repeats the last one.
- A datagram that `polimi_bringup/joy_packet.py` rejects (not JSON, axes outside [-1, 1], buttons not 0 / 1, more than 64 entries) is dropped with a warning. Float rounding past full travel (within 1e-6) is clamped to ±1, not dropped: a value further out is a sender bug, and clamping it would turn the bug into full throttle.
- The car's `joy_teleop.yaml` sends speed 0 on `/teleop` whenever no button is held: with the pad connected, autonomy drives only while a button other than the deadman is held (button 8 in the file's intent), and the keyboard not at all. How to drive and map the buttons: [Drive (gamepad)](../../../docs/software/simulator.md#drive-gamepad). The e-stop and deadman locks and the AEB input (OI-09) join `mux.yaml` and this layer with the safety step (`TDD_F1tenth` plan step 3).

## Tests

The launch files' choices are plain data in `polimi_bringup/selection.py`, so the tests run without ROS:

```bash
cd ros2_ws/src/polimi_bringup && python3 -m pytest test -q
```
