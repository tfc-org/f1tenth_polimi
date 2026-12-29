#!/usr/bin/env bash
# Tests setup.sh, usb.sh, lidar.sh, sync.sh, deploy.sh, start.sh, apt.sh and check.sh on a fake Jetson, and flash.sh on a fake PC. Needs GNU tools: on a Mac, run it in a container from the repo root:
#   docker run --rm -v "$PWD/scripts/jetson:/t:ro" ubuntu:22.04 bash /t/test.sh
set -euo pipefail

src=$(cd "$(dirname "$0")" && pwd)/home/jetson
ROOT=$(mktemp -d)
export ROOT
trap 'rm -rf "$ROOT"' EXIT
bin=$ROOT/bin
mkdir -p "$bin"
PATH=$bin:$PATH
conf=$ROOT/opt/nvidia/l4t-usb-device-mode/nv-l4t-usb-device-mode-config.sh
fmode=$ROOT/sys/bus/i2c/devices/1-0025/fusb301/fmode

t() {
    if ! "${@:2}"; then echo "NOT OK: $1"; exit 1; fi
    echo "ok: $1"
}
fails() { ! "$@" >/dev/null 2>&1; }
usb() { bash "$src/usb.sh" "$1" >/dev/null; }
check() { bash "$src/check.sh" >/dev/null; }
check_says() { grep -qE "$1" <<<"$(bash "$src/check.sh")"; }

# The stubs fail like the real ones: modinfo on a missing module, systemctl on a missing unit, ip on a missing link.
cat >"$bin/modinfo" <<'S'
#!/bin/bash
[ "$1" = -k ] && [ -e "$ROOT/lib/modules/$2/$3" ] || { echo "modinfo: ERROR: Module $3 not found." >&2; exit 1; }
S
cat >"$bin/systemctl" <<'S'
#!/bin/bash
unit=${*: -1}
case $1 in
daemon-reload | stop) ;;
restart) echo "restart $unit" >>"$ROOT/log" ;;
is-active) [ -e "$ROOT/docker" ] ;;
enable) [ -e "$ROOT/etc/systemd/system/$unit" ] || exit 1; touch "$ROOT/enabled" ;;
disable) [ -e "$ROOT/etc/systemd/system/$unit" ] || exit 1; rm -f "$ROOT/enabled" ;;
is-enabled) [ -e "$ROOT/enabled" ] ;;
*) exit 1 ;;
esac
S
cat >"$bin/ip" <<'S'
#!/bin/bash
case $1 in
route) cat "$ROOT/default_route" 2>/dev/null; exit 0 ;;
addr) echo "ip $*" >>"$ROOT/log"; if [ "$2" = add ]; then touch "$ROOT/temp_ip"; else rm "$ROOT/temp_ip"; fi; exit ;;
esac
[ -s "$ROOT/link" ] || { echo 'Device "usb1" does not exist.' >&2; exit 1; }
cat "$ROOT/link"
S
# Like the real one: a missing connection is an error, and "up" is one without a cable.
cat >"$bin/nmcli" <<'S'
#!/bin/bash
con=$ROOT/con_lidar
case "$*" in
"-g ipv4.addresses con show lidar") [ -e "$con" ] || { echo "Error: lidar - no such connection profile." >&2; exit 10; }; cat "$con" ;;
"con add "*" ipv4.addresses "*) for a; do [ "${was:-}" != ipv4.addresses ] || echo "$a" >"$con"; was=$a; done ;;
"con mod lidar "*) [ -e "$con" ] || exit 10; for a; do [ "${was:-}" != ipv4.addresses ] || echo "$a" >"$con"; was=$a; done ;;
"con up lidar") [ -e "$con" ] && [ "$(cat "$ROOT/sys/class/net/enP8p1s0/carrier")" = 1 ] || exit 4; touch "$ROOT/lidar_up" ;;
*) exit 2 ;;
esac
S
# The LiDAR answers only at its own address, and only from a Jetson address next to it.
cat >"$bin/ping" <<'S'
#!/bin/bash
[ "${*: -1}" = "$(cat "$ROOT/lidar_at" 2>/dev/null)" ] || exit 1
case ${*: -1} in 192.168.213.*) [ -e "$ROOT/lidar_up" ] ;; 192.168.1.*) [ -e "$ROOT/temp_ip" ] ;; esac
S
cat >"$bin/python3" <<'S'
#!/bin/bash
[ "$1 $2 $4" = "lidar_ip.py --ip --set" ] && [ "$3" = "$(cat "$ROOT/lidar_at")" ] && [ ! -e "$ROOT/refuses" ] || exit 1
echo "$5" >"$ROOT/lidar_at"
S
# The jet container: its processes are in $ROOT/ps. The images on the car are
# files in $ROOT/images, holding "built|sha|title". Like the real one: exec on no container or on one that keeps restarting fails.
cat >"$bin/docker" <<'S'
#!/bin/bash
im=$ROOT/images
router=$'/sbin/docker-init -- bash -c x\ntail -f /dev/null\n/opt/ros/jazzy/lib/rmw_zenoh_cpp/rmw_zenohd'
case "$*" in
"image ls --format {{.Tag}} f1tenth_car") [ ! -e "$ROOT/no_daemon" ] || { echo "permission denied" >&2; exit 1; }; ls "$im" ;;
"image inspect -f "*) cat "$im/${5#f1tenth_car:}" ;;
"inspect -f {{.Config.Image}} abc") cat "$ROOT/runs" ;;
"compose up -d --force-recreate jet") [ -e docker-compose.yaml ] || exit 1; rm -f "$ROOT/crashes"
    sed -n 's/^SHA=/up /p' .env >>"$ROOT/log"; sed -n 's/^SHA=/f1tenth_car:/p' .env >"$ROOT/runs"
    if [ -e "$ROOT/no_router" ]; then echo x; else echo "$router"; fi >"$ROOT/ps" ;;
