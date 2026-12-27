# Jetson: connect, set up, flash

The car's Jetson (Yahboom "SUB" kit, Orin Nano Super 8 GB) runs JetPack 7.2.2: Jetson Linux 39.2.2, Ubuntu 24.04. This page covers the system under the containers: reaching it over USB-C, giving it internet, its permanent USB fixes, the LiDAR's address, and [setting up a new one from scratch](#a-new-jetson-from-scratch). The `jet` container is in [Docker](docker.md#car-bringup-jet).

State on 24 December 2026: flashed, upgraded, reached from a Mac over USB-C, Docker with the NVIDIA runtime installed, LiDAR connected. The `jet` container runs and the workspace builds in it. `nvidia-jetpack` (CUDA) is not installed yet.

## Every day

Connect the Jetson's USB-C port to the laptop and power the Jetson with its own supply (USB-C carries data only). From the repo, on the laptop:

| Command | Does |
|---|---|
| `make jet-ssh` | Opens a shell on the Jetson and shares the laptop's internet with it, for as long as it stays open |
| `make jet-key` | Logs in with an SSH key from now on, instead of the password |
| `make jet-forget` | Forgets the Jetson's saved SSH identity. Only after a flash, or for a new Jetson |
| `make jet-clock` | Sets the Jetson's clock. Without internet it can restart in 1970, and `apt` and `git` then fail |
| `make jet-sync` | [Updates the Jetson](#update-the-code): its scripts, its clone of the repo, the build. It overwrites `~/Makefile` there: edit it in the repo |
| `make jet-view` | Shows the LiDAR and the camera in Foxglove, until `Ctrl+C`: [Docker](docker.md#see-the-sensors-make-jet-view) |
| `make jet-serial` | Logs in over the USB serial port, when SSH does not work |

On the Jetson, from its home:

| Command | Does |
|---|---|
| `make check` | Shows USB, clock, system, Docker, LiDAR, disk and internet as `OK` or `FAIL`. Changes nothing |
| `make setup` | Everything a Jetson needs: [upgrade, USB fixes, Docker, LiDAR address](#3-and-4-set-up). Safe to repeat, also to upgrade later |
| `make usb` | Only the [USB fixes](#the-usb-fixes), without internet. Then `sudo reboot` |
| `make lidar` | Only the [LiDAR's fixed address](#the-lidars-address), on both sides. Without internet |
| `make update` | Refreshes `apt`'s package lists. Upgrades nothing |
| `make install PKG="name ..."` | Installs packages, showing the download size before it asks |
| `make undo` | Removes the USB fixes. SSH from a Mac over the cable stops at the next reboot |

- The Jetson is `jetson@192.168.55.1` on the cable. Over Wi-Fi or Ethernet set `JET_HOST`, once in `local.mk` or per command: `make jet-ssh JET_HOST=jetson@192.168.1.50`.
- The password is not in the repo: ask the team. To stop typing it, use a key, once per laptop. `jet-key` makes it if it is missing:

  ```bash
  echo 'JET_KEY ?= $(HOME)/.ssh/f1tenth_jetson' >> local.mk
  make jet-key
  ```

  `sudo` on the Jetson still asks for the password. After a flash, run `make jet-forget`, then `make jet-key` again.
- No setting changes on the laptop. SSH adds the Jetson to `~/.ssh/known_hosts`.

### How the internet sharing works

`make jet-ssh` runs `ssh -R 1080`: port 1080 on the Jetson becomes a SOCKS proxy that goes out through the laptop, over whatever network the laptop uses.

- `make setup`, `make update` and `make install` use it when it is open, and the Jetson's own connection otherwise.
- `curl` and `git` use it inside the `make jet-ssh` shell, through `ALL_PROXY`. Plain `sudo apt` does not, and fails with `Temporary failure resolving`: use the targets.
- Only web ports (80 and 443) are open through it, so programs on the Jetson cannot reach the rest of the laptop or its network. Web servers on the laptop or its network stay reachable while the shell is open. `git` works over HTTPS, not SSH.
- `ping` never works through it, and Docker needs its own proxy settings (not set up yet).
- A second `make jet-ssh` warns that port 1080 is taken. It still works, through the first one: closing the first cuts the internet for both.
- On a phone hotspot, read the size before answering `apt`.
- **To upgrade, use `make setup`, not `apt upgrade`:** an upgrade can replace NVIDIA's kernel, boot and USB files, and `make setup` puts the USB fixes back before the reboot.

### Update the code

`make jet-sync`, on the laptop, in this order:

1. Copies [`scripts/jetson/home/`](../../scripts/jetson/home) from the laptop's checkout to the Jetson's home.
2. Brings `~/f1tenth_polimi` on the Jetson to GitHub's `main`, with its submodules, through the laptop's internet. Work that is not merged does not get there.
3. Builds the workspace in the `jet` container (`cb`). It says so if the Docker files changed: [Rebuild](docker.md#rebuild).

| Case | What it does |
|---|---|
| No clone in `~/f1tenth_polimi`, as on a new Jetson | Copies the scripts and says so. To clone, in `make jet-ssh`: `git clone https://github.com/tfc-org/f1tenth_polimi.git`, then `cd f1tenth_polimi && git submodule update --init --recursive` |
| Files edited on the Jetson that `main` also changes | Stops before changing the code and lists them. `git stash -u` there puts them aside |
| The clone is on another branch | Stops, code not updated |
| The `jet` container is not running | Updates the code, does not build, and says how to start it |

**Never save a GitHub login on the Jetson:** the team shares its user, which has `sudo`. None is needed, because our repos are public. Only `docs/Latex_Templates` is private: a plain `git pull` may ask for a login because of it. Press `Ctrl+C` and use `make jet-sync`.

## The USB fixes

Two problems on JetPack 7.2.1, both fixed by `make usb`, which `make setup` includes ([`usb.sh`](../../scripts/jetson/home/jetson/usb.sh)):

| Problem | Cause | Fix |
|---|---|---|
| USB-C to USB-C: sometimes neither side shows up | Both ports can be host or device, and the pick is [random](https://forums.developer.nvidia.com/t/how-to-force-agx-orin-devkit-into-device-usb-mode-on-j40/254077). With the Jetson as host there is no `192.168.55.1` | A udev rule locks the Type-C chip (`fusb301`) to device |
| A Mac sees "Linux for Tegra", but its network stays `inactive` | The Jetson offers two USB networks. Macs use the second one, `usb1`, and nothing turns it on. [Others see it too](https://forums.developer.nvidia.com/t/jetpack-7-2-1-ssh-connection-issue-with-macos/383426), with no fix from NVIDIA | `usb1-up.service` turns `usb1` on at every boot. NVIDIA's config is also switched from NCM to ECM |

- **ECM may not be needed.** `usb1` was turned on after the switch to ECM, so only the two together are proven.
- **The USB-C port can no longer be a host:** no camera or drive on it. The four USB-A ports can. Recovery mode and flashing are not affected.
- **Sleep undoes the lock:** the driver resets it on wake. A reboot restores it.
- **An NVIDIA package update can reset the config**, as the one to 39.2.2 did: `make check` then says `FAIL USB network type`. Run `make usb` before the reboot, or a Mac may lose SSH.
- `make usb` stops without changing anything if the kernel that boots next has no ECM module: the serial login lives in the same USB gadget and would go down with it.

## The LiDAR's address

`make lidar`, which `make setup` includes ([`lidar.sh`](../../scripts/jetson/home/jetson/lidar.sh)), gives the LiDAR `192.168.213.100` and the Jetson's Ethernet port `192.168.213.10`. Why these: [LiDAR, Network](../../hardware/electronics/lidar_sl450.md#network). Stop the LiDAR's driver first.

| Case | What it does |
|---|---|
| LiDAR already at `192.168.213.100` | Only checks that it answers |
| New LiDAR, at the factory's `192.168.1.100` | Changes its address, saves it, restarts it and waits for it: up to a minute |
| Nothing on the Ethernet port | Sets the Jetson's side and says to run `make lidar` again with the LiDAR connected |
| Cable in, but no LiDAR answers | Stops and says so. `make setup` goes on: `make check` shows it |
| The Ethernet port is the Jetson's internet | Stops, changes nothing |

From then on the Ethernet port belongs to the LiDAR, also after a reboot. To use it for internet once: `sudo nmcli con up "Wired connection 1"` (the name is in `nmcli con`), and `sudo nmcli con up lidar` to go back.

To read the LiDAR's model, serial, firmware and address, with the driver stopped: `python3 ~/jetson/lidar_ip.py --ip 192.168.213.100`.

## Ports and power

| Port | What to know |
|---|---|
| DC jack | 9–20 V, 5.5×2.5 mm plug, centre positive, 3.5 A max on NVIDIA's board. We use 19 V: the kit's own supply, or J7 of the [powerboard](../../hardware/electronics/powerboard.md) on the car |
| USB-C | Data only, always a device. It does not power the Jetson |
| USB-A (4) | VESC, camera and the gamepad's dongle, one left |
| Ethernet | One port, for the [LiDAR](#the-lidars-address) |
| DisplayPort | The only video output, no HDMI: an HDMI screen needs an active DP to HDMI adapter. The BOM's dummy plug only fakes a screen for graphical sessions without one (VNC, RViz) |
| Two PoE headers, behind the RJ45 and behind the DC jack | Keep them empty. They only receive power, so the Ethernet port puts none on the LiDAR |
| Wi-Fi card | M.2 Key E. Its antennas are not found yet: [wiring and power, P09](../../hardware/electronics/wiring_issues.md#p09-wi-fi-and-antennas-the-superbat-antennas-do-not-fit) |

The numbers are from NVIDIA's [carrier board specification](https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf) (SP-11324-001 v1.3). Yahboom publishes none for its own carrier, and says it differs mainly by the power button.

## When it does not connect

| What happens | Do |
|---|---|
| `make jet-ssh` times out | Wait 1–2 minutes after power-on. Then `make jet-serial`, and `make check` on the Jetson |
| `make jet-serial` finds no port | Use a USB-A to USB-C cable (on a Mac, through a hub): the USB-A side is always the host. Check that the cable carries data, and on a Mac allow the accessory if asked |
| `usb1 (Mac link)` fails in `make check` | `sudo systemctl restart usb1-up`, from the serial login |
| `REMOTE HOST IDENTIFICATION HAS CHANGED` | Expected after a flash or with a new Jetson: `make jet-forget`. Otherwise do not: something else is answering at that address. To be sure, compare the fingerprint with `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`, run on the Jetson in `make jet-serial` |
| `Could not get lock /var/lib/apt/lists/lock` | Ubuntu's own refresh is retrying offline: `make update` stops it. Never delete the lock file |
| `docker`: `permission denied` | Log out and in again. If it stays, `make check` |
| `docker: command not found`, after it worked | NVIDIA's installer [removed it](#why-dockerio-and-nvidias-installer-blocked): `make setup` |
| `LiDAR network` in `make check` has no answer | Is the LiDAR powered, and its cable in? [Its LED](../../hardware/electronics/lidar_sl450.md#led) shows a missing network link. A new LiDAR: `make lidar` |
| `make check` says `FAIL Reboot` | An update or a USB fix waits for it: `sudo reboot` |
| The password is refused | Boot with a DisplayPort screen, or flash again |

## A new Jetson, from scratch

The whole path from an empty Jetson to one that is ready for the `jet` image. Everything is a script; each can be run again if it stops.

| Step | Where | Command | Does |
|---|---|---|---|
| 1 | x86 PC with Ubuntu | `bash scripts/jetson/flash.sh` | Installs JetPack 7.2.1 and creates the user `jetson` |
| 2 | Same PC | `make jet-key`, `make jet-clock`, `make jet-sync`, `make jet-ssh` | Logs in with a key, sets the clock, copies the scripts (no clone there yet), shares the internet |
| 3 | Jetson | `make setup`, `sudo reboot` | Upgrades all packages (this brings JetPack 7.2.2) and installs the USB fixes |
| 4 | Jetson, in a new `make jet-ssh` | `make setup` again | Installs Docker with the NVIDIA runtime, sets the [LiDAR's address](#the-lidars-address), then runs `make check` |

**What was tested:** each step was done by hand on our Jetson between 22 and 24 December 2026, and the scripts repeat those commands. `make setup` also ran on our Jetson, but only as a repeat, after everything was in place, and before it had the LiDAR step. `make lidar` ran on it too, with the LiDAR already at its address. `flash.sh`, a first `make setup` and moving a new LiDAR with `make lidar` ran only against fake machines (see [Changing the scripts](#changing-the-scripts)): the next flash is their first real one.

### 1. Flash

It **erases the NVMe and the boot firmware**, so it is not a `make` target, and it asks for the word `ERASE` first. It needs:

- An x86 PC with Ubuntu 22.04 or 20.04 (we used a Surface Laptop 3) and a clone of this repo. A Mac cannot do it.
- About 60 GB free and a 3.3 GB download, checked against [NVIDIA's hashes](https://developer.nvidia.com/downloads/embedded/L4T/r39_Release_v2.1/release/release_sha_hashes.txt).
- A USB-C data cable, a jumper, and the NVMe fitted in the Jetson.

```bash
bash scripts/jetson/flash.sh
```

- It asks for the password of the user `jetson`: choose one and give it to the team. It is not saved in the repo.
- It then waits for the Jetson in recovery mode, and says where the jumper goes.
- It must end with `Flashed.` The log is `~/jetson/flash.log`.
- Unplug the power, **remove the jumper**, power on, and wait 2 minutes.
- The files stay in `~/jetson`. A second Jetson skips the download, and gets the same password and the name `f1tenth`. For another password, delete `~/jetson/Linux_for_Tegra` first (with `sudo`).

### 2. Connect

From the same PC, because a Mac has no network to the Jetson before the USB fixes. Set `JET_KEY` in `local.mk` first ([below](#every-day)), or skip `jet-key` and use the password.

```bash
make jet-key
make jet-clock
make jet-sync
make jet-ssh
```

If SSH says `REMOTE HOST IDENTIFICATION HAS CHANGED`, this PC knew the Jetson before the flash, or another one: `make jet-forget` first.

If there is no connection, use a USB-A to USB-C cable: before the fixes, a USB-C to USB-C cable works only sometimes.

**With only a Mac** (not tested on a fresh flash):

1. Connect with a USB-A to USB-C cable, `make jet-serial`, log in.
2. On the Jetson: `sudo ip link set usb1 master l4tbr0`, then `sudo ip link set usb1 up`. The four commands above should now work.
3. If they do not, switch to ECM by hand in the serial login, reboot, and repeat step 2:

   ```bash
   sudo sed -i -e 's/^ecm_ncm_name=NCM/ecm_ncm_name=ECM/' -e 's/^ecm_ncm=ncm/ecm_ncm=ecm/' /opt/nvidia/l4t-usb-device-mode/nv-l4t-usb-device-mode-config.sh
   ```

### 3 and 4. Set up

Inside `make jet-ssh`, on a good connection: the upgrade was 612 packages and 1.8 GB right after our flash, and Docker is another 86 MB.

```bash
make setup
sudo reboot
```

**Do not cut the power** during the upgrade or this reboot: it may be updating the boot firmware, and the first boot can take several minutes. Then connect again with `make jet-ssh` and finish:

```bash
make setup
```

Connect and power the LiDAR before this second run, or run `make lidar` later.

Log out and in once more, so that `docker` works without `sudo`.

What [`setup.sh`](../../scripts/jetson/home/jetson/setup.sh) does, in this order:

| Part | Detail | Why |
|---|---|---|
| Checks the clock | Stops if it is 1970 | Downloads fail with a wrong date |
| Moves into `tmux` | Installs it if missing | The upgrade can cut the SSH session. Run `make setup` again to get back to it |
| Blocks NVIDIA's Docker installer | A drop-in for `nv-install-docker.service` | It [removes our Docker](#why-dockerio-and-nvidias-installer-blocked). Before the upgrade, which can start it |
| Upgrades all packages | Shows the size and asks; downloads everything, then installs. Keeps config files changed by hand. Stops if NVIDIA's system packages would be removed | The install does not need the internet, which goes through the USB link it may cut |
| USB fixes | `make usb`, see [below](#the-usb-fixes) | After the upgrade, because the upgrade resets them |
| Stops for a reboot | Only if a new kernel or a changed fix waits for one | The upgrade deletes the running kernel's modules, and Docker needs them |
| Docker | `docker.io`, `docker-compose-v2`, `nvidia-container-toolkit`; the NVIDIA runtime in `/etc/docker/daemon.json`; `jetson` in the `docker` group | The `jet` service uses `runtime: nvidia`. The `docker` group gives root-level control: `jetson` has `sudo` anyway |
| LiDAR address | [`make lidar`](#the-lidars-address) | Last, because the LiDAR is often not connected yet |

- If you answer `n`, or something fails, it stops and says so. Nothing after that point is done.
- On a Jetson that is already set up, it upgrades what is new and changes nothing else.
- Not included: `nvidia-jetpack` (CUDA) and the `jet` image. Run `make setup` before you install `nvidia-jetpack`, so that the block is in place.

### Why `docker.io`, and NVIDIA's installer blocked

We use Ubuntu's `docker.io`, not Docker's own `docker-ce`: it needs no extra package source or key, and the NVIDIA runtime works with it. Switch only if something needs a newer Docker than Ubuntu's.

`nvidia-jetpack` includes `nvidia-container`, which starts `nv-install-docker.service` each time it is installed or updated. That service removes `docker.io`, `docker-compose-v2`, `containerd` and `runc`, then downloads `docker-ce`. It does not use the laptop's internet. On our Jetson, on 23 December 2026, it removed Docker and never installed the other one. Images and containers stayed in `/var/lib/docker`.

- `make setup` installs [`nv-install-docker.conf`](../../scripts/jetson/home/jetson/nv-install-docker.conf), which makes systemd skip the service. It works before `nvidia-jetpack` is there, and stays through its updates.
- **Do not `mask` the service** instead: `nvidia-container` starts it while it installs, so its installation then fails.
- To check: `cat /etc/systemd/system/nv-install-docker.service.d/f1tenth.conf` shows `ConditionPathExists=!/`.
- Tested with NVIDIA's real package (7.2.2-b56) in a container with systemd, not yet on a new Jetson.

## Changing the scripts

`scripts/jetson/test.sh` runs `setup.sh`, `usb.sh`, `lidar.sh`, `sensors_view.sh`, `update.sh`, `apt.sh` and `check.sh` against a fake Jetson, and `flash.sh` against a fake PC. On a Mac, from the repo root:

```bash
docker run --rm -v "$PWD/scripts/jetson:/t:ro" ubuntu:22.04 bash /t/test.sh
```

`lidar_ip.py`, against a fake LiDAR:

```bash
uv run --no-project --with pytest python -m pytest scripts/jetson/test_lidar_ip.py -q
```

They do not cover the udev rule, the service, real packages or a real flash. After changing a script, `make jet-sync`, then `make setup` and `make check` on the Jetson; after changing the rule or the service, also `sudo reboot` in between.
