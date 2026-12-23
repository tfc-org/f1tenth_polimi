# shellcheck shell=bash
# Sourced by usb.sh, setup.sh and check.sh.
ROOT=${ROOT:-}   # only the test sets it
reboot_flag=$ROOT/run/f1tenth-reboot   # /run is emptied at every boot

# The newest installed kernel, which boots next: an upgrade deletes the running one's modules.
next_kernel() { find "$ROOT/lib/modules" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V | tail -n 1; }

reboot_pending() { [ -e "$reboot_flag" ] || [ "$(uname -r)" != "$(next_kernel)" ]; }