"exec abc ps -eo args=") [ ! -e "$ROOT/crashes" ] || { echo "Container abc is restarting" >&2; exit 1; }; echo "ps -eo args="; cat "$ROOT/ps" ;;
"exec abc bash -c pgrep -f \"[l]ib/rmw_zenoh_cpp/rmw_zenohd\" "*) grep -q rmw_zenohd "$ROOT/ps" || exit 1; [ ! -e "$ROOT/dying_router" ] || echo x >"$ROOT/ps" ;;
"compose up -d --force-recreate bringup") grep -q '^SHA=' .env || { echo "no image chosen yet" >&2; exit 1; }; echo "bringup $(sed -n 's/^SHA=//p' .env)" >>"$ROOT/log"; rm -f "$ROOT/was_up" ;;
"compose exec -T bringup bash -c pgrep -f \"[l]ib/foxglove_bridge/foxglove_bridge\" "*) [ ! -e "$ROOT/no_bringup" ] || exit 1; [ ! -e "$ROOT/dying_bringup" ] || { [ ! -e "$ROOT/was_up" ] || exit 1; touch "$ROOT/was_up"; } ;;
"compose ps -aq bringup") echo def ;;
"inspect -f {{.RestartCount}} def") echo 0 ;;
"compose logs --no-log-prefix bringup") echo "the camera driver has no colour_gain" ;;
"exec abc cat /tmp/zenohd.log") echo "zenoh_router: must be an IPv4 address" ;;
"ps -q --filter label=com.docker.compose.service=jet --filter status=running") [ -e "$ROOT/crashes" ] || cat "$ROOT/jet_id" 2>/dev/null; exit 0 ;;
*) echo "Error: No such container" >&2; exit 1 ;;
esac
S
cat >"$bin/uname" <<'S'
#!/bin/bash
case $1 in -r) cat "$ROOT/running" ;; -sm) echo "${FAKE_PC:-Linux aarch64}" ;; esac
S
cat >"$bin/sudo" <<'S'
#!/bin/bash
echo "$*" >>"$ROOT/sudo_log"
while [[ $1 == *=* ]]; do export "$1"; shift; done
exec "$@"
S
cat >"$bin/apt" <<'S'
#!/bin/bash
exec apt-get "$@"
S
# Like the real one: update fails offline only with Error-Mode=any, and "n" at the question exits 1.
cat >"$bin/apt-get" <<'S'
#!/bin/bash
echo "apt $*" >>"$ROOT/log"
case " $* " in
*" -s "*) cat "$ROOT/simulated" 2>/dev/null; exit 0 ;;
*" update "*) [[ -e $ROOT/offline && $* == *Error-Mode=any* ]] && exit 100; exit 0 ;;
*" -d dist-upgrade "*) [ ! -e "$ROOT/say_no" ] || { echo Abort.; exit 1; } ;;
*" dist-upgrade "*)
    [ -e "$ROOT/new_kernel" ] || exit 0
    rm -r "$ROOT/lib/modules/"* "$ROOT/new_kernel"
    mkdir -p "$ROOT/lib/modules/6.8.12-1029-tegra"; touch "$ROOT/lib/modules/6.8.12-1029-tegra/usb_f_ecm"
    sed -i -e 's/^ecm_ncm_name=ECM/ecm_ncm_name=NCM/' -e 's/^ecm_ncm=ecm/ecm_ncm=ncm/' "$ROOT"/opt/nvidia/*/*.sh ;;
*" install "*) [[ $* != *docker.io* ]] || touch "$ROOT/docker" ;;
esac
S
cat >"$bin/tmux" <<'S'
#!/bin/bash
TMUX=1 bash -c "${*: -1}" </dev/null
S
cat >"$bin/usermod" <<'S'
#!/bin/bash
[ -e "$ROOT/docker" ] || { echo "usermod: group 'docker' does not exist" >&2; exit 6; }
touch "$ROOT/in_group"
S
cat >"$bin/id" <<'S'
#!/bin/bash
case $1 in
-u) echo "${FAKE_UID:-0}" ;;
-un) echo jetson ;;
-nG) if [ -e "$ROOT/in_group" ]; then echo "jetson sudo docker"; else echo "jetson sudo"; fi ;;
esac
S
cat >"$bin/udevadm" <<'S'
#!/bin/bash
case "$*" in
"control --reload-rules") [ -e "$ROOT/etc/udev/rules.d/99-gamepad.rules" ] && touch "$ROOT/rules_loaded" ;;
"trigger --property-match=ID_INPUT_JOYSTICK=1") [ ! -e "$ROOT/rules_loaded" ] || touch "$ROOT/gamepad_open" ;;
# Like the real one: it runs what the rule names, and only if that is there and executable.
"trigger --action=add --subsystem-match=usb --attr-match=idVendor=2dc8 --attr-match=idProduct=310a")
    run=$(sed -n 's/.*RUN+="\([^ ]*\) \$devnode"$/\1/p' "$ROOT/etc/udev/rules.d/99-gamepad.rules")
    [ ! -e "$ROOT/rules_loaded" ] || [ ! -x "$ROOT/${run:-none}" ] || touch "$ROOT/gamepad_woken" ;;
*) exit 1 ;;
esac
S
cat >"$bin/nvidia-ctk" <<'S'
#!/bin/bash
[ -e "$ROOT/docker" ] || exit 1
mkdir -p "$ROOT/etc/docker"; echo '{"runtimes": {"nvidia": {}}}' >"$ROOT/etc/docker/daemon.json"
S
chmod +x "$bin"/*

old=$ROOT/lib/modules/6.8.12-1021-tegra
mkdir -p "$(dirname "$conf")" "$(dirname "$fmode")" "$ROOT/etc" "$ROOT/run" "$old"
echo 6.8.12-1021-tegra >"$ROOT/running"
reboot() { basename "$(find "$ROOT"/lib/modules/* -maxdepth 0 | sort -V | tail -n 1)" >"$ROOT/running"; rm -f "${ROOT:?}/run/"*; }
# As after a finished setup.
net=$ROOT/sys/class/net/enP8p1s0
lidar() { bash "$src/lidar.sh" >"$ROOT/out" 2>&1; }
docker_done() { touch "$ROOT/docker" "$ROOT/in_group"; nvidia-ctk; }
gamepad=$ROOT/etc/udev/rules.d/99-gamepad.rules
wake=$ROOT/usr/local/sbin/gamepad_wake.py
gamepad_done() { install -D -m 644 "$src/99-gamepad.rules" "$gamepad"; install -D -m 755 "$src/gamepad_wake.py" "$wake"; }
docker_gone() { rm -rf "$ROOT/docker" "$ROOT/in_group" "$ROOT/etc/docker"; }
setup() { SUDO_USER=jetson bash "$src/setup.sh" >"$ROOT/out" 2>&1; }
said() { grep -q -- "$1" "$ROOT/out"; }
logged() { grep -q -- "$1" "$ROOT/log"; }
stock='enable_rndis=1
enable_acm=1
enable_ecm=1
ecm_ncm_name=NCM
ecm_ncm=ncm
#ecm_ncm_name=ECM
#ecm_ncm=ecm
enable_ums=1'
up='7: usb1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel master l4tbr0 state UP mode DEFAULT'
echo "$stock" >"$conf"
echo 'SNK(4)' >"$fmode"
echo '# R39 (release), REVISION: 2.1, GCID: 1, BOARD: generic' >"$ROOT/etc/nv_tegra_release"
echo "$up" >"$ROOT/link"

t "setup refuses without the ECM module" fails usb setup
t "  and leaves the config alone" test "$(cat "$conf")" = "$stock"
touch "$old/usb_f_ecm"
docker_done
gamepad_done
mkdir -p "$net"; echo 0 >"$net/carrier"
lidar
t "check fails before setup" fails check

t "setup" usb setup
t "  ECM is on" grep -qx ecm_ncm=ecm "$conf"
t "  the serial login stays on" grep -qx enable_acm=1 "$conf"
once=$(cat "$conf")
t "check: reboot pending" check_says 'FAIL.*Reboot'
reboot
t "setup again" usb setup
t "  changes nothing more" test "$(cat "$conf")" = "$once"
t "  and asks for no reboot" fails ls "$ROOT/run/f1tenth-reboot"
t "check passes" check

echo 'DRP+ACC(32)' >"$fmode"
t "check: role not locked" check_says 'FAIL.*USB-C role'
t "  and it exits non-zero" fails check
echo 'SNK(4)' >"$fmode"
echo '7: usb1: <BROADCAST,MULTICAST> mtu 1500 qdisc noop state DOWN mode DEFAULT' >"$ROOT/link"
t "check: usb1 down" check_says 'FAIL.*usb1 \(Mac link\)'
: >"$ROOT/link"
t "check: usb1 missing" check_says 'FAIL.*usb1 \(Mac link\)'
echo '7: usb1: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 1500 master l4tbr0 state DOWN' >"$ROOT/link"
t "check: no cable is not a failure" check
echo "$up" >"$ROOT/link"
sed -i 's/^ecm_ncm=ecm/ecm_ncm=ncm/' "$conf"
t "check: config reset by an update" check_says 'FAIL.*USB network type'
t "  and setup repairs it" usb setup
reboot
t "  so check passes" check

rm "$gamepad"
t "check: the gamepad's rule is missing" check_says 'FAIL.*Gamepad access'
echo old >"$gamepad"
t "check: the gamepad's rule is an old one" check_says 'FAIL.*Gamepad access'
gamepad_done
t "check: the gamepad's rule is there" check_says 'OK.*Gamepad access'
t "check: the script that wakes it is there" check_says 'OK.*Gamepad buttons'
echo old >"$wake"
t "check: the script that wakes it is an old one" check_says 'FAIL.*Gamepad buttons'
rm "$wake"
t "check: the script that wakes it is missing" check_says 'FAIL.*Gamepad buttons'
gamepad_done

t "check: no LiDAR is not a failure" check_says '^  --.*LiDAR network'
rm "$ROOT/con_lidar"
t "check: no address for the LiDAR" check_says 'FAIL.*LiDAR network'
echo "default via 10.0.0.1" >"$ROOT/default_route"
t "lidar: leaves an Ethernet port with the internet alone" fails lidar
t "  no connection made" fails ls "$ROOT/con_lidar"
rm "$ROOT/default_route"
t "lidar: no cable" lidar
t "  the Jetson's side is ready" test "$(cat "$ROOT/con_lidar")" = 192.168.213.10/24
echo 1 >"$net/carrier"
t "lidar: cable, but nothing answers" fails lidar
t "  and says so" said 'is it powered'
echo 192.168.1.100 >"$ROOT/lidar_at"
touch "$ROOT/refuses"
t "lidar: the LiDAR refuses" fails lidar
t "  the temporary address is gone" fails ls "$ROOT/temp_ip"
rm "$ROOT/refuses"
echo '192.168.1.10/24, 192.168.213.10/24' >"$ROOT/con_lidar"
t "lidar: a new LiDAR is moved" lidar
t "  to its address" grep -qx 192.168.213.100 "$ROOT/lidar_at"
t "  the temporary address is gone" fails ls "$ROOT/temp_ip"
t "  an old Jetson address is replaced" test "$(cat "$ROOT/con_lidar")" = 192.168.213.10/24
t "check: the LiDAR answers" check_says 'OK.*LiDAR network'
: >"$ROOT/log"
t "lidar again" lidar
t "  touches nothing" fails logged 'ip addr'

home=$ROOT/home
car=$home/f1tenth
mkdir -p "$home/f1tenth_polimi" "$ROOT/images"
# What the laptop does first: the files arrive in ~/.jet-sync.
sync() {
    rm -rf "$home/.jet-sync"; cp -R "$src/.." "$home/.jet-sync"; mkdir -p "$home/.jet-sync/config/car"; echo "$1" >"$home/.jet-sync/config/car/body.yaml"
    HOME=$home bash "$home/.jet-sync/jetson/sync.sh" >"$ROOT/out" 2>&1
}
config() { [ "$(cat "$car/config/car/body.yaml")" = "$1" ]; }
backups() { [ "$(find "$car" -maxdepth 1 -name 'config.*' | wc -l)" = "$1" ]; }
echo ZENOH_LAPTOP_LINK=192.168.50.1 >"$home/f1tenth_polimi/.env"
mkdir -p "$home/jetson"; touch "$home/jetson/update.sh" "$home/jetson/sensors_view.sh" "$home/jetson/mine"
t "sync: the first time" sync c1
t "  the scripts are there" test -e "$home/jetson/deploy.sh" -a -e "$home/Makefile" -a -e "$car/docker-compose.yaml"
t "  the old scripts are gone, other files are not" test ! -e "$home/jetson/update.sh" -a ! -e "$home/jetson/sensors_view.sh" -a -e "$home/jetson/mine"
t "  the config is there" config c1
t "  nothing to save" backups 0
t "  the old clone's .env is kept" grep -q 192.168.50.1 "$car/.env"
folder=$(stat -c %i "$car/config")
echo mine >>"$car/.env"
echo gone >"$car/config/old.yaml"
echo tuned >"$car/config/car/body.yaml"
echo room >"$car/maps/room.yaml"
t "sync: config edited on the car" sync c2
t "  a map saved on the car stays" grep -qx room "$car/maps/room.yaml"
t "  the laptop's is there" config c2
t "  a file it does not have is gone" fails ls "$car/config/old.yaml"
t "  how to use it is said" said 'make jet-start'
t "  the edit is saved" grep -qx tuned "$car"/config.*/car/body.yaml
t "  and shown" said '^-tuned'
t "  it is the same folder: a running container sees it" test "$(stat -c %i "$car/config")" = "$folder"
t "  .env is left alone" grep -qx mine "$car/.env"
t "sync: the same config again" sync c2
t "  saves nothing" backups 1
t "  leaves nothing behind" fails ls "$home/.jet-sync"

