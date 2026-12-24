#!/usr/bin/env bash
# Fixed addresses for the LiDAR and the Jetson's Ethernet port, safe to repeat. Run it with: make lidar
set -euo pipefail

cd "$(dirname "$0")"
# shellcheck source=common.sh
. ./common.sh

die() { echo "lidar.sh: $*" >&2; exit 1; }

[ "$(id -u)" = 0 ] || die "run it with: make lidar"
# Taking the port over would cut the internet, and maybe the SSH session running this.
[ -z "$(ip route show default dev "$lidar_if" 2>/dev/null)" ] ||
    die "the Ethernet port is this Jetson's internet now: connect the LiDAR to it instead, then run make lidar"

if ! nmcli -g ipv4.addresses con show lidar >/dev/null 2>&1; then
    nmcli con add type ethernet con-name lidar ifname "$lidar_if" ipv4.method manual ipv4.addresses "$lidar_jetson_ip/24"
fi
nmcli con mod lidar ipv4.method manual ipv4.addresses "$lidar_jetson_ip/24" ipv6.method disabled connection.autoconnect-priority 100

if [ "$(cat "$ROOT/sys/class/net/$lidar_if/carrier" 2>/dev/null)" != 1 ]; then
    echo "The Jetson's side is ready. No LiDAR on the Ethernet port: connect and power it, then run make lidar."
    exit 0
fi
if lidar_answers "$lidar_ip"; then echo "The LiDAR is at $lidar_ip."; exit 0; fi
nmcli con up lidar
for _ in 1 2 3; do
    if lidar_answers "$lidar_ip"; then echo "The LiDAR is at $lidar_ip."; exit 0; fi
done

# A new LiDAR. A route to that one address only: a Wi-Fi on 192.168.1.x keeps working meanwhile.
trap 'ip addr del 192.168.1.10 peer "$lidar_factory_ip/32" dev "$lidar_if"' EXIT
ip addr add 192.168.1.10 peer "$lidar_factory_ip/32" dev "$lidar_if"
lidar_answers "$lidar_factory_ip" || lidar_answers "$lidar_factory_ip" ||
    die "no LiDAR at $lidar_ip or $lidar_factory_ip: is it powered? It needs about 30 s to start"
python3 lidar_ip.py --ip "$lidar_factory_ip" --set "$lidar_ip"
