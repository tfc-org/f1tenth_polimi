# polimi_sim_bringup

Starts the simulator with the car's driving stack. It uses [`polimi_bringup`](../polimi_bringup/README.md), the car's package, never the reverse: nothing in the car's code names the simulator, and `make jet-build` leaves this package out of the car's image.

## Start

```bash
ros2 launch polimi_sim_bringup sim.launch.py [map:=demo_room] [any sim_car.launch.py argument]
```

`simcar` (from `docker/ros/bashrc_polimi`) is the shortcut, and `make sim` calls it. How to use the simulator: [Simulator](../../../docs/software/simulator.md).

| Starts | From |
|---|---|
| The driving stack, the same as on the car | `polimi_bringup`'s `common.launch.py` |
| The simulated hardware: gym, sensor and motor models, transforms, Foxglove | `polimi_sim`'s `sim_car.launch.py`, with `teleop_topic:=manual/key/drive`, so the keyboard goes through the mux |
| `joy_udp`, in place of the car's `joy_node` and `joy_remap` | This package |

- `config_dir` is `~/ws/config` unless given: the car's measured files. Every other argument (`map`, `ideal`, `camera`, `debug_map_to_odom`, ...) passes through. `--show-args` lists only `config_dir`, so see `ros2 launch polimi_sim sim_car.launch.py --show-args`.
- Only in the `arm` and `x86` images.
- **A new driving node goes into `common.launch.py`**, not here.

## The gamepad

Docker Desktop on macOS cannot pass a gamepad into the container. So `joy_udp` publishes one `/joy` per UDP datagram from `scripts/sim/joy_bridge.py` on the host (`make joy`), on port `JOY_PORT` (default 8770). From `/joy` on it is the driving stack, as on the car.

- No datagram, no `/joy`: when the host stops sending, `joy_shaper` stops, but for an emergency stop that is on, and the mux drops the gamepad after 0.2 s. `joy_udp` never repeats the last one.
- A datagram that `joy_packet.py` rejects (not JSON, axes outside [-1, 1], buttons not 0 / 1, more than 64 entries) is dropped with a warning. Float rounding past full travel (within 1e-6) is clamped to ±1, not dropped: a value further out is a sender bug, and clamping it would turn the bug into full throttle.

## Tests

| Test | Fails when |
|---|---|
| `test_same_stack.py` | A side does not start all of `common.launch.py`, or starts a node that is not on its list of hardware; the car's code names the simulator; or the mux does not listen where `joy_shaper` and the keyboard publish |
| `test_emergency_stop.py` | With the real `joy_shaper` and mux, the RB stop does not hold when the gamepad goes, the keyboard or autonomy beats it, the wheels move, or LB does not clear it |
| `test_car_interface.py` | The running simulator does not serve a row of the [car interface](../polimi_bringup/README.md#the-car-interface): name, type, direction, frame, or a second node on the same topic. Rows marked *planned* are left out |
| `test_joy_packet.py` | `joy_udp` would publish a bad datagram |

They need ROS and the built workspace (`cb`), so run them in the container: `make test` does it, with all the others. On the host, those that need ROS are skipped.

```bash
docker compose exec arm bash -c 'source /etc/bashrc_polimi && cd ~/ws/src/polimi_sim_bringup && python3 -m pytest test -q -rs'
```

- `test_car_interface.py` starts its own simulator, on its own ROS domain and ports, so it does not mix with one that already runs.
- **`SKIPPED … orbbec_camera is not installed`:** the image is older than the camera driver. Rebuild it: `docker compose build arm` (`x86` on a PC).
- The simulator gets a new hardware node, such as the IMU's model: add it to `SIM` in `test_same_stack.py`.
- Not tested: how well the simulated physics matches the real car.
