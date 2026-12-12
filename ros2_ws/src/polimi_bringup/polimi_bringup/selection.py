"""What the launch files start, as plain data: tested on the host, where ROS is not installed."""
from __future__ import annotations

MUX: dict[str, str] = {'package': 'ackermann_mux', 'executable': 'ackermann_mux', 'name': 'ackermann_mux'}
HARDWARE: dict[str, str] = {'sim': 'sim.launch.py'}
SIM_CAR_ARGUMENTS: dict[str, str] = {'teleop_topic': 'teleop'}


def hardware_launch(hw: str) -> str:
    """The hardware launch file for hw:=, checked before stack.launch.py starts the mux; the car's comes with car bringup."""
    if hw == 'car':
        raise RuntimeError('hw:=car: car.launch.py comes with car bringup (TDD_F1tenth plan step 7)')
    if hw not in HARDWARE:
        raise RuntimeError(f"hw must be 'car' or 'sim', not '{hw}'")
    if hw == 'sim':
        sim_car_launch_file()
    return HARDWARE[hw]


def sim_car_launch_file() -> str:
    """polimi_sim's sim_car.launch.py, looked up only for hw:=sim: the jet image has no simulator."""
    from ament_index_python.packages import get_package_share_directory

    try:
        share = get_package_share_directory('polimi_sim')
    except KeyError as ex:
        raise RuntimeError('hw:=sim needs polimi_sim: the simulator runs in the arm and x86 images') from ex
    return f'{share}/launch/sim_car.launch.py'
