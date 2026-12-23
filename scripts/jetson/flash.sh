#!/usr/bin/env bash
# Flash JetPack 7.2.1 on the Jetson's NVMe. ERASES the NVMe and the boot firmware.
# On an x86 PC with Ubuntu 22.04 or 20.04, never a Mac: bash scripts/jetson/flash.sh [WORK_FOLDER]   (default ~/jetson)
set -euo pipefail

work=${1:-$HOME/jetson}
base=https://developer.nvidia.com/downloads/embedded/L4T/r39_Release_v2.1/release
bsp=Jetson_Linux_R39.2.1_aarch64.tbz2
rootfs=Tegra_Linux_Sample-Root-Filesystem_R39.2.1_aarch64.tbz2
# SHA1 from NVIDIA's release_sha_hashes.txt, next to the files.
bsp_sha=8fe9a3ac9a98550b6077df450441599141ba47fb
rootfs_sha=9a991a4f94b09304d10a73c89da7d5feae11c303

die() { echo "flash.sh: $*" >&2; exit 1; }
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
good() { [ -f "$1" ] && echo "$2  $1" | sha1sum -c --status; }

fetch() {
    good "$1" "$2" || curl -fL -C - -O "$base/$1" || die "download failed: run it again to continue"
    good "$1" "$2" || die "$work/$1 does not match NVIDIA's hash: delete it and run again"
}

[ "$(uname -sm)" = "Linux x86_64" ] || die "this needs an x86 PC with Ubuntu, not $(uname -sm)"
[ "$(id -u)" != 0 ] || die "run it as your normal user: it asks for sudo when needed"
# shellcheck source=/dev/null
version=$(. /etc/os-release && echo "${ID:-} ${VERSION_ID:-}")
case $version in "ubuntu 22.04" | "ubuntu 20.04") ;; *) die "NVIDIA supports Ubuntu 22.04 and 20.04 here, this is $version" ;; esac

mkdir -p "$work"
cd "$work"

if [ ! -e Linux_for_Tegra/.f1tenth_ready ]; then
    [ ! -e Linux_for_Tegra ] || die "$work/Linux_for_Tegra was not prepared to the end by this script. Delete it, then run again: sudo rm -rf '$work/Linux_for_Tegra'"
    free=$(df --output=avail -BG . | tail -n 1 | tr -dc 0-9)
    [ "$free" -ge 60 ] || die "$free GB free in $work, 60 needed"

    step "Password of the Jetson's user 'jetson'"
    read -rsp "New password: " password; echo
    read -rsp "Again: " again; echo
    [ -n "$password" ] && [ "$password" = "$again" ] || die "empty, or the two do not match"

    step "Download (3.3 GB)"
    fetch "$bsp" "$bsp_sha"
    fetch "$rootfs" "$rootfs_sha"

    step "Prepare the system"
    tar xf "$bsp"
    sudo tar xpf "$rootfs" -C Linux_for_Tegra/rootfs/
    (
        cd Linux_for_Tegra
        sudo ./tools/l4t_flash_prerequisites.sh
        sudo ./apply_binaries.sh
        # Creates the user here, so the first boot needs no screen.
        # The password goes through stdin: sudo writes its arguments to the system log.
        # shellcheck disable=SC2016  # expanded by the inner shell
        printf '%s\n' "$password" | sudo bash -c 'IFS= read -r p
            exec ./tools/l4t_create_default_user.sh -u jetson -p "$p" -n f1tenth --accept-license'
    )
    touch Linux_for_Tegra/.f1tenth_ready
fi

step "Recovery mode"
if ! lsusb -d 0955:7523 >/dev/null; then
    cat <<'T'
1. Unplug the Jetson's power.
2. Put a jumper on FC REC and GND (labelled, on the pin row under the module).
3. Connect its USB-C port to this PC, then its power.
Waiting for it (Ctrl+C stops). If this stays: 'lsusb | grep 0955' showing 0955:7020 means
it booted normally, so the jumper makes no contact; nothing at all means the cable carries no data.
T
    until lsusb -d 0955:7523 >/dev/null; do sleep 2; done
fi
echo "Found."

step "Flash"
echo "This erases the Jetson's NVMe and boot firmware. Do not touch the cable until it ends."
read -rp "Type ERASE to go on: " answer
[ "$answer" = ERASE ] || die "nothing was flashed"
cd Linux_for_Tegra
sudo ./l4t_initrd_flash.sh --erase-all jetson-orin-nano-devkit-super internal 2>&1 | tee "$work/flash.log"
grep -q 'Flash is successful' "$work/flash.log" || die "no 'Flash is successful' in $work/flash.log"

cat <<'T'

Flashed. Unplug the power, REMOVE THE JUMPER, power on and wait 2 minutes.
Then follow docs/software/jetson.md, "A new Jetson, from scratch", step 2.
T
