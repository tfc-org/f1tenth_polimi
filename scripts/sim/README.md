# Simulator scripts

Shortcuts to run the simulator from the host, without typing the `docker compose exec …` lines. They work from any directory and start the container if it is not running. How to run and tune it is in [docs/software/simulator.md](../../docs/software/simulator.md); how it works is in [TDD_Gym](../../docs/software/PDF_Documentation/sim/.TDD_Gym.latest.pdf).

| Script | Does |
|---|---|
| `start.real.sh [map] [launch args]` | The simulator as the car, with all its imperfections. |
| `start.ideal.sh [map] [launch args]` | Same, without sensor and actuator imperfections, to compare (`ideal:=true`, `debug_map_to_odom:=truth`). |
| `start.teleop.sh` | Keyboard control. Run it in a second terminal. |
| `joy_bridge.py` | Gamepad control: reads a gamepad on the host and sends it to the simulator's `/joy`. Runs on the host with `uv`: `make joy`. See [Drive (gamepad)](../../docs/software/simulator.md#drive-gamepad). |
| `reset.sh [map \| x y yaw]` | Puts the car back at the start pose of the running map, of another map, or at a pose, and zeroes `/odom`. |
| `stop.sh [--volumes]` | Stops the simulator and the container. |

The root `Makefile` runs the same scripts: `make` lists the commands and the variables in use. Mode, map, launch args and pose go in variables: `make sim MODE=truth MAP=levine ARGS='lidar:=sl450'`, `make reset POSE='2.0 1.0 1.57'`, `make stop-volumes` (`stop.sh --volumes`). It also runs the checks in `.utils/`: `make pose-rate WINDOW=5`, `make scan-compare`, opens a shell in the container: `make shell`, and the gamepad: `make joy`.

| `MODE` | Runs |
|---|---|
| `standard` (default) | `start.real.sh` |
| `truth` | `start.real.sh` with `debug_map_to_odom:=truth`: the scan drawn on the map |
| `ideal` | `start.ideal.sh` |

`ARGS` go after the mode's launch args, so they win: `make sim MODE=ideal ARGS='debug_map_to_odom:=static'`. An unknown `MODE` stops before anything starts.

| Variable | Used by | What it does | Default |
|---|---|---|---|
| `SERVICE` | all | The container: `arm`, `x86` or `jet`. | detected (see Details) |
| `MODE` | `sim` | `standard`, `truth` or `ideal`, the table above. | `standard` |
| `MAP` | `sim`, `reset` | A map in `maps/`, e.g. `demo_room`, `levine`. | `spielberg` for `sim`; the running map for `reset` |
| `ARGS` | `sim` | More launch args, e.g. `'lidar:=sl450'`. They go after the mode's, so they win. | none |
| `POSE` | `reset` | `'x y yaw'` of the rear axle in `sim_world`, in m, m, rad. Beats `MAP`. | none |
| `WINDOW` | `pose-rate` | How long to measure, in seconds. | `10` |
| `FOXGLOVE_PORT` | `sim` | The Foxglove port, the same on the host and in the container. | `8765` |
| `FOXGLOVE` | `sim` | `1` opens Foxglove in the browser at start, `0` does not. | `1` |
| `JOY_PORT` | `sim`, `joy` | The gamepad's UDP port, the same on the host and in the container. | `8770` |
| `JOY_ARGS` | `joy` | `--show` prints the pad's axes and buttons; `--axes` / `--buttons` put them in the car's order. The speed limit and steering feel are not here: `joy_shaper`, the same on the car. | none |

`make` prints the same list with the values in use.

Defaults for one checkout or worktree go in `local.mk` (git-ignored): `cp local.mk.example local.mk` and uncomment what you need, e.g. `MODE ?= truth` or another `FOXGLOVE_PORT`. The command line, then the environment, beat it.

## Typical session

```bash
bash scripts/sim/start.real.sh            # terminal 1: map spielberg; Ctrl-C stops the simulator
bash scripts/sim/start.teleop.sh          # terminal 2: hold i / u / o / , to drive
```
```bash
bash scripts/sim/reset.sh                 # terminal 3: after a crash
```
```bash
bash scripts/sim/stop.sh                  # when done
```

The start scripts open Foxglove in the browser, already pointed at `ws://localhost:8765`. On a Mac that is Chrome, if installed, because Foxglove does not support Safari; otherwise the default browser. `FOXGLOVE_PORT=8766` picks another port, e.g. for a second simulator from another worktree.

## Details

- Map: a file name in `maps/` of `ros2_ws/config/` or, failing that, of polimi_sim's defaults (`ros2_ws/src/f1tenth_gym_ros/polimi_sim/config/defaults/`), default `spielberg`. `bash scripts/sim/start.real.sh levine`.
- Anything after the map goes to the launch: `bash scripts/sim/start.real.sh spielberg debug_map_to_odom:=truth`. `start.ideal.sh` puts it after its own `ideal:=true debug_map_to_odom:=truth`, and ros2 launch keeps the last value of a repeated argument, so yours wins.
- The start scripts build the workspace first (`cb`): slow the first time, a few seconds afterwards.
- `Ctrl-C` in a start script stops the simulator only; the container keeps running, so the next start is quick.
- `reset.sh 2.0 1.0 1.57` takes x [m], y [m], yaw [rad] of the rear axle in `sim_world`, the simulator's truth frame. It moves the true car and restarts `/odom` from 0, so the state is the same as right after a start. No relaunch needed.
- `stop.sh` keeps the build volumes. `stop.sh --volumes` deletes them: the next start rebuilds the whole workspace.
- `FOXGLOVE=0 bash scripts/sim/start.real.sh` (or `make sim FOXGLOVE=0`) starts without opening the browser, e.g. when the tab is already open.
- Service: `jet` on the car's Jetson (`/etc/nv_tegra_release` or a Jetson device-tree model), `arm` on Apple Silicon, `x86` elsewhere, from `.utils/service.sh` (the Makefile uses it too). Override with `SERVICE=x86 bash scripts/sim/start.real.sh`.
- `.utils/` holds the helpers the scripts share (`common.sh`, `start_mask.sh`, `service.sh`); don't run them directly. It also holds the migration's gate checks, `pose_rate.py` (distinct poses per second on `/ego_racecar/odom`) and `scan_compare.py` (`/scan` against `/sim/scan_unused` beam by beam, fails above a 1 cm median); run them with `make pose-rate` and `make scan-compare` while the simulator runs.
- `joy_bridge.py`'s tests run on the host, no ROS needed: `uv run --no-project --with pytest python -m pytest scripts/sim/test_joy_bridge.py -q`.
