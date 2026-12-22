# Jetson: connect, set up, flash

The car's Jetson (Yahboom "SUB" kit, Orin Nano Super 8 GB) runs JetPack 7.2.1: Jetson Linux 39.2.1, Ubuntu 24.04. This page covers the system under the containers: reaching it over USB-C, giving it internet, its permanent USB fixes, and flashing it again. The `jet` container is in [Docker](docker.md#car-bringup-jet).

State on 22 December 2026: flashed, reached from a Mac over USB-C. Docker, `nvidia-jetpack` (CUDA) and the `jet` image are not installed yet.

## Every day

Connect the Jetson's USB-C port to the laptop and power the Jetson with its own supply (USB-C carries data only). From the repo, on the laptop:

| Command | Does |
|---|---|
| `make jet-ssh` | Opens a shell on the Jetson and shares the laptop's internet with it, for as long as it stays open |
| `make jet-clock` | Sets the Jetson's clock. Without internet it can restart in 1970, and `apt` and `git` then fail |
| `make jet-sync` | Copies [`scripts/jetson/home/`](../../scripts/jetson/home) to the Jetson's home. It overwrites `~/Makefile` there: edit it in the repo |
| `make jet-serial` | Logs in over the USB serial port, when SSH does not work |

On the Jetson, from its home:

