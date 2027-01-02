#!/usr/bin/env bash
# Every test of the repo. Run it with: make test
# What needs ROS runs in the container, what needs the whole repo on this computer: elsewhere those tests are skipped.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/sim/.utils/common.sh"

failed=()
suite() {
    local name=$1
    shift
    echo "==> $name"
    "$@" || failed+=("$name")
}
# -rs: a test that is skipped says why.
package() {
    suite "$(basename "$1")" docker compose exec -T "$SERVICE" bash -c \
        "source /etc/bashrc_polimi && cd ~/ws/src/$1 && python3 -m pytest test -q -rs -p no:cacheprovider"
}

ensure_up || exit 1
echo "==> cb"
# The tests read the built workspace: an old build would test old launch files.
docker compose exec -T "$SERVICE" bash -c "source /etc/bashrc_polimi && cb" || exit 1

package polimi_sim_bringup
package f1tenth_system/polimi_car
package f1tenth_gym_ros/polimi_sim
for name in polimi_joy polimi_bringup; do
    suite "$name" uv run --directory "ros2_ws/src/$name" --no-project --with pytest --with pyyaml \
        python -m pytest test -q -rs -p no:cacheprovider
done
suite "scripts/jetson/test.sh" docker run --rm -v "$PWD/scripts/jetson:/t:ro" ubuntu:22.04 bash /t/test.sh
suite "scripts/jetson/test_laptop.sh" bash scripts/jetson/test_laptop.sh
suite "scripts/jetson/test_lidar_ip.py" uv run --no-project --with pytest python -m pytest scripts/jetson/test_lidar_ip.py -q -p no:cacheprovider
suite "scripts/sim/test_joy_bridge.py" uv run --no-project --with pytest --with pyyaml python -m pytest scripts/sim/test_joy_bridge.py -q -p no:cacheprovider

if [ ${#failed[@]} -gt 0 ]; then
    printf '\nFAILED: %s\n' "${failed[@]}" >&2
    exit 1
fi
printf '\nAll tests passed.\n'
