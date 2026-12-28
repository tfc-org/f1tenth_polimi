# Camera: Orbbec Gemini 335L

What the car's camera runs with, what we measured, and how to change it. Why this camera: `TDD_F1tenth`, Hardware Selection. Its udev rule and driver: [Docker](../../software/docker.md#orbbec-lidar-and-camera).

State on 27 December 2026: connected to the Jetson over USB 3, colour image and IMU shown in Foxglove. Depth is off: the track is read from the colour image.

## Settings

They are in [`ros2_ws/config/car/camera.yaml`](../../../ros2_ws/config/car/camera.yaml), the only place. The car starts with 848×480 at 60 Hz, YUYV.

| To change them | Do |
|---|---|
| For good | Edit the file in the repo, then `make jet-sync jet-start` |
| For a quick trial | On the Jetson, edit `~/f1tenth/config/car/camera.yaml`, then `make jet-start` on the laptop. The next `make jet-sync` replaces it, and keeps yours as `config.<date>` |

- Any argument of the driver's launch file can be added, for example `color_exposure` or `color_gain`. The list, in a container: `ros2 launch orbbec_camera gemini_330_series.launch.py --show-args`.
- A **name** the driver does not know stops the bringup, and the message says which. The driver alone would ignore it in silence.
- A **value** the camera does not have, such as 1280×720 YUYV at 60 Hz, is not checked by us: see the driver's log, `docker compose logs bringup` in `~/f1tenth`.
- The **simulator** draws the same size and rate, from the same file. For that it needs the lens values of that size, in [`camera_calibration.yaml`](../../../ros2_ws/config/car/camera_calibration.yaml): our camera's factory calibration, read from `/camera/color/camera_info`. It has 848×480 and 1280×720. For another size, start the car with it, run `ros2 topic echo --once /camera/color/camera_info`, and add the size there; without it the simulator stops and names the size.
- The simulator can draw another mode while the car's file stays as it is: [Configs](../../software/simulator.md#configs).

## Colour modes

| Colour mode | Format | Car travel per image at 3 m/s | at 8 m/s | Measured rate | Gaps between images |
|---|---|---|---|---|---|
| 1280×720 at 30 | YUYV | 10 cm | 27 cm | 30 Hz (1) | 21 to 37 ms |
| 1280×720 at 60 | MJPG | 5 cm | 13 cm | about 57 Hz, falling during the run | 14 to 35 ms |
| **848×480 at 60** | YUYV | 5 cm | 13 cm | 60 Hz | 2 to 32 ms |
| 640×360 at 90 | YUYV | 3 cm | 9 cm | 90 Hz | 2 to 26 ms |

- **Why 848×480 at 60, for now:** it holds the 60 Hz the requirements ask for, uncompressed. Line detection may change it.
- Measured on the Jetson on 24 December 2026 with `ros2 topic hz`, with depth and the point cloud **on** and `enable_frame_sync:=false`. The car runs with depth off. (1) Measured with frame sync on and no format set, so probably MJPG.
- All four show practically the same view, only the sharpness changes. YUYV is uncompressed; the camera has none at 1280×720 and 60 Hz.

## Topics

| Topic | What |
|---|---|
| `/camera/color/image_raw`, `/camera/color/image_raw/compressed` | Colour image |
| `/camera/color/camera_info` | Its intrinsics |
| `/camera/gyro_accel/sample` | IMU, in the camera's axes: with a tilted camera, turning the car shows on more than one |

The driver publishes the frames below `camera_link`. `base_link` to `camera_link` is the mount, [`camera_mount.yaml`](../../../ros2_ws/config/car/camera_mount.yaml), still a placeholder.
