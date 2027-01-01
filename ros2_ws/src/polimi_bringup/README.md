# polimi_bringup

How the stack starts, and the contract it is built against: the **car interface**. The stack talks to the car only through the topics and frames below. On the car, our `f1tenth_system` fork serves them ([`polimi_car`](https://github.com/tfc-org/f1tenth_system_polimi/blob/jazzy-polimi/polimi_car/README.md)); in the simulator, `polimi_sim` serves the same ones. The stack cannot tell which one it runs on. The design is in `TDD_F1tenth` (*Architecture*, *Interfaces*, DEC-03 to DEC-10), under `docs/software/PDF_Documentation/car/`.

## Start

Two launch files start the same driving stack, `common.launch.py`, each on its own hardware:

| Side | Launch file | Starts |
|---|---|---|
| Car | `ros2 launch polimi_bringup car.launch.py` | `common.launch.py`, and the car's hardware (below) |
| Simulator | `ros2 launch polimi_sim_bringup sim.launch.py` ([README](../polimi_sim_bringup/README.md)), or `simcar` | `common.launch.py`, and the simulated hardware |

**Every driving node (SLAM, localization, line detection, control, safety) goes into `common.launch.py`**, never into one side. A test fails if one side starts a node that is not on its list of hardware.

`car.launch.py` starts:

- `polimi_car`'s `hardware.launch.py` with our car's values: the SL450 (`/scan`, frame `laser`), the Gemini 335L (colour and IMU, depth off) and `joy_node`, whose topic becomes `/joy_raw`.
- `joy_remap`, from `/joy_raw` to `/joy`.
- `base_link → laser` and `base_link → camera_link`.
- A view-only `foxglove_bridge` for [`make jet-view`](../../../docs/software/docker.md#see-the-car-make-jet-view).

It reads `config_dir` (default `~/ws/config`), only [`car/`](../../config/car): the two mounts, `lidar.yaml` (address, rate, `front_deg`), the camera's settings in [`camera.yaml`](../../../docs/hardware/electronics/camera_gemini_335l.md#settings), the gamepad's settings (`joy_node.yaml`, `joy_shaper.yaml`, `joy_reference.yaml`, one file per gamepad in `gamepads/`), and the mux's `mux.yaml`. A missing file, an unknown camera setting, or a wrong mount, LiDAR, gamepad or mux value stops it with its name. **This package holds no configs** (a test checks): in the package they would be built into the car's image, and every edit would take a new one. A node that crashes starts again alone after 2 s, except the two Orbbec drivers. **Not yet:** the VESC, so no `/odom` and no motor. On the car it runs in [its own container](../../../docs/software/docker.md#car-bringup-jet).

## The car interface

Only `/ackermann_cmd` goes from the stack to the hardware; every other row comes from the hardware.

| Topic / frame | Type | Car | Simulator |
|---|---|---|---|
| `/ackermann_cmd` | `AckermannDriveStamped` | `ackermann_to_vesc`, planned | `actuation_model` |
| `/manual/key/drive` | `AckermannDriveStamped` | none by default (keyboard teleop over the laptop link) | `teleop_bridge` (keyboard, Foxglove) |
| `/joy`, numbers in [`joy_reference.yaml`](../../config/car/joy_reference.yaml) | `Joy` | `joy_node`, then `joy_remap` | `joy_udp`, from `make joy` on the host |
| `/scan`, frame `laser`; SL450: front at 180°, no echo is `0.0` | `LaserScan` | `orbbec_camera` LiDAR | `lidar_model` |
| `/odom` | `Odometry` | `vesc_to_odom`, planned | `odom_model` |
| `/sensors/core`, for the battery voltage | `vesc_msgs/VescStateStamped` | `vesc_driver`, planned | `battery_model`, planned |
| TF `odom → base_link` | TF | `vesc_to_odom`, planned | `odom_model` |
| `/camera/color/image_raw` | `Image` | `orbbec_camera` | `camera_model` |
| `/camera/color/camera_info` | `CameraInfo` | `orbbec_camera` | `camera_model` |
| `/camera/gyro_accel/sample`, frame `camera_accel_gyro_optical_frame` | `Imu` | `orbbec_camera` | `imu_model`, planned |
| TF `base_link → laser` | static TF | `car.launch.py`, from `config/car/laser_mount.yaml` | `polimi_sim`, from the same file |
| TF `base_link → camera_link` | static TF | `car.launch.py`, from `config/car/camera_mount.yaml` | `polimi_sim`, from the same file |

`/auto/drive` (`AckermannDriveStamped`) is inside the stack, not part of the interface: any controller writes it, and it enters the mux at the lowest priority. F1TENTH code usually publishes `/drive`: such a node needs `remappings=[('drive', 'auto/drive')]` in its launch file (`'/drive'` if it writes the name with a slash), or the car does not move. The simulator's own topics (`/sim/*`, `ego_racecar/*`, the `sim_world` frame) are for debugging and scoring; the stack never reads them.

## The common layer

`common.launch.py` starts what runs unchanged on the car and in the simulator (DEC-03): `ackermann_mux` with [`car/mux.yaml`](../../config/car/mux.yaml), and `joy_shaper`, which turns the gamepad into driving commands:

```
/joy ─> joy_shaper ─ /manual/joy/drive ─> ackermann_mux
```

| Node | Does | Config |
|---|---|---|
| `joy_shaper` | Game-style driving: **RT** forward up to `max_speed` (2.5 m/s at start), **LT** brakes RT's speed down to 0, and with RT released reverses up to `max_reverse` (1.0 m/s), **left stick** steering (deadzone 0.05, expo 0.6) up to `max_steer` of full lock (0.34 rad; 100% at start). Both triggers released: speed 0. **RB** latches an emergency stop: speed 0 until a new press of **LB** clears it. No other button changes what it sends. **D-pad** up / down ±0.5 m/s, right / left ±10% of lock. `controls` in its file gives each action its control, by name. One `/manual/joy/drive` for each `/joy`, and none without. After the mux's `joystick` timeout (0.2 s) without `/joy` each trigger must be seen released again. Raw `/joy` stays as it is for anything else that reads it | [`car/joy_shaper.yaml`](../../config/car/joy_shaper.yaml); live: `ros2 param set /joy_shaper max_speed 3.0`, `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused |

The shaping is input logic, not driving logic: it lives here so the car and the simulator drive the same. `/joy` has the numbers of `joy_reference.yaml` for every pad: `joy_remap` on the car and `make joy` on the host convert each pad's own, with `polimi_bringup/gamepads.py` ([Driving](../../../docs/software/driving.md#button-and-axis-numbers)). The RB stop is the gamepad's: it holds only while `/joy` flows; the stop that holds without it, `/emergency/joy/stop`, is planned (`TDD_F1tenth` DEC-22).

| Input, highest priority first | Topic | Timeout |
|---|---|---|
| `joystick` | `/manual/joy/drive` | 0.2 s |
| `keyboard` | `/manual/key/drive` | 0.2 s |
| `navigation` | `/auto/drive` | 0.2 s |

The priorities are in [Driving](../../../docs/software/driving.md#inputs).

The mux publishes `/ackermann_cmd`. The launch stops if the gamepad does not have the highest priority, if a timeout is 0: for the mux that means none, and a lost gamepad would keep control; or if `joy_node`'s rate is too slow for the `joystick` timeout. `joy_shaper` takes that timeout from `mux.yaml` too. Hold teleop to drive: it wins while it sends, and the input drops 0.2 s after the last message. `joystick` and `navigation` keep `f1tenth_stack`'s values; `keyboard` is ours, below the gamepad so the gamepad always takes over.

With a gamepad connected neither the keyboard nor autonomy can drive: [Driving](../../../docs/software/driving.md#gamepad), also for the buttons. The emergency stops and `/system/drive` above the gamepad, the AEB input, `/auto/joy_lost/stop` and `/auto/lock` (`TDD_F1tenth` DEC-22, DEC-28, DEC-29) join `mux.yaml` and this layer with the safety step (`TDD_F1tenth` plan step 3). `/auto/safety/drive` and `/auto/safety/lock` (DEC-25) join in step 7a, when the safety node starts to send them: a lock that nobody sends counts as closed, and autonomy would never move.

## Tests

The launch files' choices are plain data in `polimi_bringup/selection.py`, so the tests run without ROS:

```bash
cd ros2_ws/src/polimi_bringup && python3 -m pytest test -q
```

Every test of the repo: `make test`, from the repo root ([Docker](../../../docs/software/docker.md#run-the-tests-make-test)).

That the car and the simulator start the same stack, and that the simulator serves the table above, is tested in [`polimi_sim_bringup`](../polimi_sim_bringup/README.md#tests).

Style and types: `make lint`, from the repo root ([Docker](../../../docs/software/docker.md#check-the-python-code-make-lint)).
