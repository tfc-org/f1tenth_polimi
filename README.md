# F1tenth_PoliMI

Politecnico di Milano's [F1TENTH](https://f1tenth.org/) autonomous racing stack, developed for the ACAV course.

## Overview

F1TENTH is a 1/10-scale autonomous racing platform: a modified RC car with onboard compute and sensors that must map a track, localize itself, and race around it at high speed with no human input. This repository holds everything for our car:

- **Hardware:** parts selection, bill of materials, datasheets, CAD and wiring.
- **Software:** a ROS 2 workspace (`ros2_ws/`) for the perception, localization (SLAM), planning and control stack (not written yet), and a simulator that behaves like the car so the stack can be written before the car exists.
- **Documentation:** requirements and design as LaTeX documents (RASD, TDD), runbooks in Markdown.

Our course setup is not a standard F1TENTH track: the car races in a room on a track drawn with tape on the floor. See the [requirements (RASD)](docs/software/PDF_Documentation/car/.RASD_F1tenth.latest.pdf).

> 🚧 Work in progress: the hardware is chosen and most of it has arrived, but the car is not built yet. Meanwhile the software is developed against the simulator.

## Hardware

- **Compute:** Jetson Orin Nano Super, Yahboom "SUB" kit (its own carrier board, not NVIDIA's Developer Kit), 500 GB NVMe
- **LiDAR:** Orbbec Pulsar SL450: [power, wires, LED, network](docs/hardware/electronics/lidar_sl450.md) (choice: see the [TDD](docs/software/PDF_Documentation/car/.TDD_F1tenth.latest.pdf), Hardware Selection)
- **Camera:** Orbbec Gemini 335L (see the [TDD](docs/software/PDF_Documentation/car/.TDD_F1tenth.latest.pdf), Hardware Selection)
- **Chassis:** Traxxas Ford Fiesta ST Rally VXL (74276-4); see the [TDD](docs/software/PDF_Documentation/car/.TDD_F1tenth.latest.pdf), Hardware Selection
- **Full parts list:** [Master BOM](docs/hardware/bom/master_bom.xlsx)
- **Power:** the [powerboard](docs/hardware/electronics/powerboard.md), and the [open problems and what to buy](docs/hardware/electronics/wiring_issues.md)

## Repository structure

```
f1tenth_polimi/
├── docs/
│   ├── Latex_Templates/  # Submodule: LaTeX templates and docbuild
│   ├── Makefile          # make status / build / release for the documents
│   ├── hardware/         # BOM, datasheets, CAD, electronics
│   └── software/         # Runbooks (.md), Source_Documentation/ (.tex), PDF_Documentation/
├── docker/
│   ├── ros/              # ROS images: dev (Mac, PC) and car
│   └── novnc/            # Optional browser display for RViz
├── docker-compose.yaml   # Services: arm, x86, novnc (the car: scripts/jetson/home/f1tenth)
├── Makefile              # make lists the commands that run scripts/
├── local.mk.example      # Makefile defaults for one checkout: copy to local.mk (git-ignored)
├── ros2_ws/
│   ├── src/
│   │   ├── f1tenth_system/   # Submodule: the car's hardware (our fork: upstream's drivers + polimi_car)
│   │   ├── f1tenth_gym_ros/  # Submodule: the simulator (our fork: bridge + polimi_sim)
│   │   ├── polimi_interfaces/ # The message types of our own: the operating mode, the state of a controller
│   │   ├── polimi_joy/       # From the gamepad to driving commands, on the car and in the simulator
│   │   ├── polimi_bringup/   # The car: the car interface (README), car.launch.py, the driving stack (common.launch.py)
│   │   └── polimi_sim_bringup/  # The simulator with the same driving stack: sim.launch.py. Not on the car
│   ├── config/               # All our configs. car/: for the car and the simulator; sim/: only the simulator's. No rebuild, no new image
│   ├── maps/src/             # room world sources (demo_room); make_world writes next to them (git-ignored)
│   └── runs/                 # lap CSVs from the simulator (git-ignored)
└── scripts/              # setup_git.sh, test.sh (every test), sim/ (start, teleop, gamepad, reset, stop the simulator), jetson/ (flash, set up and update the Jetson, what is in its home)
```

## Quick start (simulator)

Everything runs in Docker; nothing is installed on the host besides Docker itself.

**Machine.** "Runs" means the physics holds about 100 Hz. Only an M4 Pro (48 GB, 10 CPUs to Docker) has been measured: physics at 99.8 Hz or more with the camera on, 4.1 ms per camera frame at 848×480, 60 Hz (28 Dec 2026). The other rows are estimates from that run.

| Use | CPUs for Docker | Host RAM | For example |
|---|---|---|---|
| Walled maps (`spielberg`, `levine`), no camera | 4 | 8 GB (4 to Docker) | M1 MacBook Air; x86 laptop, 4+ cores, 2020 or later |
| Room worlds with the camera (`demo_room`) | 6 | 16 GB (6–8 to Docker) | M1 Pro / M2; x86 laptop, 6–8 cores |
| Comfortable, Foxglove alongside | 8+ | 16 GB+ | M2 Pro / M3 Pro and up |

- Disk: about 20 GB (the 5.7 GB image, build volumes, Docker's VM).
- macOS and Windows run Docker in a VM, so only the CPUs and memory set in Docker Desktop count (Settings → Resources). Linux x86 runs it natively. Intel Macs are the weakest: walled maps only, probably.
- Too slow shows as `/sim/health/physics_rate` below 95 and `the gym is starved` in the log. Lighten it with `camera:=none`, by closing the Foxglove image panel, then `ideal:=true`.

```bash
git clone --recurse-submodules https://github.com/tfc-org/f1tenth_polimi.git
cd f1tenth_polimi && bash scripts/setup_git.sh   # or: make setup
cp .env.example .env              # set HOST_UID / HOST_GID
docker compose build arm          # x86 on a PC
docker compose up -d arm
docker compose exec arm bash
cb                                # build the workspace (first time)
simcar                            # the stack on the simulator: map spielberg, laser sl450
```

Once the image is built, `make sim` does the last four lines in one go (`MODE=truth` draws the scan on the map, `MODE=ideal` drops the imperfections; see [scripts/sim](scripts/sim/README.md)). `make` lists every command, and `make test` runs [every test](docs/software/docker.md#run-the-tests-make-test).

- `setup_git.sh` fetches the submodules, except the private `Latex_Templates` (see [Contributing](CONTRIBUTING.md)), and sets `push.recurseSubmodules=check`, `submodule.recurse=true` and an `upstream` remote in the forks. The forks stay on the commit this repo records, on no branch: switch to one [before you edit](CONTRIBUTING.md#edit-the-fork-two-commits). Safe to re-run.
- `HOST_UID` / `HOST_GID` (from `id -u`, `id -g`) make the container user match yours, so files created in the bind-mounted folders stay yours on the host.
- Pick the service for your machine: `arm` Apple Silicon, `x86` PC. The first build takes a while (the apt packages and the JAX gym).
- Code, configs and maps are bind-mounted, so most changes need only `cb`; when to rebuild the image is in [Docker](docs/software/docker.md#rebuild).

Then open Foxglove at `ws://localhost:8765` to see the track, the car and the scan. The car stands still until it gets a command: [Driving](docs/software/driving.md) shows how to drive it.

## Documentation

New here: Quick start above, then Simulator. The others are references for when you need them.

Requirements and design are LaTeX documents, built from `docs/` with `make build` (sources in `docs/software/Source_Documentation/`):

| Document | Contents |
|---|---|
| [RASD_F1tenth](docs/software/PDF_Documentation/car/.RASD_F1tenth.latest.pdf) | Environment (room, taped track), what the car must do, operating modes, acceptance, summer school exercises, open items |
| [TDD_F1tenth](docs/software/PDF_Documentation/car/.TDD_F1tenth.latest.pdf) | Stack layers, car interface, deployment, design decisions, hardware selection (LiDAR, camera, chassis) |
| [TDD_Gym](docs/software/PDF_Documentation/sim/.TDD_Gym.latest.pdf) | The simulator: gym, model nodes and their parameters, sim vs car, known limits |

Runbooks:

| Doc | Contents |
|---|---|
| [Docker](docs/software/docker.md) | Services, networking, day-to-day commands, rebuilds, the tests (`make test`), checking the Python code (`make lint`), car bringup, PyCharm interpreter, cleanup |
| [Jetson](docs/software/jetson.md) | The car's computer: connect over USB-C (`make jet-ssh`), internet through the laptop, its image (`make jet-build`, `jet-push`, `jet-deploy`), a new one from scratch (`flash.sh`, then `make setup`), `make check`, the USB fixes, the LiDAR's address (`make lidar`), its drivers (`make jet-start`, `jet-stop`, `jet-status`), the running car in Foxglove (`make jet-view`), ports and power |
| [Car interface](ros2_ws/src/polimi_bringup/README.md) | The topics and frames between the stack and the car or simulator, `car.launch.py`, the driving stack (`common.launch.py`), the mux |
| [Message types](ros2_ws/src/polimi_interfaces/README.md) | Our own types, `Mode` and `State`: fields, topics, how to change one |
| [Gamepad package](ros2_ws/src/polimi_joy/README.md) | `joy_remap` and `joy_shaper`: from `/joy_raw` to `/manual/joy/drive`, their configs and tests |
| [Simulator bringup](ros2_ws/src/polimi_sim_bringup/README.md) | `sim.launch.py`: the simulator with the car's driving stack, the gamepad from the host, the tests that keep the two sides the same |
| [Driving](docs/software/driving.md) | Driving by hand, the same on the car and in the simulator: inputs and mux priorities, gamepad controls (RT / LT / left stick, RB stop, D-pad limits), keyboard keys |
| [Simulator](docs/software/simulator.md) | `simcar`: run, map / laser configs, room worlds, camera, evaluation, live parameters, Foxglove, `make joy`, reset |
| [Simulator scripts](scripts/sim/README.md) | The host shortcuts behind `make sim`, `make teleop`, `make joy`, `make reset`, `make stop`, and the gate checks |
| [LiDAR](docs/hardware/electronics/lidar_sl450.md) | The SL450: power and polarity, wires, what its LED means, network address, mounting holes |
| [Camera](docs/hardware/electronics/camera_gemini_335l.md) | The Gemini 335L: its settings and how to change them, the measured colour modes, topics |
| [Powerboard](docs/hardware/electronics/powerboard.md) | The Ambimat board: outputs and their limits, battery input, how it feeds the Jetson |
| [Wiring and power](docs/hardware/electronics/wiring_issues.md) | Only what is still open before the car is built: battery leads, fuses, LiPo alarm, antennas, platform deck, what to buy and fetch from the lab |
| [Contributing](CONTRIBUTING.md) | Fork and submodule workflow, teams, permissions, rulesets, who can review and merge |

## License

Released under the [MIT License](LICENSE).