a1=a1a1a1a100000000000000000000000000000000 b2=b2b2b2b200000000000000000000000000000000 b3=b2b2ffff00000000000000000000000000000000
image() { echo "$2|$1|$3" >"$ROOT/images/$1"; }
deploy() { : >"$ROOT/log"; HOME=$home bash "$src/deploy.sh" "$@" >"$ROOT/out" 2>&1; }
idle=$'tail -f /dev/null\n/usr/bin/python3 /opt/ros/jazzy/bin/ros2 run rmw_zenoh_cpp rmw_zenohd\n/bin/bash\n[python3] <defunct>'
echo "$idle" >"$ROOT/ps"
echo ubuntu:22.04 >"$ROOT/runs"; echo abc >"$ROOT/jet_id"
printf '#!/bin/bash\n' >"$bin/sleep"; chmod +x "$bin/sleep"   # the fake containers need no time
t "deploy: no image on the car" fails deploy $a1
t "  says how to send it" said 'make jet-push SHA=a1a1a1a'
image $a1 '2026-12-01 10:00' 'first | one'
image $b2 '2026-12-02 10:00' second
touch "$ROOT/no_router" "$home/f1tenth_polimi/docker-compose.yaml"
t "deploy: the first image fails" fails deploy $a1
t "  its log is shown" said 'must be an IPv4 address'
t "  the way back is the old clone" said 'cd ~/f1tenth_polimi && docker compose up -d jet'
rm "$ROOT/no_router" "$home/f1tenth_polimi/docker-compose.yaml"
echo "$idle" >"$ROOT/ps"
t "deploy: the full sha" deploy $a1
t "  it runs" logged "^up $a1$"
t "  and its bringup, after it" test "$(tail -n 1 "$ROOT/log")" = "bringup $a1"
t "deploy: the start of a sha" deploy b2b2b2b
t "  it runs" logged "^up $b2$"
t "  .env names one image" test "$(grep -c '^SHA=' "$car/.env")" = 1
t "  the list has dates and titles, newest first" test "$(grep -A2 '^  SHA' "$ROOT/out" | tr -s ' ' | tail -n 2)" = ' b2b2b2b 2026-12-02 10:00 second <- running
 a1a1a1a 2026-12-01 10:00 first | one'
