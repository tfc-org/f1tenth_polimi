# Docker

One image, built per machine type, holds ROS 2, the drivers' dependencies and (off the car) the simulator. The repo's code and configs are mounted into it, so you edit on the host and run in the container.

## Services

Pick the service for your machine. `arm` is used in the examples; replace it with `x86` on a PC.

| Service | Use | Simulator | Networking |
|---|---|---|---|
| `arm` | Apple Silicon Mac | yes | ports: `8765` (Foxglove), `8770/udp` (gamepad, `make joy`) |
| `x86` | Linux / Windows PC | yes | ports: `8765` (Foxglove), `8770/udp` (gamepad, `make joy`) |
| `novnc` | Optional browser display for RViz (profile `gui`) | – | port `8080` |

- The car is not here: it runs [its own image, with its own compose file](#car-bringup-jet).
- One image per service, built from the target `dev` of `docker/ros/Dockerfile` on `ros:jazzy` (Ubuntu 24.04, Python 3.12). The distro is the build argument `ROS_DISTRO`; images are tagged `f1tenth_polimi:jazzy_<service>`.
- The container user gets the host's UID and GID (`HOST_UID`, `HOST_GID`). The base image's own `ubuntu` user (UID 1000) is removed first, so a host UID of 1000 (usual on Linux PCs) works too.
- Bind mounts: `ros2_ws/src`, `ros2_ws/config`, `ros2_ws/maps`, `ros2_ws/runs` (the simulator's lap CSVs), `docker/ros/bashrc_polimi` (read-only, over the copy baked into the image), `docker/ros/zenoh_router.sh` (read-only: starts the Zenoh router), and `docker/ros/python3-ros` (read-only, see [PyCharm interpreter](#pycharm-interpreter)).
- `build/`, `install/`, `log/` live in Docker volumes named after the distro (`build_jazzy_arm`, …), not in the repo: build output stays out of git and is kept between container restarts.
- Ports bind to `127.0.0.1`. noVNC alone can bind elsewhere (`NOVNC_BIND`, below).
- Each worktree is its own compose project (named after its folder), with its own containers and build volumes. To run a second simulator from another worktree, give it another Foxglove port and gamepad port: `FOXGLOVE_PORT=8766 JOY_PORT=8771 make sim`, or `FOXGLOVE_PORT ?= 8766` and `JOY_PORT ?= 8771` in that worktree's `local.mk` (see `local.mk.example`). The port is the same inside the container: `foxglove_bridge` listens on it, so every log line names the port to connect to.

## Everyday commands

The container runs in the background; you open as many shells into it as you need.

```bash
docker compose up -d arm                   # start
docker compose exec arm bash               # shell (repeat per terminal)
docker compose ps                          # what is running
docker compose logs -f arm                 # container output
docker compose exec arm cat /tmp/zenohd.log   # zenoh router log
docker compose restart arm                 # restart (e.g. zenoh router died)
docker compose down                        # stop and remove containers
```

Inside the container:

```bash
cb [colcon args]                           # colcon build --symlink-install + source, e.g. cb --packages-select f1tenth_stack
sauce                                      # re-source ROS + workspace
simcar [map] [launch args]                 # the stack on the simulator (polimi_sim_bringup's sim.launch.py), see simulator.md
```

`cb` and `sauce` are shell functions, so they also work from a non-interactive shell:

```bash
docker compose exec arm bash -c "source /etc/bashrc_polimi && cb"
```

### Volume ownership

Only matters if `cb` fails with a permission error.

- The image creates `~/ws/build`, `~/ws/install`, `~/ws/log` owned by the user; a **new** volume inherits that.
- Volumes created by an older image stay root-owned and `cb` fails with `PermissionError … log/build_…`. Fix once, either way:

```bash
docker compose exec -u root arm bash -c 'chown -R $USER: /home/$USER/ws/{build,install,log}'
docker compose down -v && docker compose up -d arm   # or: recreate the volumes
```

## Rebuild

What to do after a change, from cheapest to most expensive:

| You change | You do |
|---|---|
| Code in `ros2_ws/src` | `cb` in the container |
| `ros2_ws/config`, `ros2_ws/maps` | nothing |
| `docker/ros/bashrc_polimi` | open a new shell (`docker compose exec arm bash`). After a branch switch that replaces it (`/etc/bashrc_polimi: No such file or directory`): `docker compose restart arm` |
| `docker/ros/python3-ros` (also after a branch switch that replaces it) | `docker compose restart arm` |
| `docker-compose.yaml` | `docker compose up -d arm` (recreates, no rebuild) |
| a `package.xml` dependency, `Dockerfile`, `GYM_REF` | rebuild (below) |

On the car, every change goes through [a new image](jetson.md#update-the-car).

A `package.xml` needs a rebuild because rosdep runs at build time. Bump `GYM_REF` on purpose, never follow the branch. The bridge is the submodule `ros2_ws/src/f1tenth_gym_ros`, built by `cb`: bumping its pointer needs no rebuild unless its `package.xml` changes.

### Run the tests (`make test`)

`make test` runs every test of the repo and ends with an error if one fails. It goes on after a failure and names the failed ones at the end. Nothing runs the tests by itself on a pull request: run it before you open one.

| Tests | Run |
|---|---|
| `polimi_sim_bringup`, `polimi_car`, `polimi_sim` | In the container, after a `cb`. It starts the container if needed |
| `scripts/jetson/test.sh` | In a new `ubuntu:22.04` container |
| `polimi_joy`, `polimi_bringup`, `scripts/jetson/test_laptop.sh`, `test_lidar_ip.py`, `scripts/sim/test_joy_bridge.py` | On this computer, the Python ones with `uv` |

- **Each suite runs where none of its tests is skipped.** `pytest` by hand in the wrong place skips some: on the computer those that need ROS, such as the one that the car and the simulator start the same driving nodes; in the container those that read files outside `src`. `SKIPPED` says why.
- A simulator that already runs is not disturbed. The car is not needed.

### Check the Python code (`make lint`)

`make lint` checks style with `ruff` and types with `mypy`, in a container of its own that goes away at the end. It changes nothing, and fails if either finds something. The rules are in each package's `pyproject.toml`.

- **`mypy` has to run in the image:** on the host it cannot see the ROS packages, so it misses real mistakes and reports false ones.
- **`ruff` checks `polimi_joy`, `polimi_bringup`, `polimi_sim_bringup`, `polimi_car` and `polimi_sim`; `mypy` all but the last.** `polimi_sim` is in the simulator's own repo and has 37 `mypy` reports, nearly all about missing type hints in `rclpy` (28 December 2026).
- **`This image has no mypy yet`:** the image is from before 28 December 2026. Rebuild it: `docker compose build arm` (`x86` on a PC).
- The versions are pinned in the Dockerfile. Raise them on purpose: a new version finds new errors in old code.

### OpenCV and NumPy

The image holds two copies of each. Apt's (`/usr/lib/python3/dist-packages`) come with `cv_bridge`, which `compressed_image_transport` and `orbbec_camera` need. The simulator's pip copies (`/usr/local/lib/python3.12/dist-packages`) come with the gym and are first on Python's path. Rules:

1. The apt layer stays before the gym's pip layer in the Dockerfile, so the pip copies win.
2. Python nodes never import `cv_bridge`, `tf_transformations` or `transforms3d`: they are built against apt's NumPy and break under the gym's NumPy 2. Convert images with NumPy and quaternions with our own helpers. C++ nodes are not affected.
3. No `python3-opencv`, `python3-pil` or `python3-numba` in our `package.xml` files.

Check in the container:

```bash
python3 -c "import cv2, numpy; print(cv2.__file__, cv2.__version__, numpy.__file__, numpy.__version__)"
```

Both paths must be under `/usr/local/`. On the Jazzy images (9 Nov 2026): `cv2` 5.0.0, NumPy 2.5.4, both from `/usr/local/lib/python3.12/dist-packages`.

Build arguments (`USER`, `UID`, `GID`, `GYM_REF`, `ROSDEP_SKIP`) are declared right before their first use: every `RUN` after an `ARG` misses the cache when its value changes, so keep them low in the file and the apt layer stays shared by every target and user. apt's packages and pip's wheels are kept in BuildKit cache mounts, so a rebuilt layer reuses what an earlier build downloaded; `docker builder prune` empties them.

A rebuild reuses the cache up to the first changed step. If it downloads everything again, the cache was pruned (`docker builder prune`, or Docker Desktop's automatic cleanup) or the image predates a Dockerfile change: one slow build, then it's fast again.

```bash
docker compose build arm                   # after package.xml / Dockerfile / GYM_REF changes
docker compose build --no-cache arm        # from scratch
docker compose up -d --force-recreate arm  # use the new image
```

**`can't copy '…/build/<package>/…': doesn't exist or not a regular file`:** a file of that package moved or was deleted, and the old build still links to it. Delete that package's build once, then build again. Every laptop needs it once for `polimi_sim`, after the config split (`ros2_ws/config/car` and `sim`), and for `polimi_bringup` after the simulator's launch code moved to `polimi_sim_bringup`, and again after the joystick's moved to `polimi_joy`. Stop the container first (`make stop`): one that still runs keeps the old `simcar`.

```bash
docker compose run --rm --no-deps arm bash -c 'rm -rf ~/ws/{build,install}/{polimi_sim,polimi_bringup}'   # x86 on a PC
```

## Car bringup (`jet`)

Connecting to the Jetson and setting it up comes first: [Jetson](jetson.md). Its `make setup` installs Docker with the NVIDIA runtime. Then, on the laptop, `git pull` and `make jet-sync jet-build jet-push jet-deploy`: that [builds the car's image and starts it](jetson.md#update-the-car).

The car's image is the target `car` of the same Dockerfile. It holds our code already built, the ROS packages and shell tools of `dev`, and no simulator: `make jet-build` leaves out the simulator's submodule and `polimi_sim_bringup`. **Nothing can be compiled in it:** headers, static libraries, the compilers' own files and the manuals are left out, about 1 GB. An apt package gets in through the `exec_depend` of one of our `package.xml` files, or through `SHARED_PACKAGES` at the top of the Dockerfile, which `dev` installs too. The build stops if a library is missing. Its compose file is [`scripts/jetson/home/f1tenth/docker-compose.yaml`](../../scripts/jetson/home/f1tenth/docker-compose.yaml), in `~/f1tenth` on the Jetson. **The commands below run in that folder.** There is no code to edit and no `cb` in this container, and no noVNC on the car: use Foxglove.

Two containers run on it, from the same image. Both start by themselves after a reboot:

| Container | Runs | Restarted by |
|---|---|---|
| `jet` | The Zenoh router, by which the nodes find each other, and a place for a shell: `docker compose exec jet bash` | `make jet-deploy` |
| `bringup` | Everything the car runs: `ros2 launch polimi_bringup car.launch.py` | `make jet-start`, `make jet-deploy`, and Docker if the whole launch ends |

**What the bringup starts today:** the LiDAR, the camera with its IMU, the mounts' transforms, the gamepad chain, the command mux, and a view-only Foxglove bridge ([list](../../ros2_ws/src/polimi_bringup/README.md#start)). **No motor driver yet:** nothing can move the car. The VESC, `/odom`, SLAM, localization and the controller join with the real car.

| On the laptop | Does |
|---|---|
| `make jet-start` | Starts the bringup again on the same image. After a config change, or after `jet-stop` |
| `make jet-stop` | Stops it, also after a reboot, until `jet-start` or `jet-deploy`. `jet` goes on |
| `make jet-status` | [Says what works](#is-everything-running-make-jet-status), in about 6 s. Changes nothing |
| `make jet-view` | [Shows what it publishes](#see-the-car-make-jet-view) |

- **A missing sensor does not stop the others:** without a LiDAR or a camera the rest runs, and the driver keeps looking for it.
- **A program that crashes** starts again alone after 2 s, the others go on. Not the LiDAR and camera drivers, whose launch files cannot do it: they stay down until `make jet-start`. The log says `process has died`, and `make jet-status` names what is missing.
- **A wrong config stops all of it:** a missing file, an unknown camera setting, a mount value that is empty or not a number, a LiDAR rate it does not have (15, 20, 25, 30 or 40 Hz), a gamepad that sends more slowly than its timeout in `mux.yaml`, or a tilted LiDAR (its roll and pitch must be 0). `make jet-start` then shows the log. Docker keeps trying, so a corrected file is picked up.
- **Log:** `docker compose logs -f bringup`, in `~/f1tenth` on the Jetson.
- **To run a driver by hand**, `make jet-stop` first: two drivers cannot share a sensor.

**Who can reach the car's ROS graph.** `jet` uses host networking, and Zenoh ignores `ROS_DOMAIN_ID`, so a router listening on every interface would let anyone on the car's Wi-Fi publish `/auto/drive`. The router therefore listens on `127.0.0.1:7447` only, and the car's nodes connect to it there.

- **Laptop link (optional):** set `ZENOH_LAPTOP_LINK` in `.env` to the car's IPv4 address on that link (e.g. `192.168.50.1`) and recreate the container: `docker compose up -d --force-recreate jet`. The router then also listens on `<address>:7447`. Empty turns it off again. Anyone on that link can join the graph, so use a link only the team's laptops reach.
- On the laptop, point the router at the car: `docker compose exec arm bash -c "pkill rmw_zenohd; ZENOH_CONFIG_OVERRIDE='connect/endpoints=[\"tcp/192.168.50.1:7447\"]' ros2 run rmw_zenoh_cpp rmw_zenohd"`, then RViz and `ros2 topic list` see the car.
- Foxglove needs no link: it talks to `foxglove_bridge` on port 8765, not to Zenoh.
- A wrong `ZENOH_LAPTOP_LINK` (not an IPv4 address, or not one of the car's) stops the router: no node finds another. `docker compose exec jet cat /tmp/zenohd.log` says why. The same can happen at boot, if the container starts before that address is up: nothing retries, so run `docker compose restart jet`.
- Check on the car: `ss -ltn | grep 7447` lists `127.0.0.1:7447`, plus the link address when it is on.

### Orbbec LiDAR and camera

Every image has `orbbec_camera` from the Jazzy apt repo; it drives the SL450 (Ethernet) and the Gemini 335L (USB 3). The SL450 runs on the Jetson at 40 Hz (24 December 2026); [what its scan looks like](../hardware/electronics/lidar_sl450.md#scan). The Gemini 335L runs there too: [its settings and modes](../hardware/electronics/camera_gemini_335l.md). To see both: [`make jet-view`](#see-the-car-make-jet-view).

The camera needs Orbbec's udev rule on the Jetson itself, not in the container. Once, on the Jetson:

```bash
docker compose cp jet:/opt/ros/jazzy/share/orbbec_camera/udev/99-obsensor-libusb.rules /tmp/
sudo cp /tmp/99-obsensor-libusb.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

The bringup starts both drivers. To try one by hand, `make jet-stop` on the laptop, then in the `jet` container:

```bash
# what the driver finds, with IP addresses
ros2 run orbbec_camera list_devices_node
# LaserScan on /lidar/scan/points
ros2 launch orbbec_camera lidar.launch.py lidar_format:=LIDAR_SCAN lidar_rate:=40 enumerate_net_device:=false net_device_ip:=192.168.213.100 net_device_port:=2228
# colour image on /camera/color/image_raw, IMU on /camera/gyro_accel/sample
ros2 launch orbbec_camera gemini_330_series.launch.py enable_accel:=true enable_gyro:=true enable_sync_output_accel_gyro:=true
```

The LiDAR's address is [set once](jetson.md#the-lidars-address), with `make lidar` on the Jetson.

By hand, the scan is on `/lidar/scan/points` in frame `lidar_lidar_frame`, which the driver does not publish. `polimi_car`'s `hardware.launch.py` gives it the stack's names, `/scan` and `laser`; `car.launch.py` turns the frame by 180°, since the sensor counts its angles from the cable (`TDD_F1tenth`, *The car interface*).

### Is everything running (`make jet-status`)

It listens to the running car for 5 s and prints one line for each part. It exits with an error if one says `FAIL`.

```text
  OK    Mux            running
  OK    Gamepad nodes  running
  FAIL  Gamepad        no data on /joy: is it on, and has it a file in config/car/gamepads?
  OK    LiDAR          scans at 40 Hz
  FAIL  Camera         no images: check its power and cable, then make jet-start
  OK    IMU            samples at 200 Hz
  OK    Mounts         laser, camera_link
  OK    Foxglove       port 8765
```

- **It checks the data, not only the programs:** a driver runs also with its sensor unplugged.
- **LiDAR and camera** also fail below 80% of their set rate: 40 Hz, and `color_fps` in the camera's settings. The IMU fails only without data.
- `make jet-start` and `make jet-deploy` do not run it: they only check that the launch and the Foxglove bridge are up.
- The Jetson itself (USB, Docker, disk) is `make check`, [on the Jetson](jetson.md#every-day).

### See the car (`make jet-view`)

On the laptop, with the Jetson connected ([Jetson](jetson.md)) and the bringup running:

```bash
make jet-view
```

It forwards the bridge's port over SSH to `ws://localhost:8764` and opens Foxglove there. The simulator has 8765, so both can run at once, each in its own Foxglove tab. Another port: `make jet-view JET_VIEW_PORT=8763`, or `JET_VIEW_PORT` in `local.mk`. It starts and stops nothing on the car: `Ctrl+C` closes the view, the car goes on.

- **First time, and after the layout changes in the repo:** in Foxglove, **Layouts → Import from file** → `ros2_ws/config/car/foxglove/sensors.json`.

| Tab | Panel | Topic | Notes |
|---|---|---|---|
| Drive | Laser, front up | `/scan` | Seen from above, 1 m grid, around `base_link`. Dots in the centre are beams with no echo (`0.0`), not obstacles |
| | Camera | `/camera/color/image_raw/compressed` | Re-compressed for the view: do not judge rate or delay from it |
| | Who drives | `/diagnostics` | The input the mux lets through, or NOBODY. The mux reports once a second, so it can be 1 s late |
| | Speed and steering gauges | `/ackermann_cmd` | **What is sent to the car, not what it does.** Speed goes from -1 to 5 m/s, coloured from 0: in reverse the needle goes below 0. Steering is in degrees, and a left turn moves the needle left. When commands stop, the needles stay at the last value: look at Who drives, it says NOBODY |
| | Mode | `/system/mode` | IDLE, MAPPING: WAITING, MAPPING, DRIVE, LAPS: WAITING or LAPS. WAITING means that A starts it. NO DATA until the mode node is built; MAPPING_AUTO and MAPPING_SAVING join the panel with it |
| | Battery | `/sensors/core` | From 10.5 V (3.5 V per cell, red: stop and unplug the battery) to 12.6 V (full, green). It drops while the motor pulls: read it with the car still. Empty until the VESC joins the bringup. It does not replace the 3S alarm |
| Map | Map | `/map`, `/amcl_pose`, `/scan` | Centred on the map's origin: where the car was when SLAM started. Empty until something sends the `map` frame (SLAM or localization) |
| Graphs | Speed, steering angle | The mux's inputs, `/ackermann_cmd`, `/odom` | The measured speed is empty until the VESC joins the bringup |
| | IMU turning speed | `/camera/gyro_accel/sample` | In the camera's axes |
| | Motor controller | `/sensors/core` | Battery voltage, current, temperatures. Empty until the VESC joins the bringup |
| Log, Debug, TF Tree | | `/rosout`, `/diagnostics`, any topic, `/tf` | Debug shows `/ackermann_cmd` at first: pick another topic at its top |

- **Empty panels are for parts not built yet:** they fill when their topic appears, without a new import.
- **The car's shape is not shown yet:** both 3D views have a layer for it on `/robot_description`, which nothing sends. Its meshes also need `assets` in the bridge's `capabilities` (`FOXGLOVE_VIEW` in `polimi_bringup/selection.py`).
- **Who drives** comes from a small script in the layout, `who_drives`. The gauges read `/ackermann_cmd` directly.

- **Other topics:** every topic on the car is offered, so a new one (the map while SLAM builds it, the localized pose, a path) needs only a panel or a tick in the 3D panel. Only the raw images are left out: one is about 70 MB/s.
- **View only:** the bridge listens on the Jetson's `127.0.0.1`, and Foxglove cannot publish.
- **Laser and image are separate panels:** an overlay needs the measured mounts (`config/car/`), still placeholders.

| What happens | Do |
|---|---|
| `The bringup does not run on the car` | `make jet-start`. It shows the log if it fails |
| A panel stays empty | `make jet-status` says why |
| `Port 8764 is taken` | Another `make jet-view` has it: stop it, or `make jet-view JET_VIEW_PORT=8763` |

**Not checked on the car yet** (27 December 2026): the new bringup with the real sensors, the laser panel with the front up, and that a driver finds a sensor powered after the start.

### What is missing

The VESC and everything that needs it ([above](#car-bringup-jet)). What is still missing before the first run is in the TDD's open items (`docs/software/PDF_Documentation/car/`). Power: the [LiDAR](../hardware/electronics/lidar_sl450.md), the [powerboard](../hardware/electronics/powerboard.md) that feeds it and the Jetson, and [what is still open](../hardware/electronics/wiring_issues.md) (battery leads, fuses).

## PyCharm interpreter

All Python runs in the container: `rclpy` and the ROS packages have no host install. There is no host virtual environment.

`docker/ros/python3-ros` is mounted at `/opt/ros-python/bin/python`. It sources ROS and the workspace overlay, then runs `/usr/bin/python3`, so the IDE resolves `rclpy`, messages and the colcon packages.

1. `docker compose up -d arm` and `cb` once, so the workspace overlay exists.
2. Settings > Python > Interpreter > Add Interpreter > On Docker Compose, service `arm`.
3. As interpreter path enter `/opt/ros-python`. PyCharm appends `/bin/python` itself.
4. Mark each package folder in `ros2_ws/src` as Sources Root.

Afterwards:

- New packages or messages: run `cb`, then reload the interpreter paths.
- Run configurations: set Docker Compose "Command and options" to `exec` to reuse the running container.
- PyCharm leaves stopped `f1tenth_polimi-arm-run-*` containers behind. Remove them with `docker compose down --remove-orphans`, then `docker compose up -d arm`.
- `No such file or directory` on the interpreter: the bind mount is stale, see the Rebuild table above.

## Optional noVNC (RViz)

Foxglove covers day-to-day visualization. For RViz, this side container serves a desktop in the browser.

```bash
docker compose --profile gui up -d novnc   # then http://localhost:8080
docker compose rm -sf novnc                # stop and remove
```

Set in `.env` (see `.env.example`): `NOVNC_PORT` (default `8080`), `NOVNC_RESOLUTION`, `NOVNC_BIND` (default `127.0.0.1`, this computer only) and `VNC_PASSWORD`. `NOVNC_BIND=0.0.0.0` opens it to the network, and then a `VNC_PASSWORD` is required: without one noVNC refuses to start. VNC uses only the first 8 characters of the password.

## Cleanup

Docker images and build cache grow over time.

```bash
docker compose down -v                     # also delete build/install/log volumes
docker system df                           # disk usage
docker image prune                         # dangling images
docker builder prune                       # build cache
```
