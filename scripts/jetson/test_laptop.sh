#!/usr/bin/env bash
# Tests build.sh, push.sh and the Makefile's jet- commands with real git repos and a fake docker, ssh and curl. Needs only git and bash:
#   bash scripts/jetson/test_laptop.sh
set -euo pipefail

src=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d)
export T
trap 'rm -rf "$T"' EXIT
export HOME=$T GIT_CONFIG_NOSYSTEM=1 TMPDIR=$T/tmp
mkdir -p "$T/bin" "$T/tmp"
PATH=$T/bin:$PATH
git config --global user.name test
git config --global user.email test@localhost
git config --global init.defaultBranch main
git config --global protocol.file.allow always   # submodules from a folder, here instead of GitHub

t() {
    if ! "${@:2}"; then echo "NOT OK: $1"; cat "$T/out"; exit 1; fi
    echo "ok: $1"
}
fails() { ! "$@" >/dev/null 2>&1; }
said() { grep -q -- "$1" "$T/out"; }
logged() { grep -q -- "$1" "$T/log"; }

# Images are files in $T/images. Like the real one: inspect fails on a missing image, push without its registry.
cat >"$T/bin/docker" <<'S'
#!/bin/bash
echo "docker $*" >>"$T/log"
[ ! -e "$T/docker_off" ] || { echo "Cannot connect to the Docker daemon" >&2; echo; exit 1; }
for name; do :; done
case "$1 ${2:-}" in
"info -f") echo aarch64 ;;
"build "*) (cd "$name" && find . -type f -not -path '*/.git*' | sort) >"$T/context"; while [ "$1" != -t ]; do shift; done; touch "$T/images/${2//\//_}" ;;
"image inspect") [ -e "$T/images/${name//\//_}" ] || exit 1; [ "$3" != -f ] || echo "${name%:*}@sha256:feed" ;;
"run -d") touch "$T/registry"; echo reg ;;
"stop -t") rm "$T/registry" ;;
"tag "*) cp "$T/images/${2//\//_}" "$T/images/${3//\//_}" ;;
"push -q") [ -e "$T/registry" ] && [ ! -e "$T/push_fails" ] ;;
"rmi "*) rm "$T/images/${2//\//_}" ;;
*) exit 2 ;;
esac
S
cat >"$T/bin/ssh" <<'S'
#!/bin/bash
echo "ssh $*" >>"$T/log"
for command; do :; done
case "$*" in
*"-O forward"*) echo 40000 ;;
*"id -un"*) cat "$T/who" ;;
*"docker pull"*) [ ! -e "$T/pull_fails" ] ;;
*"mkdir .jet-sync"*) tar -tf - >"$T/sent" ;;
esac
S
printf '#!/bin/bash\n' >"$T/bin/curl"
chmod +x "$T"/bin/*
mkdir "$T/images"

commit() { git -C "$1" add -A; git -C "$1" commit -qm "$2"; git -C "$1" rev-parse HEAD; }
# GitHub's side: the drivers with their own submodule, the simulator, and our repo.
for r in vesc sim f1tenth_system ours; do git init -q "$T/hub/$r"; done
echo x >"$T/hub/vesc/vesc.cpp"; commit "$T/hub/vesc" vesc >/dev/null
echo x >"$T/hub/sim/gym.py"; commit "$T/hub/sim" sim >/dev/null
git -C "$T/hub/f1tenth_system" submodule --quiet add "$T/hub/vesc" vesc; commit "$T/hub/f1tenth_system" drivers >/dev/null
hub=$T/hub/ours
mkdir -p "$hub/docker/ros" "$hub/scripts" "$hub/ros2_ws/config/car" "$hub/ros2_ws/config/sim" "$hub"/ros2_ws/src/polimi_{,sim_}bringup
echo x >"$hub/ros2_ws/src/polimi_bringup/package.xml"; echo x >"$hub/ros2_ws/src/polimi_sim_bringup/package.xml"
echo x >"$hub/ros2_ws/config/car/body.yaml"; echo x >"$hub/ros2_ws/config/sim/gym.yaml"
cp -R "$src" "$hub/scripts/jetson"
cp -R "$src/../sim" "$hub/scripts/sim"
cp "$src/../../Makefile" "$hub"
echo 'FROM x' >"$hub/docker/ros/Dockerfile"
git -C "$hub" submodule --quiet add "$T/hub/f1tenth_system" ros2_ws/src/f1tenth_system
git -C "$hub" submodule --quiet add "$T/hub/sim" ros2_ws/src/f1tenth_gym_ros
before=$(commit "$hub" 'before the car image')
echo 'FROM dev AS car' >>"$hub/docker/ros/Dockerfile"
first=$(commit "$hub" 'the car "image"')
git clone -q --recurse-submodules "$hub" "$T/ours"
cd "$T/ours"

build() { : >"$T/log"; rm -f "$T/context"; SHA=${1:-} bash scripts/jetson/build.sh >"$T/out" 2>&1; }
built() { [ -e "$T/images/f1tenth_car:$1" ]; }
has() { grep -q -- "$1" "$T/context"; }
echo y >"$hub/new.txt"; second=$(commit "$hub" 'merged by a teammate')
echo z >not_committed.txt
t "build: the latest main" build
t "  is GitHub's, not this folder's" built "$second"
t "  with the drivers and their submodule" has f1tenth_system/vesc/vesc.cpp
t "  without the simulator" fails has gym.py
t "  without the package that starts it" fails has polimi_sim_bringup
t "  with the car's own" has polimi_bringup/package.xml
t "  without what is not committed" fails has not_committed
t "  with the commit's title and a date" logged 'f1tenth.built=20.* f1tenth.title=merged by a teammate'
t "  this folder did not move" test "$(git rev-parse HEAD)" = "$first"
t "  no checkout is left" test -z "$(ls "$TMPDIR")"
touch "$T/docker_off"
t "build: Docker is off" fails build
t "  says so" said 'Docker does not run'
rm "$T/docker_off"
t "build: a commit, by the start of its sha" build "${first:0:8}"
t "  has the full name" built "$first"
third=$(commit . 'only on this laptop')
t "build: a commit that is not pushed" build "$third"
t "  is built" built "$third"
t "build: a commit older than the car's image" fails build "$before"
t "  says so" said 'older than the car'
t "  Docker is not asked" fails logged "docker build"
t "build: no such commit" fails build abcdef1
t "  says so" said "no commit 'abcdef1'"
echo w >ros2_ws/src/f1tenth_system/w; commit ros2_ws/src/f1tenth_system 'driver, not pushed' >/dev/null
t "build: drivers that are not pushed" fails build "$(commit . 'needs that driver')"
t "  says so" said 'Is their commit pushed'
t "  Docker is not asked" fails logged "docker build"
t "  no checkout is left" test -z "$(ls "$TMPDIR")"
mv "$hub" "$hub.off"
t "build: without internet, the last main it saw" build
t "  and says so" said 'GitHub does not answer'
mv "$hub.off" "$hub"

push() { : >"$T/log"; COMMIT=$1 JET_HOST=car bash "$src/push.sh" ssh -i key >"$T/out" 2>&1; }
clean() { [ ! -e "$T/registry" ] && fails ls "$T"/images/127* && logged '-O exit'; }
echo 'jetson 1000 1000' >"$T/who"
t "push: not built here" fails push "$before"
t "  says how" said "make jet-build SHA=${before:0:7}"
t "  the car is not asked" fails logged ssh
touch "$T/docker_off"
t "push: Docker is off" fails push "$first"
t "  says so" said 'Docker does not run'
rm "$T/docker_off"
t "push" push "$first"
t "  by its digest, under its sha" logged "docker pull 127.0.0.1:40000/f1tenth_car@sha256:feed && docker tag 127.0.0.1:40000/f1tenth_car@sha256:feed f1tenth_car:$first"
t "  nothing is left running here" clean
echo 'jetson 1001 1001' >"$T/who"
t "push: another user on the car" fails push "$first"
t "  says so" said "Jetson's is jetson 1001 1001"
t "  nothing is sent" fails logged "docker push"
printf 'no Docker,\njetson 1000 1000\n' >"$T/who"
t "push: no Docker on the car" fails push "$first"
t "  says so" said 'make setup'
echo 'jetson 1000 1000' >"$T/who"
touch "$T/push_fails"
t "push: the registry fails" fails push "$first"
t "  the car is not told to pull" fails logged 'docker pull'
t "  nothing is left running here" clean
rm "$T/push_fails"; touch "$T/pull_fails"
t "push: the connection drops" fails push "$first"
t "  says so" said 'did not arrive'
t "  nothing is left running here" clean
rm "$T/pull_fails"

# The recipes themselves: without SHA, all three mean the main that jet-build has just fetched.
echo v >"$hub/newer.txt"; fourth=$(commit "$hub" 'merged since')
: >"$T/log"
t "make: build, push and deploy without SHA" make -s jet-build jet-push jet-deploy >"$T/out" 2>&1
t "  build it" built "$fourth"
t "  push it" logged "docker tag .* f1tenth_car:$fourth"
t "  deploy it" logged "deploy.sh \"$fourth\""

: >"$T/log"
t "make: sync" make -s jet-sync >"$T/out" 2>&1
t "  sends the car's config" grep -qx 'config/car/body.yaml' "$T/sent"
t "  and not the simulator's" fails grep 'config/sim' "$T/sent"
t "  with the scripts" grep -qx 'jetson/sync.sh' "$T/sent"

: >"$T/log"
t "make: start and stop" make -s jet-start jet-stop >"$T/out" 2>&1
t "  act on the bringup only" logged 'docker compose stop bringup'
: >"$T/log"
t "make: status" make -s jet-status >"$T/out" 2>&1
t "  asks the running bringup" logged 'polimi_bringup car_status'
t "  starts and stops nothing" fails logged 'docker compose [urs]'   # up, restart, stop
view() { : >"$T/log"; FOXGLOVE=0 FOXGLOVE_PORT=48765 make -s jet-view JET_VIEW_PORT=48764 >"$T/out" 2>&1; }
t "make: view" view
t "  only opens the tunnel, on its own port, not the simulator's" logged '-L localhost:48764:127.0.0.1:8765'
t "  starts and stops nothing" fails logged 'docker'
echo "all passed"