printf 'ZENOH_LAPTOP_LINK=192.168.50.1' >"$car/.env"
t "deploy: .env without an end of line" deploy $b2
t "  keeps the lines apart" test "$(cat "$car/.env")" = "ZENOH_LAPTOP_LINK=192.168.50.1
SHA=$b2"
t "deploy: not on the car" fails deploy cccccccccc
t "  lists what is" said 'b2b2b2b  2026-12-02 10:00  second   <- running'
t "  nothing restarts" fails logged up
image $b3 '2026-12-03 10:00' third
t "deploy: two images start with it" fails deploy b2b2
t "  and says so" said 'more than one'
rm "$ROOT/images/$b3"
t "deploy: refuses another word" fails deploy 'x; reboot'
t "  and says so" said 'SHA must be a commit'
t "deploy: refuses nothing" fails deploy ''
t "  and says so" said 'SHA must be a commit'

echo 'python3 my_node.py' >>"$ROOT/ps"
t "deploy: a program in the container stops it" fails deploy $a1
t "  its name is shown" said '^python3 my_node.py'
t "  only its name" fails said rmw_zenohd
t "  nothing restarts" fails logged up
t "  .env still names the other image" grep -qx "SHA=$b2" "$car/.env"
echo "$idle" >"$ROOT/ps"
touch "$ROOT/dying_router"
t "deploy: a router that starts, then stops, is a failure" fails deploy $a1
t "  for that reason" said 'no Zenoh router'
t "  the way back is the image before" said 'make jet-deploy SHA=b2b2b2b'
rm "$ROOT/dying_router"
echo "$idle" >"$ROOT/ps"; echo "f1tenth_car:$b2" >"$ROOT/runs"
touch "$ROOT/no_bringup"
t "deploy: an image whose bringup does not run is a failure" fails deploy $a1
t "  its log is shown" said 'has no colour_gain'
t "  the way back too" said 'make jet-deploy SHA=b2b2b2b'
t "  it does not say that the car runs it" fails said 'the car runs'
rm "$ROOT/no_bringup"