| Command | Does |
|---|---|
| `make check` | Shows USB, clock, system, disk and internet as `OK` or `FAIL`. Changes nothing |
| `make setup` | Installs the [USB fixes](#the-usb-fixes). Then `sudo reboot`. Safe to repeat |
| `make update` | Refreshes `apt`'s package lists. Upgrades nothing |
| `make install PKG="name ..."` | Installs packages, showing the download size before it asks |
| `make undo` | Removes the USB fixes. SSH from a Mac over the cable stops at the next reboot |

- The Jetson is `jetson@192.168.55.1` on the cable. Over Wi-Fi or Ethernet set `JET_HOST`, once in `local.mk` or per command: `make jet-ssh JET_HOST=jetson@192.168.1.50`.
- The password is not in the repo: ask the team. To stop typing it, use a key, once per laptop:

  ```bash
  ssh-keygen -t ed25519 -f ~/.ssh/f1tenth_jetson
  ssh-copy-id -i ~/.ssh/f1tenth_jetson.pub jetson@192.168.55.1
  echo 'JET_KEY ?= $(HOME)/.ssh/f1tenth_jetson' >> local.mk
  ```

  `sudo` on the Jetson still asks for the password. After a flash, repeat `ssh-copy-id`.
- No setting changes on the laptop. SSH adds the Jetson to `~/.ssh/known_hosts`.

### How the internet sharing works

`make jet-ssh` runs `ssh -R 1080`: port 1080 on the Jetson becomes a SOCKS proxy that goes out through the laptop, over whatever network the laptop uses.

- `make update` and `make install` use it when it is open, and the Jetson's own connection otherwise.
- `curl` and `git` use it inside the `make jet-ssh` shell, through `ALL_PROXY`. Plain `sudo apt` does not: use the two targets.
- Only web ports (80 and 443) are open through it, so programs on the Jetson cannot reach the rest of the laptop or its network. Web servers on the laptop or its network stay reachable while the shell is open. `git` works over HTTPS, not SSH.
- `ping` never works through it, and Docker needs its own proxy settings (not set up yet).
- A second `make jet-ssh` warns that port 1080 is taken. It still works, through the first one: closing the first cuts the internet for both.
- On a phone hotspot, read the size before answering `apt`. `apt upgrade` had 612 packages waiting right after the flash, and can replace NVIDIA's kernel, boot and USB files: run it only on a good connection, then `make check`.

## The USB fixes

Two problems on JetPack 7.2.1, both fixed by `make setup` ([`usb.sh`](../../scripts/jetson/home/jetson/usb.sh)):

| Problem | Cause | Fix |
|---|---|---|
| USB-C to USB-C: sometimes neither side shows up | Both ports can be host or device, and the pick is [random](https://forums.developer.nvidia.com/t/how-to-force-agx-orin-devkit-into-device-usb-mode-on-j40/254077). With the Jetson as host there is no `192.168.55.1` | A udev rule locks the Type-C chip (`fusb301`) to device |
| A Mac sees "Linux for Tegra", but its network stays `inactive` | The Jetson offers two USB networks. Macs use the second one, `usb1`, and nothing turns it on. [Others see it too](https://forums.developer.nvidia.com/t/jetpack-7-2-1-ssh-connection-issue-with-macos/383426), with no fix from NVIDIA | `usb1-up.service` turns `usb1` on at every boot. NVIDIA's config is also switched from NCM to ECM |

- **ECM may not be needed.** `usb1` was turned on after the switch to ECM, so only the two together are proven.
- **The USB-C port can no longer be a host:** no camera or drive on it. The four USB-A ports can. Recovery mode and flashing are not affected.
- **Sleep undoes the lock:** the driver resets it on wake. A reboot restores it.
- **An NVIDIA package update can reset the config:** `make check` then says `FAIL USB network type`. Run `make setup` again and reboot.
- `make setup` stops without changing anything if the kernel has no ECM module: the serial login lives in the same USB gadget and would go down with it.

## When it does not connect

| What happens | Do |
|---|---|
| `make jet-ssh` times out | Wait 1–2 minutes after power-on. Then `make jet-serial`, and `make check` on the Jetson |
| `make jet-serial` finds no port | Use a USB-A to USB-C cable (on a Mac, through a hub): the USB-A side is always the host. Check that the cable carries data, and on a Mac allow the accessory if asked |
| `usb1 (Mac link)` fails in `make check` | `sudo systemctl restart usb1-up`, from the serial login |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | Expected after a flash: `ssh-keygen -R 192.168.55.1` |
| `Could not get lock /var/lib/apt/lists/lock` | Ubuntu's own refresh is retrying offline: `make update` stops it. Never delete the lock file |
| The password is refused | Boot with a DisplayPort screen, or flash again |

## Flash it again

Not a `make` target on purpose: it is rare, and it **erases the NVMe and the boot firmware**. Done once, on 22 December 2026, without a screen.

It needs an x86 PC with Ubuntu 22.04 (NVIDIA's guide for r39.2 names 22.04 and 20.04; we used a Surface Laptop 3), about 60 GB free, a USB-C data cable, a jumper, and the NVMe fitted. A Mac cannot do it.

**1. On the PC**, get `Jetson_Linux_R39.2.1_aarch64.tbz2` and `Tegra_Linux_Sample-Root-Filesystem_R39.2.1_aarch64.tbz2` (3.3 GB in all) and check them against [NVIDIA's hashes](https://developer.nvidia.com/downloads/embedded/L4T/r39_Release_v2.1/release/release_sha_hashes.txt):

```bash
B=https://developer.nvidia.com/downloads/embedded/L4T/r39_Release_v2.1/release
curl -fL -C - -O $B/Jetson_Linux_R39.2.1_aarch64.tbz2
curl -fL -C - -O $B/Tegra_Linux_Sample-Root-Filesystem_R39.2.1_aarch64.tbz2
sha1sum *.tbz2
tar xf Jetson_Linux_R39.2.1_aarch64.tbz2
sudo tar xpf Tegra_Linux_Sample-Root-Filesystem_R39.2.1_aarch64.tbz2 -C Linux_for_Tegra/rootfs/
cd Linux_for_Tegra
sudo ./tools/l4t_flash_prerequisites.sh
sudo ./apply_binaries.sh
sudo ./tools/l4t_create_default_user.sh -u jetson -p '<password>' -n f1tenth --accept-license
```

The last command creates the user, so the first boot needs no screen.

**2. Recovery mode.** Jetson unplugged: jumper on **FC REC** and **GND** (labelled, on the pin row under the module). Connect USB-C to the PC, then the Jetson's power. `lsusb | grep 0955` must show `0955:7523`; `0955:7020` means it booted normally, so the jumper makes no contact.

**3. Flash**, and do not touch the cable until the prompt is back:

```bash
sudo ./l4t_initrd_flash.sh --erase-all jetson-orin-nano-devkit-super internal
```

It ends with `Flash is successful`. Unplug the power, **remove the jumper**, power on.

**4. Put the USB fixes back.** They are gone after a flash, so a Mac has no SSH yet:

1. Connect with a USB-A to USB-C cable, `make jet-serial`, log in.
2. On the Jetson: `sudo ip link set usb1 master l4tbr0`, then `sudo ip link set usb1 up`.
3. On the Mac: `make jet-clock`, `make jet-sync`. On the Jetson: `make setup`, `sudo reboot`, `make check`.

Step 2 is **not tested on a fresh flash**: ours already had ECM on. If the Mac still has no network, switch it by hand in the serial login, reboot, and repeat from step 2:

```bash
sudo sed -i -e 's/^ecm_ncm_name=NCM/ecm_ncm_name=ECM/' -e 's/^ecm_ncm=ncm/ecm_ncm=ecm/' /opt/nvidia/l4t-usb-device-mode/nv-l4t-usb-device-mode-config.sh
```

## Changing the scripts

`scripts/jetson/test.sh` runs `usb.sh` and `check.sh` against a fake Jetson. On a Mac, from the repo root:

```bash
docker run --rm -v "$PWD/scripts/jetson:/t:ro" ubuntu:22.04 bash /t/test.sh
```

It does not cover the udev rule or the service on real hardware: after changing one, `make jet-sync`, then `make setup`, `sudo reboot` and `make check` on the Jetson.
