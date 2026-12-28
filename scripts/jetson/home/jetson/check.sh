#!/usr/bin/env bash
# State of the Jetson's setup. Changes nothing; exits 1 if a line says FAIL.
set -uo pipefail

# shellcheck source=common.sh
. "$(dirname "$0")/common.sh"
port=${PROXY_PORT:-1080}
conf=$ROOT/opt/nvidia/l4t-usb-device-mode/nv-l4t-usb-device-mode-config.sh
failed=0

ok()   { printf '  \033[32mOK\033[0m    %-18s %s\n' "$1" "$2"; }
fail() { printf '  \033[31mFAIL\033[0m  %-18s %s\n' "$1" "$2"; failed=1; }
info() { printf '  --    %-18s %s\n' "$1" "$2"; }

mode=$(cat "$ROOT"/sys/bus/i2c/devices/*/fusb301/fmode 2>/dev/null)
if [ "$mode" = "SNK(4)" ]; then ok "USB-C role" "locked to device"
else fail "USB-C role" "${mode:-no fusb301 chip found}, want SNK(4): make usb, then reboot"; fi

if grep -qx 'ecm_ncm_name=ECM' "$conf" 2>/dev/null && grep -qx 'ecm_ncm=ecm' "$conf"; then ok "USB network type" "ECM"
else fail "USB network type" "not ECM (an NVIDIA update can reset it): make usb, then reboot"; fi

# The link itself, not the service: usb1-up stays "active" even if usb1 goes down later.
link=$(ip -o link show usb1 2>/dev/null)
if [[ $link == *"master l4tbr0"* && $link == *"state UP"* ]]; then ok "usb1 (Mac link)" "up"
elif [[ $link == *"master l4tbr0"* && $link == *NO-CARRIER* ]]; then info "usb1 (Mac link)" "ready, no computer connected through it"
else fail "usb1 (Mac link)" "down: sudo systemctl restart usb1-up"; fi

if systemctl is-enabled --quiet usb1-up.service 2>/dev/null; then ok "usb1 at boot" "enabled"
else fail "usb1 at boot" "usb1-up.service not enabled: make usb"; fi

if [ "$(date +%Y)" -ge 2026 ]; then ok "Clock" "$(date '+%F %T %Z')"
else fail "Clock" "$(date '+%F %T %Z'): make jet-clock on the Mac"; fi

release=$(head -n 1 "$ROOT/etc/nv_tegra_release" 2>/dev/null)
if [[ $release =~ R([0-9]+).*REVISION:\ ([0-9.]+) ]] && [ "${BASH_REMATCH[1]}" = 39 ]; then
    ok "Jetson Linux" "39.${BASH_REMATCH[2]} (JetPack 7)"
else fail "Jetson Linux" "${release:-/etc/nv_tegra_release missing}, want R39 (JetPack 7)"; fi

if reboot_pending; then fail "Reboot" "needed to finish an update or the USB fixes: sudo reboot"; fi

if systemctl is-active --quiet docker 2>/dev/null; then ok "Docker" "running"
else fail "Docker" "not running: make setup"; fi

if grep -qs '"nvidia"' "$ROOT/etc/docker/daemon.json"; then ok "NVIDIA runtime" "registered in Docker"
else fail "NVIDIA runtime" "not registered: make setup"; fi

# Asked by name: the current session only knows the groups it logged in with.
user=${SUDO_USER:-$(id -un)}
if [[ " $(id -nG "$user") " == *" docker "* ]]; then ok "Docker group" "$user is in it (log in again if docker says permission denied)"
else fail "Docker group" "$user is not in it: make setup"; fi

if cmp -s "$(dirname "$0")/99-gamepad.rules" "$ROOT/etc/udev/rules.d/99-gamepad.rules"; then ok "Gamepad access" "the car's container may read it"
else fail "Gamepad access" "the car's container may not read it: make setup"; fi

if cmp -s "$(dirname "$0")/gamepad_wake.py" "$ROOT/usr/local/sbin/gamepad_wake.py"; then ok "Gamepad buttons" "woken at each switch-on"
else fail "Gamepad buttons" "nothing wakes them, so they do nothing: make setup"; fi

if [ "$(nmcli -g ipv4.addresses con show lidar 2>/dev/null)" != "$lidar_jetson_ip/24" ]; then
    fail "LiDAR network" "the Ethernet port has no fixed address: make lidar"
elif lidar_answers "$lidar_ip"; then ok "LiDAR network" "it answers at $lidar_ip"
else info "LiDAR network" "ready, no answer from $lidar_ip: LiDAR off or not connected; a new one needs make lidar"; fi

free=$(df --output=avail -BG / | tail -n 1 | tr -dc 0-9)
if [ "$free" -ge 20 ]; then ok "Disk" "$free GB free"
else fail "Disk" "$free GB free, want 20, for the car's images and recordings"; fi

# Offline is a normal state for the car, so never a FAIL.
if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    if ! command -v curl >/dev/null; then info "Internet" "through the Mac (port open; no curl to test it)"
    elif curl -sf -o /dev/null -m 8 -x "socks5h://127.0.0.1:$port" http://ports.ubuntu.com/; then ok "Internet" "through the Mac"
    else info "Internet" "the Mac's connection is open but nothing answers: is the Mac online?"; fi
elif timeout 5 bash -c 'exec 3<>/dev/tcp/ports.ubuntu.com/80' 2>/dev/null; then ok "Internet" "the Jetson's own"
else info "Internet" "none: make jet-ssh on the Mac to share its connection"; fi

exit $failed