start() { : >"$ROOT/log"; HOME=$home bash "$src/start.sh" >"$ROOT/out" 2>&1; }
t "start" start
t "  a new bringup on the same image" logged "^bringup $a1$"
t "  the shell and the router go on" fails logged '^up'
touch "$ROOT/dying_bringup"
t "start: a bringup that starts, then stops, is a failure" fails start
t "  its log is shown" said 'has no colour_gain'
rm "$ROOT/dying_bringup"
cp "$car/.env" "$ROOT/env"; sed -i '/^SHA=/d' "$car/.env"
t "start: before the first jet-deploy" fails start
t "  and says so" said 'no image chosen yet'
mv "$ROOT/env" "$car/.env"

touch "$ROOT/crashes"
t "deploy: replaces a container that keeps crashing" deploy $b2
rm "$ROOT/jet_id"
touch "$ROOT/no_daemon"
t "deploy: Docker refuses" fails deploy $a1
t "  its own message is shown" said 'permission denied'
rm "$ROOT/no_daemon" "$car/docker-compose.yaml"
t "start: before the first jet-sync" fails start
t "  and says so" said 'make jet-sync'
t "deploy: before the first jet-sync" fails deploy $a1
t "  and says so" said 'make jet-sync'

docker_gone
t "check: no Docker" check_says 'FAIL.*Docker  '
t "check: no NVIDIA runtime" check_says 'FAIL.*NVIDIA runtime'
t "check: not in the docker group" check_says 'FAIL.*Docker group'

