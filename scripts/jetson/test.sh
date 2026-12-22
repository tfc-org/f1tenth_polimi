#!/usr/bin/env bash
# Tests usb.sh and check.sh on a fake Jetson. Needs GNU tools: on a Mac, run it in a container from the repo root:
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
[ -e "$ROOT/has_ecm" ] || { echo "modinfo: ERROR: Module $1 not found." >&2; exit 1; }
S
cat >"$bin/systemctl" <<'S'
#!/bin/bash
unit=${*: -1}
case $1 in
daemon-reload) ;;
enable) [ -e "$ROOT/etc/systemd/system/$unit" ] || exit 1; touch "$ROOT/enabled" ;;
disable) [ -e "$ROOT/etc/systemd/system/$unit" ] || exit 1; rm -f "$ROOT/enabled" ;;
is-enabled) [ -e "$ROOT/enabled" ] ;;
*) exit 1 ;;
esac
S
cat >"$bin/ip" <<'S'
#!/bin/bash
[ -s "$ROOT/link" ] || { echo 'Device "usb1" does not exist.' >&2; exit 1; }
cat "$ROOT/link"
S
chmod +x "$bin"/*

mkdir -p "$(dirname "$conf")" "$(dirname "$fmode")" "$ROOT/etc"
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
touch "$ROOT/has_ecm"
t "check fails before setup" fails check

t "setup" usb setup
t "  ECM is on" grep -qx ecm_ncm=ecm "$conf"
t "  the serial login stays on" grep -qx enable_acm=1 "$conf"
once=$(cat "$conf")
t "setup again" usb setup
t "  changes nothing more" test "$(cat "$conf")" = "$once"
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
t "  so check passes" check

t "undo" usb undo
t "  the config is back to stock" test "$(cat "$conf")" = "$stock"
t "  the rule is gone" fails ls "$ROOT/etc/udev/rules.d/99-usbc-device-only.rules"
t "  the service is gone" fails ls "$ROOT/etc/systemd/system/usb1-up.service"
t "undo again" usb undo
sed -i '/^ecm_ncm/d' "$conf"
t "setup stops if NVIDIA drops the config lines" fails usb setup
echo "all passed"
