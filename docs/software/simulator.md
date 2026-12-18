# Simulator

How to run the simulator: f1tenth_gym (`dev-jax`, JAX on the CPU) and f1tenth_gym_ros for the physics, plus our `polimi_sim` model nodes, in the `arm` / `x86` containers. Both packages are in our fork `tfc-org/f1tenth_gym_polimi`, the submodule `ros2_ws/src/f1tenth_gym_ros`; what `polimi_sim` is and how its config overlay works is in its `README.md` there. How it is built (graph, models and their parameters, sim vs car, ideal mode, known limits) is in `TDD_Gym` (`docs/software/PDF_Documentation/sim/`).

## Run

One command, `simcar`, starts everything: the stack's common layer (the mux, from [`polimi_bringup`](../../ros2_ws/src/polimi_bringup/README.md)) and the simulator, as `stack.launch.py hw:=sim`. Build the workspace once before the first run.

```bash
docker compose up -d arm
docker compose exec arm bash -c "source /etc/bashrc_polimi && cb"        # first time, and after adding files
docker compose exec arm bash -c "source /etc/bashrc_polimi && simcar"    # map spielberg, laser sl450
```

Another map:

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && simcar levine"
```

Options go after the map:

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && simcar levine debug_map_to_odom:=truth"   # scan drawn on the map
docker compose exec arm bash -c "source /etc/bashrc_polimi && simcar levine ideal:=true"                   # no imperfections, see Ideal mode
```

- From the host, the same in one line each: `bash scripts/sim/start.real.sh`, `start.ideal.sh`, `start.teleop.sh`, `reset.sh`, `stop.sh` (see [scripts/sim](../../scripts/sim/README.md)), or `make sim`, `make sim MODE=truth` (scan on the map), `make sim MODE=ideal`, `make teleop`, `make reset`, `make stop`, `make shell` from the root `Makefile`. Per-checkout defaults go in `local.mk` (see `local.mk.example`).
- `simcar [map] [launch args]` is a shell function from `docker/ros/bashrc_polimi`. `map` is a file name in `maps/` (ours or the defaults, below). It runs `ros2 launch polimi_bringup stack.launch.py hw:=sim` with `config_dir:=~/ws/config`; the rest passes through to `polimi_sim`'s `sim_car.launch.py`.
- The car only moves when commanded (teleop or `/drive`).
- Stop: `Ctrl-C`.

## Configs