t "undo" usb undo
t "  the config is back to stock" test "$(cat "$conf")" = "$stock"
t "  the rule is gone" fails ls "$ROOT/etc/udev/rules.d/99-usbc-device-only.rules"
t "  the service is gone" fails ls "$ROOT/etc/systemd/system/usb1-up.service"
t "undo again" usb undo
sed -i '/^ecm_ncm/d' "$conf"
t "setup stops if NVIDIA drops the config lines" fails usb setup

# A freshly flashed Jetson: stock config, old kernel, no Docker, an upgrade with a new kernel waiting.
echo "$stock" >"$conf"
reboot
rm -f "$ROOT/con_lidar" "$ROOT/lidar_at" "$gamepad" "$wake"
touch "$ROOT/new_kernel" "$ROOT/offline"
t "make setup: offline, stops" fails setup
t "  at the list refresh" logged Error-Mode=any
t "  before upgrading" fails logged dist-upgrade
t "  a gamepad already connected is open to the container" test -e "$ROOT/gamepad_open"
t "  and woken" test -e "$ROOT/gamepad_woken"
rm "$ROOT/offline"
echo 'Remv nvidia-l4t-core [39.2.1]' >"$ROOT/simulated"
setup || true
t "make setup: stops if NVIDIA packages would go" said 'would remove NVIDIA'
t "  before upgrading" fails logged '-d dist-upgrade'
rm "$ROOT/simulated"
touch "$ROOT/say_no"
setup || true
t "make setup: upgrade declined" said 'Not upgraded'
t "  installs nothing" fails logged '--no-download'
t "  NVIDIA's Docker installer is already blocked" grep -qx 'ConditionPathExists=!/' "$ROOT/etc/systemd/system/nv-install-docker.service.d/f1tenth.conf"
rm "$ROOT/say_no"
t "make setup: first run asks for a reboot" fails setup
t "  and says so" said "sudo reboot"
t "  the new kernel is in" test -e "$ROOT/lib/modules/6.8.12-1029-tegra"
t "  the fixes went on after the upgrade" grep -qx ecm_ncm=ecm "$conf"
t "  Docker waits for the new kernel" fails logged docker.io
t "make usb works before the reboot (running kernel's modules gone)" usb setup
reboot
t "make setup: second run finishes, all checks pass" setup
t "  a LiDAR that does not answer is not fatal" said "LiDAR's address is not set"
t "  Docker is restarted once" test "$(grep -c 'restart docker' "$ROOT/log")" = 1
t "make setup: third run" setup
t "  does not restart Docker" test "$(grep -c 'restart docker' "$ROOT/log")" = 1
mkdir "$ROOT/lib/modules/6.8.12-1030-tegra"
t "check: a newer kernel waits for a reboot" check_says 'FAIL.*Reboot'
t "usb refuses if only an older kernel has ECM" fails usb setup
rmdir "$ROOT/lib/modules/6.8.12-1030-tegra"
# shellcheck disable=SC2329  # called by setup.sh
date() { echo 1970; }; export -f date
t "make setup: refuses with the clock in 1970" fails setup
t "  before doing anything" said "setup.sh: the clock"
unset -f date

