# polimi_interfaces

The message types of our own. Everything else on our topics is a standard ROS type or a driver's. The reasons are in `TDD_F1tenth` DEC-16.

| Type | On | Sent by | Fields |
|---|---|---|---|
| [`Mode`](msg/Mode.msg) | `/system/mode` | The mode node | `name`, `number` (goes up at each change), `new_map` |
| [`State`](msg/State.msg) | `/map/state`, `/localization/state`, `/auto/state` | The mapping, localization and driving controllers | `name`, `mode_number` (the `Mode.number` it answers to), `reason` |

**None of these nodes is built yet:** the types are there, nothing sends them.

- **Names are constants of the type:** write `Mode.LAPS` or `State.FAILED`, never the text. A wrong constant is an error, a wrong text is a mode that nobody knows.
- **No time stamp:** a reader takes the age of a message from when it arrived. The Jetson's clock can be set back.
- **The package holds only types,** and depends on no other package of ours. It is built with `ament_cmake`, because ROS cannot generate messages from a Python package.

## Change or add a type

1. Edit the file in `msg/`. A new one goes into `CMakeLists.txt` too.
2. Build, in the container: `cb`. Then start every node that uses the type again. An old node and a new one with different fields do not understand each other.
3. Look at it: `ros2 interface show polimi_interfaces/msg/Mode`.

On the car a type comes with the image: `make jet-build jet-push jet-deploy`. A package that uses a type has `<exec_depend>polimi_interfaces</exec_depend>` in its `package.xml`.
