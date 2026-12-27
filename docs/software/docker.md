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
simcar [map] [launch args]                 # the stack on the simulator (stack.launch.py hw:=sim), see simulator.md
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

## Car bringup (`jet`)

Connecting to the Jetson and setting it up comes first: [Jetson](jetson.md). Its `make setup` installs Docker with the NVIDIA runtime. Then, on the laptop, `git pull` and `make jet-sync jet-build jet-push jet-deploy`: that [builds the car's image and starts it](jetson.md#update-the-car).

The car's image is the target `car` of the same Dockerfile. It holds our code already built, the ROS packages and shell tools of `dev`, and no simulator. **Nothing can be compiled in it:** headers, static libraries, the compilers' own files and the manuals are left out, about 1 GB. An apt package gets in through the `exec_depend` of one of our `package.xml` files, or through `SHARED_PACKAGES` at the top of the Dockerfile, which `dev` installs too. The build stops if a library is missing. Its compose file is [`scripts/jetson/home/f1tenth/docker-compose.yaml`](../../scripts/jetson/home/f1tenth/docker-compose.yaml), in `~/f1tenth` on the Jetson. **The commands below run in that folder.** There is no code to edit and no `cb` in this container, and no noVNC on the car: use Foxglove.

The car is not built yet, so this has not run on hardware. It starts the drivers: VESC, joystick teleop, the command mux and the static transform to the LiDAR.

```bash
cd ~/f1tenth
docker compose exec jet bash
ros2 launch f1tenth_stack no_lidar_bringup_launch.py
```

**After a reboot** `jet` starts again by itself, unless you stopped it (`docker compose stop jet`). It starts only the Zenoh router: no drivers, so nothing moves the car.

**Who can reach the car's ROS graph.** `jet` uses host networking, and Zenoh ignores `ROS_DOMAIN_ID`, so a router listening on every interface would let anyone on the car's Wi-Fi publish `/drive`. The router therefore listens on `127.0.0.1:7447` only, and the car's nodes connect to it there.

- **Laptop link (optional):** set `ZENOH_LAPTOP_LINK` in `.env` to the car's IPv4 address on that link (e.g. `192.168.50.1`) and recreate the container: `docker compose up -d --force-recreate jet`. The router then also listens on `<address>:7447`. Empty turns it off again. Anyone on that link can join the graph, so use a link only the team's laptops reach.
- On the laptop, point the router at the car: `docker compose exec arm bash -c "pkill rmw_zenohd; ZENOH_CONFIG_OVERRIDE='connect/endpoints=[\"tcp/192.168.50.1:7447\"]' ros2 run rmw_zenoh_cpp rmw_zenohd"`, then RViz and `ros2 topic list` see the car.
- Foxglove needs no link: it talks to `foxglove_bridge` on port 8765, not to Zenoh.
- A wrong `ZENOH_LAPTOP_LINK` (not an IPv4 address, or not one of the car's) stops the router: no node finds another. `docker compose exec jet cat /tmp/zenohd.log` says why. The same can happen at boot, if the container starts before that address is up: nothing retries, so run `docker compose restart jet`.
- Check on the car: `ss -ltn | grep 7447` lists `127.0.0.1:7447`, plus the link address when it is on.

### Orbbec LiDAR and camera

Every image has `orbbec_camera` from the Jazzy apt repo; it drives the SL450 (Ethernet) and the Gemini 335L (USB 3). The SL450 runs on the Jetson at 40 Hz (24 December 2026); [what its scan looks like](../../hardware/electronics/lidar_sl450.md#scan). The Gemini 335L's driver starts there too and offers its topics. To see both: [`make jet-view`](#see-the-sensors-make-jet-view).

The camera needs Orbbec's udev rule on the Jetson itself, not in the container. Once, on the Jetson:

```bash
docker compose cp jet:/opt/ros/jazzy/share/orbbec_camera/udev/99-obsensor-libusb.rules /tmp/
sudo cp /tmp/99-obsensor-libusb.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

In the container:

```bash
# what the driver finds, with IP addresses
ros2 run orbbec_camera list_devices_node
# LaserScan on /lidar/scan/points
ros2 launch orbbec_camera lidar.launch.py lidar_format:=LIDAR_SCAN lidar_rate:=40 enumerate_net_device:=false net_device_ip:=192.168.213.100 net_device_port:=2228
# colour image under /camera/color
ros2 launch orbbec_camera gemini_330_series.launch.py
```

The LiDAR's address is [set once](jetson.md#the-lidars-address), with `make lidar` on the Jetson.

The stack expects `/scan` in frame `laser`; `car.launch.py` will set both, and turn the frame by 180° (`TDD_F1tenth` T-03). The driver stamps its scan with `lidar_lidar_frame` but does not publish that frame (`orbbec_camera` 2.10.7): `sensors_view.launch.py` does it for `make jet-view`, and `car.launch.py` will need its own.

### See the sensors (`make jet-view`)

On the laptop, with the Jetson connected ([Jetson](jetson.md)) and `jet` running:

```bash
make jet-view                    # or SENSORS=lidar, SENSORS=camera
make jet-view PROFILE=480p60     # another camera size and rate, see below
```

It starts the drivers and `foxglove_bridge` in the `jet` container, forwards the port over SSH and opens Foxglove. `Ctrl+C`, or closing the terminal, stops all of it within about 10 s; the `jet` container stays on. No motor driver and no stack: nothing moves the car.

- **First time, Jetson:** [update the car](jetson.md#update-the-car), so that its image has the launch file.
- **First time, Foxglove:** **Layouts → Import from file** → `ros2_ws/config/foxglove/sensors.json`.

| Panel | Topic | Notes |
|---|---|---|
| Laser, front up | `/lidar/scan/points` | Seen from above, 1 m grid. Dots in the centre are beams with no echo (`0.0`), not obstacles |
| Camera | `/camera/color/image_raw/compressed` | |
| IMU turning speed | `/camera/gyro_accel/sample` | In the camera's axes: with a tilted camera, turning the car shows on more than one |

- **Laser and image are separate panels:** an overlay needs the measured mounts (`config/car/`), still placeholders.
- **View only:** the bridge listens on the Jetson's `127.0.0.1`, Foxglove cannot publish, and only these topics, the camera info and TF are offered. The raw colour image (83 MB/s) is not. Depth is off in the driver.

**Camera profiles**, to compare with `PROFILE=`. `jet-view` starts with `720p30`, as the simulator does. The car's own profile is not chosen yet.

| `PROFILE` | Colour mode | Format | Car travel per image at 3 m/s | at 8 m/s | Measured rate | Gaps between images |
|---|---|---|---|---|---|---|
| `720p30` | 1280×720 at 30 | YUYV | 10 cm | 27 cm | 30 Hz (1) | 21 to 37 ms |
| `720p60` | 1280×720 at 60 | MJPG | 5 cm | 13 cm | about 57 Hz, falling during the run | 14 to 35 ms |
| `480p60` | 848×480 at 60 | YUYV | 5 cm | 13 cm | 60 Hz | 2 to 32 ms |
| `360p90` | 640×360 at 90 | YUYV | 3 cm | 9 cm | 90 Hz | 2 to 26 ms |

- Measured on the Jetson on 24 December 2026 with `ros2 topic hz`, with **depth and the point cloud on** and `enable_frame_sync:=false`; `make jet-view` runs with depth off. (1) Measured with frame sync on and no format set, so probably MJPG.
- All four show practically the same view, only the sharpness changes. YUYV is uncompressed; the camera has none at 1280×720 and 60 Hz.
- **Foxglove shows a re-compressed image:** use it to compare sharpness, not rate or delay.

| What happens | Do |
|---|---|
| `camera_profile` `is not valid` | `PROFILE` must be one of the four above |
| `no LiDAR` or `no Orbbec camera` | Check its power and cable. The other sensor is shown anyway |
| `already runs` | Just closed it? Wait 10 s. Else stop the driver or the bridge where it was started. If the cable was pulled, the Jetson may not notice for a while: `docker restart`, as the message says |
| `Port 8765 is taken` | The simulator has it: `make stop`, or `FOXGLOVE_PORT=8766 make jet-view` |
| `sensors_view.launch.py is not built`, `sensors_view.sh is missing` | The first-time step above |

First run on the car, 24 December 2026: both drivers start and Foxglove connects. Still to check there: the laser panel, now that its frame is published, with the front pointing up.

### What is missing

`no_lidar_bringup_launch.py` is upstream's bringup, a stopgap. Our own `car.launch.py` comes with car bringup (`TDD_F1tenth` plan step 7, DEC-06); until then `ros2 launch polimi_bringup stack.launch.py hw:=car` stops with that message.

The VESC packages build with the rest of the workspace: `cb`. What is still missing before the first run is in the TDD's open items (`docs/software/PDF_Documentation/car/`). Power: the [LiDAR](../../hardware/electronics/lidar_sl450.md), the [powerboard](../../hardware/electronics/powerboard.md) that feeds it and the Jetson, and [what is still open](../../hardware/electronics/wiring_issues.md) (battery leads, fuses).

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
