#!/usr/bin/env bash
# The USB-C fixes that let a Mac reach the Jetson over the cable: usb.sh setup | undo (as root).
# Never restarts the USB network: that would cut the SSH session running this. A reboot applies the change.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
# shellcheck source=common.sh
. "$here/common.sh"
rule=99-usbc-device-only.rules
unit=usb1-up.service
rules_dir=$ROOT/etc/udev/rules.d
units_dir=$ROOT/etc/systemd/system
conf=$ROOT/opt/nvidia/l4t-usb-device-mode/nv-l4t-usb-device-mode-config.sh

die() { echo "usb.sh: $*" >&2; exit 1; }

# set_net FROM TO, e.g. set_net ncm ecm
set_net() {
    sed -i -e "s/^ecm_ncm_name=${1^^}\$/ecm_ncm_name=${2^^}/" -e "s/^ecm_ncm=$1\$/ecm_ncm=$2/" "$conf"
    if ! grep -qx "ecm_ncm_name=${2^^}" "$conf" || ! grep -qx "ecm_ncm=$2" "$conf"; then
        die "$conf has no ecm_ncm lines to switch to $2: NVIDIA changed the file, look at it by hand"
    fi
}

# What is installed now, to tell whether a run changed anything.
state() { { cat "$conf" "$rules_dir/$rule" "$units_dir/$unit" 2>/dev/null || true; } | sha1sum; }

[ -n "$ROOT" ] || [ "$(id -u)" = 0 ] || die "run it with sudo (make usb does)"
[ -f "$conf" ] || die "$conf is missing: not a Jetson with JetPack 7"
before=$(state)

case "${1:-}" in
setup)
    # The serial login lives in the same USB gadget: if ECM is missing, the gadget fails and takes it down too.
    kernel=$(next_kernel)
    modinfo -k "$kernel" usb_f_ecm >/dev/null 2>&1 || die "kernel ${kernel:-(none found)} has no usb_f_ecm module: nothing changed"
    set_net ncm ecm
    install -D -m 644 "$here/$rule" "$rules_dir/$rule"
    install -D -m 644 "$here/$unit" "$units_dir/$unit"
    systemctl daemon-reload
    systemctl enable "$unit"
    if [ "$(state)" = "$before" ]; then echo "USB fixes already in place."
    else
        touch "$reboot_flag"
        echo "USB fixes installed. Apply them with: sudo reboot   (then: make check)"
    fi
    ;;
undo)
    set_net ecm ncm
    if [ -e "$units_dir/$unit" ]; then systemctl disable "$unit"; fi
    rm -f "$rules_dir/$rule" "$units_dir/$unit"
    systemctl daemon-reload
    touch "$reboot_flag"
    echo "USB fixes removed from the next reboot. SSH from a Mac over the cable then stops:"
    echo "get back in with a USB-A to USB-C cable and 'make jet-serial' on the Mac."
    ;;
*) die "usage: usb.sh setup | undo" ;;
esac
