# shellcheck shell=bash disable=SC2034
# Sourced by usb.sh, lidar.sh, setup.sh and check.sh.
ROOT=${ROOT:-}   # only the test sets it
reboot_flag=$ROOT/run/f1tenth-reboot   # /run is emptied at every boot

# The newest installed kernel, which boots next: an upgrade deletes the running one's modules.
next_kernel() { find "$ROOT/lib/modules" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V | tail -n 1; }

reboot_pending() { [ -e "$reboot_flag" ] || [ "$(uname -r)" != "$(next_kernel)" ]; }

# The LiDAR accepts only 192.168.x.x; 213 is one that routers, phones and the USB link do not use by default.
lidar_if=enP8p1s0
lidar_ip=192.168.213.100
lidar_jetson_ip=192.168.213.10
lidar_factory_ip=192.168.1.100
# Asked on the cable itself: a Wi-Fi with the same addresses cannot answer. Not the LiDAR's own protocol, which could disturb the driver.
lidar_answers() { ping -c 1 -W 1 -I "$lidar_if" "$1" >/dev/null 2>&1; }
