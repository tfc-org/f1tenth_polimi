#!/usr/bin/env bash
# Builds the car's image of one commit, in this computer's Docker. Run it with: make jet-build [SHA=<commit>]
set -euo pipefail

cd "$(dirname "$0")/../.."
die() { echo "jet-build: $*" >&2; exit 1; }

arch=$(docker info -f '{{.Architecture}}' 2>/dev/null) || true
[ -n "$arch" ] || die "Docker does not run on this computer"

if [ -z "${SHA:-}" ]; then
    git fetch -q origin main || echo "jet-build: GitHub does not answer, so this is the last main this computer saw" >&2
fi
commit=$(git rev-parse -q --verify "${SHA:-origin/main}^{commit}") || die "no commit '${SHA:-origin/main}' on this computer. On a teammate's branch? git fetch"
short=${commit:0:7}
git show "$commit:docker/ros/Dockerfile" | grep 'AS car$' >/dev/null || die "$short is older than the car's image, so it has none to build"

# A checkout of its own: what is not committed stays out, and this folder is not touched.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git clone -q --shared --no-checkout . "$tmp"
git -C "$tmp" -c advice.detachedHead=false checkout -q "$commit"
# Only the drivers: without the simulator's submodule, the simulator is not in the image.
git -C "$tmp" submodule update -q --init --recursive ros2_ws/src/f1tenth_system ||
    die "cannot get the drivers (f1tenth_system) of $short from GitHub, see above. Is their commit pushed?"
rm -rf "$tmp/ros2_ws/src/polimi_sim_bringup"   # it starts the simulator

case $arch in
aarch64 | arm64) ;;
*) echo "jet-build: this computer's processor is not the Jetson's type, so the build is emulated and slow" ;;
esac

title=$(git log -1 --format=%s "$commit")
echo "jet-build: $short $title"
# The labels are for jet-deploy's list. Docker's own date is no use: it stays old when nothing in the image changed.
docker build --platform linux/arm64 --target car -f "$tmp/docker/ros/Dockerfile" --provenance=false \
    --build-arg USER=jetson --build-arg UID=1000 --build-arg GID=1000 \
    --label "f1tenth.built=$(date '+%F %H:%M')" --label "f1tenth.title=$title" -t "f1tenth_car:$commit" "$tmp"
echo "jet-build: $short is built. Next: make jet-push${SHA:+ SHA=$SHA}"
