#!/usr/bin/env bash
# Everything a freshly flashed Jetson needs, safe to repeat. Run it with: make setup
set -euo pipefail

cd "$(dirname "$0")"
# shellcheck source=common.sh
. ./common.sh
user=${SUDO_USER:-}
port=${PROXY_PORT:-1080}

die() { echo "setup.sh: $*" >&2; exit 1; }
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

[ "$(id -u)" = 0 ] || die "run it with: make setup"
[ -n "$user" ] && [ "$user" != root ] || die "run it from the normal user, with: make setup"
[ "$(date +%Y)" -ge 2026 ] || die "the clock says $(date +%F), so downloads fail: run 'make jet-clock' on the laptop first"

# The upgrade replaces NVIDIA's USB files and can drop SSH halfway: in tmux it goes on without us.
if [ -z "${TMUX:-}" ]; then
    if ! command -v tmux >/dev/null; then
        bash apt.sh update
        bash apt.sh install tmux
    fi
    printf -v inner 'SUDO_USER=%q PROXY_PORT=%q bash %q || { echo; read -rp "Setup stopped, see above. Enter closes this window."; }' \
        "$user" "$port" "$PWD/setup.sh"
    tmux new-session -A -s setup "$inner"
    step "State"
    if reboot_pending; then
        echo "Not finished. If there was no error, run 'sudo reboot', then 'make setup' again."
        exit 1
    fi
    exec bash check.sh
fi

# Before the upgrade: a new nvidia-container in it would start NVIDIA's Docker installer.
install -D -m 644 nv-install-docker.conf "$ROOT/etc/systemd/system/nv-install-docker.service.d/f1tenth.conf"
systemctl daemon-reload

# Also before the upgrade, so it goes in offline too. The triggers apply it to a gamepad that is already connected.
# A root-owned copy: udev runs it as root, and jetson can edit the one here.
install -D -m 755 gamepad_wake.py "$ROOT/usr/local/sbin/gamepad_wake.py"
install -D -m 644 99-gamepad.rules "$ROOT/etc/udev/rules.d/99-gamepad.rules"
udevadm control --reload-rules
udevadm trigger --property-match=ID_INPUT_JOYSTICK=1
udevadm trigger --action=add --subsystem-match=usb --attr-match=idVendor=2dc8 --attr-match=idProduct=310a

step "1/4 Upgrade all packages"
bash apt.sh update
bash apt.sh upgrade

# After the upgrade, which resets NVIDIA's USB config.
step "2/4 USB fixes"
bash usb.sh setup

# Docker needs the modules of the running kernel.
if reboot_pending; then exit 0; fi

step "3/4 Docker with the NVIDIA runtime"
bash apt.sh install docker.io docker-compose-v2 nvidia-container-toolkit
usermod -aG docker "$user"
if ! grep -qs '"nvidia"' "$ROOT/etc/docker/daemon.json"; then
    nvidia-ctk runtime configure --runtime=docker
    systemctl restart docker
fi

# Last, and never fatal: the LiDAR is often not connected yet.
step "4/4 LiDAR address"
bash lidar.sh || echo "The LiDAR's address is not set, see above. The rest is done."