# flash.sh: a PC with the files already prepared and the Jetson in recovery mode.
flash() { FAKE_UID=1000 bash "$src/../../flash.sh" "$ROOT/pc" >"$ROOT/out" 2>&1; }
tegra=$ROOT/pc/Linux_for_Tegra
mkdir -p "$tegra"
cat >"$bin/lsusb" <<'S'
#!/bin/bash
[ "$*" = "-d 0955:7523" ]
S
cat >"$bin/curl" <<'S'
#!/bin/bash
echo broken >"$(basename "${*: -1}")"
S
cat >"$tegra/l4t_initrd_flash.sh" <<'S'
#!/bin/bash
echo "$*" >"$ROOT/flashed"; echo "${FLASH_SAYS-Flash is successful}"; exit "${FLASH_EXIT:-0}"
S
chmod +x "$bin"/* "$tegra"/*.sh
t "flash: refuses on the wrong machine" fails flash
t "  and says why" said "x86 PC"
export FAKE_PC="Linux x86_64"
t "flash: refuses a half-prepared folder" fails flash
t "  and says what to delete" said 'rm -rf'
touch "$tegra/.f1tenth_ready"
echo yes >"$ROOT/in"
t "flash: needs the word ERASE" fails flash <"$ROOT/in"
t "  nothing flashed" fails ls "$ROOT/flashed"
echo ERASE >"$ROOT/in"
t "flash: flashes the Super to the NVMe" flash <"$ROOT/in"
t "  with the command that worked" grep -qx -- '--erase-all jetson-orin-nano-devkit-super internal' "$ROOT/flashed"
t "flash: a failed flash is a failure" fails env FLASH_EXIT=1 FAKE_UID=1000 bash "$src/../../flash.sh" "$ROOT/pc" <"$ROOT/in"
t "flash: so is one without the success line" fails env FLASH_SAYS=hm FAKE_UID=1000 bash "$src/../../flash.sh" "$ROOT/pc" <"$ROOT/in"
rm -r "$tegra"
printf 'pw\npw\n' >"$ROOT/in"
# shellcheck disable=SC2329  # called by flash.sh
df() { printf 'Avail\n100G\n'; }; export -f df
flash <"$ROOT/in" || true
t "flash: stops on a bad download" said "does not match NVIDIA's hash"
t "  before unpacking" fails ls "$tegra"

# The same with good downloads: tar unpacks NVIDIA's tools, which note how they were called.
cat >"$bin/tar" <<'S'
#!/bin/bash
[ "$1" = xf ] || exit 0
mkdir -p Linux_for_Tegra/tools
for f in tools/l4t_flash_prerequisites.sh apply_binaries.sh tools/l4t_create_default_user.sh; do
    printf '#!/bin/bash\necho "%s $*" >>"$ROOT/tools_log"\n' "$f" >"Linux_for_Tegra/$f"; chmod +x "Linux_for_Tegra/$f"
done
S
chmod +x "$bin/tar"
# shellcheck disable=SC2329  # called by flash.sh
sha1sum() { :; }; export -f sha1sum
printf 's3 cr*t\ns3 cr*t\nno\n' >"$ROOT/in"
flash <"$ROOT/in" || true
t "flash: creates the user with the typed password" grep -qF -- '-u jetson -p s3 cr*t -n f1tenth' "$ROOT/tools_log"
t "  which sudo never logs" fails grep -F 's3 cr*t' "$ROOT/sudo_log"
t "  and the folder is ready for a second Jetson" test -e "$tegra/.f1tenth_ready"
echo "all passed"
