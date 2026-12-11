#!/bin/bash
# The compose service for this machine: jet on the car's Jetson, arm on Apple Silicon, x86 elsewhere.
# The argument is a root to look under (default /).
root="${1:-}"
if [ -e "$root/etc/nv_tegra_release" ] || grep -qs 'Jetson' "$root/proc/device-tree/model"; then
    echo jet
else
    case "$(uname -m)" in
        arm64 | aarch64) echo arm ;;
        *) echo x86 ;;
    esac
fi