Each file comes from `ros2_ws/config/` (our car's measured files, bind-mounted: no rebuild) if it is there, otherwise from polimi_sim's labelled defaults in `ros2_ws/src/f1tenth_gym_ros/polimi_sim/config/defaults/` (stock f1tenth and datasheet values). The launch logs where each one came from, and warns for each file we don't have. Today `ros2_ws/config/` holds `car/laser_mount.yaml`, `car/body.yaml`, `car/camera_mount.yaml`, `lidar/sl450.yaml`, `camera/gemini_335l.yaml` and the generated `maps/demo_room.yaml`; everything else is a default. The files are chosen independently and merged at launch (see `TDD_Gym`).

| File | Holds | Chosen with |
|---|---|---|
| `maps/<map>.yaml` | `map_path`, start pose `sx`, `sy`, `stheta` | `simcar <map>` |
| `lidar/<lidar>.yaml` | The laser: rate, FOV, resolution, ranges, effects | `lidar:=<lidar>` (default `sl450`) |
| `car/laser_mount.yaml` | `base_link → laser`: `x 0.27, y 0.0, z 0.11, yaw 0.0, roll 0.0` **[MEASURE]**; the launch refuses a roll above 0.1 rad | – |
| `car/body.yaml` | Track width 0.281 m, servo clamp 0.3135 rad left and 0.2634 rad right **[MEASURE]** | – |
| `camera/<camera>.yaml` | The camera: profile (`720p30`), intrinsics, distortion; drawn on room worlds only | `camera:=<camera>` (default `gemini_335l`, `none` = off), `camera_profile:=` |
| `car/camera_mount.yaml` | `base_link → camera_link`: x, y, z, roll, pitch, yaw; a placeholder until the mount is chosen | – |
| `sim/gym.yaml` | Everything else the gym needs: topics, vehicle preset, opponents | – |
| `actuation_model.yaml`, `odom_model.yaml`, `teleop_bridge.yaml` | The other models | – |

- Maps: `spielberg` (default; Red Bull Ring, a closed track about 2.2 m wide), `levine` (a corridor loop, start at (-12, 0)), and the room world `demo_room` (below).
- Start poses `sx`, `sy`, `stheta` are the rear axle (`base_link` on the car).
- New map: a file with those four keys in `ros2_ws/config/maps/`. `map_path` is absolute, relative to the map file's folder when it starts with `./` or `../`, or else relative to f1tenth_gym_ros's share directory (bundled: `maps/levine`, `maps/levine_obs`, `maps/levine_blocked`, `maps/blank`, `maps/Spielberg`). Any other `gym_bridge` parameter put there overrides `sim/gym.yaml`.
- New laser: copy `lidar/sl450.yaml` into `ros2_ws/config/lidar/`, then `simcar spielberg lidar:=<name>`.
- To override a default, copy it to the same path under `ros2_ws/config/` and edit it.

## Parameters

Defaults and what each one means are in `TDD_Gym`. The model files resolve like the configs above. Edits apply on the next launch. Override a whole file with a launch argument:

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && simcar levine odom_params:=/path/my_odom.yaml"
```

## Ideal mode

`simcar <map> ideal:=true` (from the host: `make sim MODE=ideal MAP=<map>`): same nodes, topics and frames, imperfections off (overrides in `TDD_Gym`). Launch it and the normal run one after the other to see what each model changes.

## Change parameters while running

Useful to feel what one imperfection does: change it, watch the stack react, no relaunch.

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && ros2 param set /lidar_model noise_std 0.0"
docker compose exec arm bash -c "source /etc/bashrc_polimi && ros2 param set /actuation_model servo_delay 0.05"
```

Live: all `lidar_model` effects, all `actuation_model` and `teleop_bridge` values, the `odom_model` error values. Fixed at start: rates, scan geometry, `range_max`, topics, frames.

Ideal scan, to compare with the gym's (`/sim/scan_unused`, noise-free):

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && ros2 param set /lidar_model effects_enabled false"
```

- Car standing still: the two scans match, except a few beams (the gym rounds beam angles to a table, so a block can start one entry later).
- Car moving: they differ by the motion distortion. Set `blocks: 1` in the lidar file to remove it.

## Foxglove

### Connect

- Browser: https://app.foxglove.dev (free account) or the desktop app.
- **Open connection → Foxglove WebSocket →** `ws://localhost:8765`. Another port: `FOXGLOVE_PORT=8766 make sim` (the same port inside the container; see [docker.md](docker.md)).
- Ready-made layout: **Layouts → Import from file** → `ros2_ws/src/f1tenth_gym_ros/polimi_sim/config/foxglove/polimi_sim.json`: fixed frame `sim_world`, the gym's map on `/sim/map`, **Pose estimate** on `/sim/initialpose`. Upstream's `config/foxglove/gym_bridge_foxglove.json` still uses `map` and `/initialpose`, which the gym no longer listens to.
  It shows `/scan`, which needs `map → odom` to sit on the map (see Truth and estimate).

### Truth and estimate

There are two frame trees, and by default nothing connects them: `sim_world → ego_racecar/base_link` (where the car really is, the simulator's own frame) and `odom → base_link → laser` (where the car thinks it is). `map` belongs to the stack, as on the car: SLAM or localization provides `map → odom`. Until the stack has one, `debug_map_to_odom` fakes it, and also publishes `sim_world → map` as the identity so both trees show together.

- Display frame `sim_world` (our layout's): `ego_racecar/base_link` is the truth.
- `/scan` is in frame `laser`: it shows only when `laser` connects to the display frame. Display frame `odom` or `base_link`, or a `debug_map_to_odom` mode.
- `debug_map_to_odom:=truth` (from the host: `make sim MODE=truth`): scan on the map. Use it to look at the scan.
- `debug_map_to_odom:=static`: the scan and `base_link` rotate away from the map as the odometry drifts, about 8° per 90° corner. Use it to look at the drift.
- A wall hit pushes the car out of the wall and slides it along: the pose stays continuous, the velocity jumps, and `/odom` does not follow.

### Messages you will see

- `N Infinity invalid values detected`: harmless. Those are the beams with no return (`inf`, REP 117); Foxglove cannot colour them by distance. Set the scan's colour mode to flat to silence it.
- `Missing transform from frame <laser> to frame <...>`: the display frame is in the truth tree and nothing links `map` to `odom`. Launch with `debug_map_to_odom:=truth`, or set the display frame to `base_link`.

## Drive (teleop)

Teleop goes through the stack's mux (`polimi_bringup`'s `mux.yaml`), the same mux as on the car. Three inputs, highest priority first:

| Input | Topic | Priority | From |
|---|---|---|---|
| Gamepad | `/teleop` | 100 | `joy_shaper` then `joy_teleop` with the car's `joy_teleop.yaml` (common layer, as on the car), on `/joy` from `make joy` ([below](#drive-gamepad)) |
| Keyboard, Foxglove | `/teleop_key` | 90 | `teleop_bridge`, from `/cmd_vel` |
| Autonomy | `/drive` | 10 | the stack |

Use the Foxglove **Teleop** panel on `/cmd_vel` (up / down as `linear-x`, left / right as `angular-z`, which is the steering angle in rad), or the keyboard in a second shell (`make teleop`, or):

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

### Drive (gamepad)

Docker Desktop on macOS cannot pass a gamepad into the container, so `make joy` reads it on the host and sends it over UDP (`127.0.0.1:8770`, `JOY_PORT`) to `joy_udp` in the simulator, which publishes `/joy`. From `/joy` on it is the car's own chain, in the common layer: `joy_shaper` (speed limit, steering feel), `joy_teleop` with `f1tenth_stack/config/joy_teleop.yaml`, then the mux. On the car `joy_node` reads the pad directly and the rest is the same.

```bash
make sim          # terminal 1
make joy          # terminal 2, on the host: pair the pad first (Bluetooth or its USB dongle)
```

- `make joy` runs `scripts/sim/joy_bridge.py` with `uv` (it fetches `pygame-ce` the first time). It sends 20 times a second, like `joy_node`'s `autorepeat_rate`, in `joy_node`'s form: axes with the sign flipped (up and left positive), the 0.01 deadzone, each hat as two axes.

**Controls**, game style like most driving games, the same on the car (`joy_shaper`, common layer, [`joy_shaper.yaml`](../../ros2_ws/src/polimi_bringup/config/joy_shaper.yaml)):

| Control | Does |
|---|---|
| **RT** (analog) | Forward, up to the speed limit (2.5 m/s at start). Pressed = drive enabled |
| **LT** (analog) | Brake, then reverse, up to 1.0 m/s backwards (`max_reverse`). Both triggers: they subtract |
| **Left stick** left / right | Steering: 0.05 deadzone, expo 0.6 (about 0.12 of the lock at a third of the stick instead of 0.26), up to the steering limit |
| Release both triggers | Speed 0: the drive enable is off and `joy_teleop` sends its `default` command |
| **RB** | **Emergency stop**, latched: speed 0 and steering 0 at the gamepad's priority 100, whatever the triggers do. The sim log prints `EMERGENCY STOP` |
| **Start** (menu) | Clears the emergency stop. Release the triggers before driving again: a trigger held through the reset does nothing |
| **D-pad up / down** | Speed limit ±0.5 m/s per press, 0.5 to 5.0 m/s; the log prints `max speed 3.0 m/s` |
| **D-pad right / left** | Steering limit ±10% of full lock (0.34 rad) per press, 10% to 100% (start 100%); the log prints `max steer 80% of full lock` |
| Right stick, LB | Nothing |

- Live: `ros2 param set /joy_shaper max_speed 3.0` (also `max_reverse`, `max_steer`, `steer_deadzone`, `steer_expo`; out-of-range values are refused). The car's ceiling is 5.0 m/s (`joy_teleop.yaml`; the VESC's `speed_max` allows about 5.04 m/s).
- A trigger drives only after it has once been seen released: SDL can report a trigger at half travel before its first event.
- **The emergency stop is the gamepad's, not the car's:** it holds speed 0 only while the pad keeps sending. Pad lost or `make joy` stopped: the mux drops the gamepad after 0.2 s, and autonomy (`/drive`) could drive again. The car's latched e-stop is the mux lock of the safety step (`TDD_F1tenth` OI-09, plan step 3).
- While `make joy` runs and no trigger or button is pressed, the pad sends speed 0 at priority 100: the car stays still and neither the keyboard nor autonomy can drive. **Hold a face button (A, B, X, Y)** to let autonomy drive: the car's indirect gate, `TDD_F1tenth` OI-09. Stop `make joy` to drive with the keyboard.
- Pad lost or `make joy` stopped: nothing is sent, `/joy` stops, the mux drops the input after 0.2 s and the car stops. Nothing repeats the last command.
- **Button and axis numbers:** `joy_shaper.yaml` names the pad's numbers (RT axis 4, LT axis 5, left stick axis 0, RB button 7, Start button 11, D-pad axes 6 and 7), to verify. SDL on macOS numbers a pad differently from Linux, so a number on the Mac may not be the same on the Jetson. `make joy JOY_ARGS=--show` prints the axes moved and buttons pressed. Then put the pad's numbers in the order the yaml uses, e.g. `JOY_ARGS ?= --axes 0,1,3,2 --buttons 0,1,2,3,4,5,9,7,10` in `local.mk`: slot *i* takes the pad's axis or button at position *i*. The car's own numbers come from `ros2 topic echo /joy` on the Jetson with the same pad.
- `make joy` keeps reading while Foxglove or another window has the focus (`SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS`).
- On macOS `make joy` turns off SDL's Game Controller backend (`SDL_JOYSTICK_MFI=0`): it takes the pad but never reports it to a terminal program, so SDL saw no pad. SDL then reads it through IOKit: an 8BitDo Ultimate 2C over Bluetooth shows 6 axes, 16 buttons and 1 hat.
- A datagram that is not what `joy_bridge.py` sends (not JSON, axes outside [-1, 1], buttons not 0 / 1, more than 64 entries) is dropped with a warning; nothing is published for it. Rounding just past ±1 (within 1e-6) is clamped, not dropped.
- A second simulator from another worktree needs another port: `JOY_PORT ?= 8771` in that worktree's `local.mk`, for `make sim` and `make joy` alike. `make sim` recreates the container when the port changes.

## Room worlds

A room with furniture and a taped loop on the floor, as the car will run (`TDD_Gym`, Worlds). One source file per world, `ros2_ws/maps/src/<world>.yaml`: the room outline, boxes and prisms with a height, the track as straights and arcs with its width and tape, the floor colour and the start. `demo_room` is a placeholder until the real room is surveyed.

- `simcar demo_room` (or `make sim MAP=demo_room`) regenerates the world at every start, so editing the source is the only step. By hand: `ros2 run polimi_sim make_world ~/ws/maps/src/demo_room.yaml` prints the checks, the lap and tape lengths and the start pose.
- A corner tighter than the car can turn plus 0.2 m (about 1.02 m left, 1.22 m right) or a loop that does not close stops the run with the reason; `--allow-tight` lets a tight corner through with a warning.
- The generated folder `ros2_ws/maps/<world>/` is git-ignored; `ros2_ws/config/maps/<world>.yaml` is tracked and comes out byte-identical, so `git status` stays clean.
- The LiDAR sees the room at laser height: walls, the objects taller than 0.11 m, never the tape. The car collides with every object.
- Evaluation, from the truth: `/sim/eval/on_track`, `lateral_offset`, `progress`, `lap`, `lap_time`, `collisions`, `/sim/health/physics_rate` (≈ 100) and `odom_rate` (≈ 250); `/sim/truth/tape` draws the tape in Foxglove. Off track means the car's centre is more than 0.69 m from the centre line: all four wheels past a tape.
- One CSV line per lap (`lap,time_s,valid,max_offset_m,time_off_track_s`) in `ros2_ws/runs/` on the host. A lap with a contact or a reset is `valid: false`.
- `make scan-compare` is for walled maps: it refuses a room world, whose laser slice differs from the gym's collision map by design.

### Camera

On a room world the simulator draws the Gemini 335L colour stream from the world at the true pose (`TDD_Gym`, camera_model): flat-coloured floor, tape, walls and objects, with no noise, blur or delay.

- `/camera/color/image_raw` (`rgb8`, 1280×720, 30 Hz) and `/camera/color/camera_info`, as `orbbec_camera` publishes them; TF `base_link → camera_link → camera_color_optical_frame` from `config/car/camera_mount.yaml` (a placeholder until the mount is chosen) and `config/camera/gemini_335l.yaml`. `camera:=none` switches it off; walled maps (`spielberg`, `levine`) have no camera.
- In Foxglove use the preview `/camera/color/image_raw/compressed` (JPEG, 10 Hz, half size, only while something subscribes). **Never open the raw image topic in Foxglove**: it pushes 83 MB/s through `foxglove_bridge`, in the same container as the simulator.
- Give Docker Desktop at least 6 CPUs (Settings → Resources); 10 carried the camera with the physics at 100 Hz.
- One frame without the simulator: `ros2 run polimi_sim render_frame demo_room --pose 3.0 4.0 0.0 --out ~/ws/runs/frame.png`. `--footprint` prints the floor the camera sees and where the tape lines come into view, for choosing the mount.
- After its first 60 s, `camera_model` writes how long each frame took (mean, p99, max) to `ros2_ws/runs/benchmarks/` on the host, or to `/tmp` in the container when that folder is not writable.

## Reset position

Puts the car back on the track after a crash or to start again from a known place.

Stop the car first: a reset keeps the last speed. Then, from the host:
```bash
bash scripts/sim/reset.sh              # the start of the running map (or: make reset)
bash scripts/sim/reset.sh levine       # the start of another map (or: make reset MAP=levine)
bash scripts/sim/reset.sh 2.0 1.0 1.57 # rear axle at x, y [m], yaw [rad] in sim_world (or: make reset POSE='2.0 1.0 1.57')
```
Both go through `sim_reset` (`/sim/reset`, `/sim/reset_pose`), which also zeroes `/odom`, as after moving the car by hand. Inside the container: `ros2 service call /sim/reset std_srvs/srv/Empty`.

Foxglove's **Pose estimate** with our layout publishes on `/sim/initialpose`: it moves only the true car and leaves `/odom` integrating. After a crash the car stays stuck until reset.

## Topics

The stack uses only `/scan`, `/odom`, the camera topics, TF `odom → base_link → laser`, and publishes `/drive`; never `ego_racecar/*`, `/ego_racecar/odom`, `/sim/*` or the `sim_world` frame, which are the ground truth and the simulator's controls. The full list is in `TDD_Gym`.

## RViz (optional, via noVNC)

```bash
docker compose --profile gui up -d novnc          # on the host
rviz2 -d ~/ws/src/f1tenth_gym_ros/config/rviz/gym_bridge.rviz   # in the container
```

- View at http://localhost:8080.
- Software rendering breaks the **Map** display (GLSL error): untick it; scan and car still draw.

## Tests

The model logic is plain Python without ROS, unit-tested on synthetic data:

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && cd ~/ws/src/f1tenth_gym_ros/polimi_sim && python3 -m pytest test -q"
```

## The simulator alone

No mux and no stack: `polimi_sim` with `teleop_bridge` publishing straight on `/ackermann_cmd` (its `teleop_topic`), so the keyboard drives with no mux and its 0.2 s timeout, and nothing else can drive. The VESC timeout still stops the car 0.5 s after the last command. A bare clone of the fork runs this way:

```bash
docker compose exec arm bash \
  -c "source /etc/bashrc_polimi && ros2 launch polimi_sim sim_car.launch.py config_dir:=\$HOME/ws/config"
```

## The gym alone

No model nodes, no mux, upstream config (ideal 250 Hz scan, `ego_racecar/*` frames, SICK TIM571 LiDAR). Only for checking whether a problem is in the gym or in `polimi_sim`:

```bash
docker compose exec arm bash \
  -c "source /etc/bashrc_polimi && ros2 launch f1tenth_gym_ros gym_bridge_launch.py open_foxglove:=false"
```

## Troubleshooting

- `ros2 topic list` shows only `/rosout`, `/parameter_events`: zenoh router down. `docker compose restart arm`.
- `/cmd_vel` all zeros: wrong window focused or arrow keys.
- Foxglove can't connect: sim not running, or another port (`FOXGLOVE_PORT`; the start line prints the one to use).
- `simcar: command not found` or `/etc/bashrc_polimi: No such file or directory`: `docker compose restart arm` (see [docker.md](docker.md)).
- `Package 'polimi_sim' not found`: build it, `cb`.
- `hw:=sim needs polimi_sim: the simulator runs in the arm and x86 images`: started in the `jet` container (on the car), or `polimi_sim` not built; use `arm` / `x86`, then `cb`.
