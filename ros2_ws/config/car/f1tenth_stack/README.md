# Our versions of f1tenth_stack's files

A file here replaces the one with the same name in [`f1tenth_system/f1tenth_stack/config/`](https://github.com/tfc-org/f1tenth_system_polimi/tree/jazzy-polimi/f1tenth_stack/config), on the car and in the simulator. Without it, the fork's file is used.

| Name | Read by | Holds |
|---|---|---|
| `joy_teleop.yaml` | `joy_node` (`make joy` in the simulator) and `joy_teleop` | The gamepad's deadzone and rate; what the enable button and the sticks command |

**These are the only names.** Any other file here stops the launch and is named. `vesc.yaml` joins the list with the VESC. The mux has its own file, [`polimi_bringup/config/mux.yaml`](../../../src/polimi_bringup/config/mux.yaml).

## Change a value

1. Copy the whole file, from the repo's root:

   ```bash
   cp ros2_ws/src/f1tenth_system/f1tenth_stack/config/joy_teleop.yaml ros2_ws/config/car/f1tenth_stack/
   ```

2. Edit the copy.
3. Simulator: start it again, and `make joy` too. Car: `make jet-sync jet-start`.

To go back to the fork's file, delete the copy and repeat step 3. The start log says which file is read: `joy_node and joy_teleop read …`.

## Know first

- **The whole file is replaced,** not only the values that differ. A later change in the fork's file does not reach the copy.
- **Free to change in `joy_teleop.yaml`:** the `joy` block (deadzone, rate) and the steering's scale and offset.
- **Not free, because it has to fit [`joy_shaper`](../../../src/polimi_bringup/config/joy_shaper.yaml).** If one of these differs, the launch stops and names it:

  | Block | Must be | Otherwise |
  |---|---|---|
  | `human_control` | The speed axis and scale, the steering axis and the enable button of `joy_shaper.yaml`; speed offset 0; topic `teleop` | The car goes faster than the gamepad's speed limit, or the gamepad does not drive |
  | `default` | There, with speed scale and offset 0 and topic `teleop` | The gamepad's emergency stop does not stop: it is the speed 0 that this block sends |

  To change an axis, the speed scale or the enable button, change both files. `joy_shaper.yaml` is in the car's image, so that takes `make jet-build jet-push jet-deploy` too.
