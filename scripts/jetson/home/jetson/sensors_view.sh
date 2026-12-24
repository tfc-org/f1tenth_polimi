#!/usr/bin/env bash
# Starts the LiDAR, the camera and the Foxglove bridge in the jet container. Run it from the laptop, with: make jet-view
set -euo pipefail

cd "$(dirname "$0")"
# shellcheck source=common.sh
. ./common.sh
want=${1:-both}
lidar=false
camera=false
profile=${2:+camera_profile:=$2}

die() { echo "jet-view: $*" >&2; exit 1; }

case $want in both | lidar | camera) ;; *) die "SENSORS must be both, lidar or camera, not '$want'" ;; esac

container=$(docker ps -q --filter label=com.docker.compose.service=jet | head -n 1)
[ -n "$container" ] || die "the jet container is not running. On the Jetson, in the repo: docker compose up -d jet"

if [ "$want" != camera ]; then
    if lidar_answers "$lidar_ip"; then lidar=true
    else echo "jet-view: no LiDAR at $lidar_ip: is it powered, and its cable in? More: make check, on the Jetson" >&2; fi
fi
if [ "$want" != lidar ]; then
    # 2bc5 is Orbbec's USB vendor ID.
    if grep -qsx 2bc5 "$ROOT"/sys/bus/usb/devices/*/idVendor; then camera=true
    else echo "jet-view: no Orbbec camera on USB: is its cable in?" >&2; fi
fi
[ "$lidar$camera" != falsefalse ] || die "nothing to show"

running='lib/foxglove_bridge/foxglove_bridge'
if $lidar; then running+='|__ns:=/lidar'; fi
if $camera; then running+='|__ns:=/camera'; fi
if docker exec "$container" pgrep -f "$running" >/dev/null; then
    die "a sensor driver or the Foxglove bridge already runs. Stop it with Ctrl+C where it was started, or stop everything in the container, on the Jetson: docker restart $container"
fi

docker exec "$container" bash -c 'test -e ~/ws/install/polimi_bringup/share/polimi_bringup/launch/sensors_view.launch.py' ||
    die "sensors_view.launch.py is not built. On the Jetson: update the repo, then run cb in the container"

# docker exec leaves its programs running when the terminal closes or the SSH connection ends.
stop() { docker exec "$container" pkill -INT -f 'bin/ros2 launch polimi_bringup sensors_view.launch.py' >/dev/null 2>&1 || true; }
trap stop EXIT
trap 'exit 129' HUP TERM

docker exec -it "$container" bash -c \
    "source /etc/bashrc_polimi && exec ros2 launch polimi_bringup sensors_view.launch.py lidar:=$lidar camera:=$camera $(printf %q "$profile")"
