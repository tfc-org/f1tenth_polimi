# Jetson: connect, set up, flash

The car's Jetson (Yahboom "SUB" kit, Orin Nano Super 8 GB) runs JetPack 7.2.2: Jetson Linux 39.2.2, Ubuntu 24.04. This page covers the system under the containers: reaching it over USB-C, giving it internet, its permanent USB fixes, the LiDAR's address, and [setting up a new one from scratch](#a-new-jetson-from-scratch). The containers are in [Docker](docker.md#car-bringup-jet).

State on 24 December 2026: flashed, upgraded, reached from a Mac over USB-C, Docker with the NVIDIA runtime installed, LiDAR and camera connected. The `jet` container runs. `nvidia-jetpack` (CUDA) is not installed yet.

## Every day

Connect the Jetson's USB-C port to the laptop and power the Jetson with its own supply (USB-C carries data only). From the repo, on the laptop:

| Command | Does |
|---|---|
| `make jet-ssh` | Opens a shell on the Jetson and shares the laptop's internet with it, for as long as it stays open |
| `make jet-key` | Logs in with an SSH key from now on, instead of the password |
| `make jet-forget` | Forgets the Jetson's saved SSH identity. Only after a flash, or for a new Jetson |
| `make jet-clock` | Sets the Jetson's clock. Without internet it can restart in 1970, and `apt` and `git` then fail |
| `make jet-sync` | [Copies files](#update-the-car): the scripts, the compose file and `config/car/`. It overwrites `~/Makefile` there: edit it in the repo |
| `make jet-build` | [Builds the car's image](#update-the-car) of one commit, on the laptop. The Jetson can be off |
| `make jet-push` | Copies that image to the Jetson. Starts nothing |
| `make jet-deploy` | Runs an image that is on the Jetson. An older one: that is how to go back |
| `make jet-start` | Starts the car's drivers again on the same image: after a config change, or `jet-stop` |
| `make jet-stop` | Stops them, also after a reboot, until `jet-start` or `jet-deploy` |
| `make jet-status` | Says what works on the running car: nodes, gamepad, sensors and their rates: [Docker](docker.md#is-everything-running-make-jet-status) |
| `make jet-view` | Shows the running car in Foxglove, until `Ctrl+C`. Starts and stops nothing there: [Docker](docker.md#see-the-car-make-jet-view) |
| `make jet-serial` | Logs in over the USB serial port, when SSH does not work |

On the Jetson, from its home:

| Command | Does |
|---|---|
| `make check` | Shows USB, clock, system, Docker, gamepad, LiDAR, disk and internet as `OK` or `FAIL`. Changes nothing |
| `make setup` | Almost everything a Jetson needs: [upgrade, gamepad, USB fixes, Docker, LiDAR address](#3-and-4-set-up). The camera's access rule is [a step by hand](docker.md#orbbec-lidar-and-camera). Safe to repeat, also to upgrade later |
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

### Update the car

The car runs a finished image with our code already built inside. There is no repo, no git and no build on the Jetson. Each command, on the laptop, does one thing:

| Command | Does | Without `SHA` |
|---|---|---|
| `make jet-sync` | Copies [`scripts/jetson/home/`](../../scripts/jetson/home) and `ros2_ws/config/car` from the laptop's folder, as they are, committed or not. The simulator's files, `ros2_ws/config/sim`, stay on the laptop | – |
| `make jet-build SHA=<commit>` | Builds that commit's image in the laptop's Docker | GitHub's latest `main` |
| `make jet-push SHA=<commit>` | Copies it to the Jetson's Docker, only the parts it lacks | The `main` this laptop last saw |
| `make jet-deploy SHA=<commit>` | Runs it, if it is on the Jetson, and lists the images there | The `main` this laptop last saw |
| `make jet-start` | Starts the drivers again on the image that runs, to read a new `config/` | – |

After a merge, all of it. `git pull` first: `jet-sync` copies from your folder, `jet-build` takes GitHub's `main`.

```bash
git pull
make jet-sync jet-build jet-push jet-deploy
```

After an edit in `ros2_ws/config/car` only: `make jet-sync jet-start`.

- **`SHA`** is a commit, or the start of one. On a branch: commit, then `make jet-build SHA=$(git rev-parse HEAD)`. The commit does not have to be pushed, but its `f1tenth_system` commit does.
- **To go back**, or to see what is on the car: `make jet-deploy SHA=<older commit>`. With one that is not there it changes nothing and shows the list:

  ```text
    SHA      BUILT             COMMIT
    c075f55  2026-12-27 11:58  feat(jetson): the car runs a finished image   <- running
  ```

- **Only `jet-build` asks GitHub**, so the other two mean the same `main` as the build before them, and work offline (the first `jet-push` on a laptop downloads a small registry image). `jet-build` needs internet for the drivers.
- **`config/` belongs to no commit:** going back does not change it.
- **Size:** the first image is about 560 MB. After that, a code edit sends about 4 MB, and a new apt package or a changed `car` stage most of the image again.
- **Old images are never deleted.** On the Jetson: `docker rmi f1tenth_car:<full sha>` (`docker image ls f1tenth_car`). The same on the laptop.

In `~/f1tenth` on the Jetson:

| Path | What it is |
|---|---|
| `docker-compose.yaml` | How the two containers run. Edit it in the repo |
| `config/car/` | `ros2_ws/config/car`. Can be edited there, to tune: nodes read it when they start. `jet-sync` replaces it, but first saves an edited `config/` as `config.<date>` and shows the difference |
| `runs/` | What the nodes record. Never touched. A shell in the container opens here (`~/ws/runs`), so `ros2 bag record` lands here |
| `maps/` | The maps made on the car. Never touched. To save one by hand, give the full path, `~/ws/maps/<name>`: a shell opens in `runs/` |
| `.env` | `SHA`, the image to run, set by `jet-deploy`; `ZENOH_LAPTOP_LINK` and `ROS_DOMAIN_ID`, set by hand. The first `jet-sync` copies it from `~/f1tenth_polimi`, if that has one |

**Save only in `config/`, `runs/` and `maps/`.** Every `jet-deploy` makes a new container, and a file anywhere else in the old one is deleted.

`docker compose up -d` in that folder runs the same image as the last `jet-deploy`, without its checks. After a reboot both containers start by themselves, `bringup` only if it was not stopped.

| Case | What it does |
|---|---|
| `jet-build`: the commit is from before the car had an image (27 December 2026) | Stops: it has none to build |
| `jet-build`: the code does not build | Stops. The car is not involved |
| `jet-push`: the image is not built, or the connection drops | Stops. What the car runs does not change |
| `jet-push`: the Jetson's user is not `jetson`, 1000, 1000 | Stops: the image is built for that one |
| `jet-deploy`: something started by hand runs in `jet` (a driver, a node, a recording) | Stops and names it. The restart would kill it. The bringup is restarted without asking |
| `jet-deploy`, `jet-start`: the bringup does not run | Stops, shows its log; `jet-deploy` also says how to go back. The image stays, and Docker keeps trying: `make jet-stop` ends that |
| `jet-deploy`: an image without a bringup, `08a47d1` or older | The same. `jet` works, the drivers do not start: `make jet-stop` |
| `jet-deploy`: the container does not start, or has no Zenoh router | Stops, shows why and how to go back. A wrong `ZENOH_LAPTOP_LINK` in `.env` does this |

- **Intel or AMD laptop:** the build is emulated and slow (not tested).
- **The clone we used before**, `~/f1tenth_polimi` on the Jetson: the new container takes the place of its container. It is not deleted. Save its `ros2_ws/runs` first if you need them, then remove it by hand. Until then, `docker compose up -d jet` in it goes back to the old way, if nobody ran `git pull` there: `main` has no `jet` service anymore.
- **Never save a GitHub login on the Jetson:** the team shares its user, which has `sudo`.
- Tested on 27 December 2026 against a stand-in Jetson (Ubuntu 24.04 with its own Docker, over SSH), not yet on the car.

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

`make lidar`, which `make setup` includes ([`lidar.sh`](../../scripts/jetson/home/jetson/lidar.sh)), gives the LiDAR `192.168.213.100` and the Jetson's Ethernet port `192.168.213.10`. Why these: [LiDAR, Network](../hardware/electronics/lidar_sl450.md#network). Stop the LiDAR's driver first: `make jet-stop`, on the laptop.

| Case | What it does |
|---|---|
| LiDAR already at `192.168.213.100` | Only checks that it answers |
| New LiDAR, at the factory's `192.168.1.100` | Changes its address, saves it, restarts it and waits for it: up to a minute |
| Nothing on the Ethernet port | Sets the Jetson's side and says to run `make lidar` again with the LiDAR connected |
| Cable in, but no LiDAR answers | Stops and says so. `make setup` goes on: `make check` shows it |
| The Ethernet port is the Jetson's internet | Stops, changes nothing |

From then on the Ethernet port belongs to the LiDAR, also after a reboot. To use it for internet once: `sudo nmcli con up "Wired connection 1"` (the name is in `nmcli con`), and `sudo nmcli con up lidar` to go back.

To read the LiDAR's model, serial, firmware and address, with the driver stopped: `python3 ~/jetson/lidar_ip.py --ip 192.168.213.100`.

## The gamepad

Plug in the dongle and switch the pad on. Ours, an 8BitDo Ultimate 2C, needs no driver to be installed, only the two fixes below: the kernel's `xpad` takes it, and `lsusb` shows `2dc8:310a` (`2dc8:301c`, named `IDLE`, while the pad is off).

- **Access:** Linux gives input devices to the group `input` only. The car's container runs as `jetson`, which is not in it, so `joy_node` found no gamepad. `make setup` installs [`99-gamepad.rules`](../../scripts/jetson/home/jetson/99-gamepad.rules), which gives gamepads to `plugdev`, a group `jetson` has in the image. Keyboards and mice stay closed.
- **Buttons:** the dongle sends no buttons or sticks until the computer sends it the Xbox 360 "player LED" command. NVIDIA builds `xpad` without `CONFIG_JOYSTICK_XPAD_LEDS`, so it never does. The same rule runs [`gamepad_wake.py`](../../scripts/jetson/home/jetson/gamepad_wake.py), which sends it each time the pad switches on (also at boot). `make setup` installs it as root's copy in `/usr/local/sbin`. The driver is reconnected for a moment, so the pad appears twice in `dmesg`.
- **Another gamepad:** it needs [its own file](driving.md#add-a-gamepad), or the car ignores it. The buttons fix is for `2dc8:310a` only. Access works for any.
- **After the first install:** `make jet-start`, on the laptop.
- **To check:** `make check` says `OK Gamepad access` and `OK Gamepad buttons`, and `make jet-status`, with the pad on, `OK Gamepad`. That last one only means the pad is connected, not that its buttons arrive: `ros2 topic echo /joy` shows them, and `/joy_raw` before they are converted.
- What the buttons do: [Driving](driving.md#gamepad).

## Ports and power

| Port | What to know |
|---|---|
| DC jack | 9–20 V, 5.5×2.5 mm plug, centre positive, 3.5 A max on NVIDIA's board. We use 19 V: the kit's own supply, or J7 of the [powerboard](../hardware/electronics/powerboard.md) on the car |
| USB-C | Data only, always a device. It does not power the Jetson |
| USB-A (4) | VESC, camera and the gamepad's dongle, one left |
| Ethernet | One port, for the [LiDAR](#the-lidars-address) |
| DisplayPort | The only video output, no HDMI: an HDMI screen needs an active DP to HDMI adapter. The BOM's dummy plug only fakes a screen for graphical sessions without one (VNC, RViz) |
| Two PoE headers, behind the RJ45 and behind the DC jack | Keep them empty. They only receive power, so the Ethernet port puts none on the LiDAR |
| Wi-Fi card | M.2 Key E. Its antennas are not found yet: [wiring and power, P09](../hardware/electronics/wiring_issues.md#p09-wi-fi-and-antennas-the-superbat-antennas-do-not-fit) |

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
| `LiDAR network` in `make check` has no answer | Is the LiDAR powered, and its cable in? [Its LED](../hardware/electronics/lidar_sl450.md#led) shows a missing network link. A new LiDAR: `make lidar` |
| `make jet-status` says `FAIL Gamepad` with the pad on | [Gamepad](#the-gamepad): `make check`, then `make setup` if it says `FAIL Gamepad access`. If it says `OK`, `docker compose logs bringup \| grep joy_remap` says why the pad is [ignored](driving.md#button-and-axis-numbers) |
| `OK Gamepad`, but the buttons do nothing | [Its dongle](#the-gamepad) was not woken: `make check`, then `make setup` if it says `FAIL Gamepad buttons`. Otherwise `journalctl -b -u systemd-udevd` shows why the script failed |
| `make check` says `FAIL Reboot` | An update or a USB fix waits for it: `sudo reboot` |
| The password is refused | Boot with a DisplayPort screen, or flash again |

## A new Jetson, from scratch

The whole path from an empty Jetson to one that is ready for the `jet` image. Everything is a script; each can be run again if it stops.

| Step | Where | Command | Does |
|---|---|---|---|
| 1 | x86 PC with Ubuntu | `bash scripts/jetson/flash.sh` | Installs JetPack 7.2.1 and creates the user `jetson` |
| 2 | Same PC | `make jet-key`, `make jet-clock`, `make jet-sync`, `make jet-ssh` | Logs in with a key, sets the clock, copies the scripts, shares the internet |
| 3 | Jetson | `make setup`, `sudo reboot` | Upgrades all packages (this brings JetPack 7.2.2) and installs the USB fixes |
| 4 | Jetson, in a new `make jet-ssh` | `make setup` again | Installs Docker with the NVIDIA runtime, sets the [LiDAR's address](#the-lidars-address), then runs `make check` |
| 5 | Laptop | `make jet-build jet-push jet-deploy` | Builds the car's image and [starts it](#update-the-car) |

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
| Opens the gamepad to the car's container and wakes its buttons | A udev rule and a script, see [the gamepad](#the-gamepad) | Before the upgrade, so it is in place also offline or if you answer `n` |
| Upgrades all packages | Shows the size and asks; downloads everything, then installs. Keeps config files changed by hand. Stops if NVIDIA's system packages would be removed | The install does not need the internet, which goes through the USB link it may cut |
| USB fixes | `make usb`, see [below](#the-usb-fixes) | After the upgrade, because the upgrade resets them |
| Stops for a reboot | Only if a new kernel or a changed fix waits for one | The upgrade deletes the running kernel's modules, and Docker needs them |
| Docker | `docker.io`, `docker-compose-v2`, `nvidia-container-toolkit`; the NVIDIA runtime in `/etc/docker/daemon.json`; `jetson` in the `docker` group | The car's container uses `runtime: nvidia`. The `docker` group gives root-level control: `jetson` has `sudo` anyway |
| LiDAR address | [`make lidar`](#the-lidars-address) | Last, because the LiDAR is often not connected yet |

- If you answer `n`, or something fails, it stops and says so. Nothing after that point is done.
- On a Jetson that is already set up, it upgrades what is new and changes nothing else.
- **The camera needs one more step, by hand:** its udev rule, copied out of the car's image, so after the image is on the Jetson: [Docker](docker.md#orbbec-lidar-and-camera).
- Not included: `nvidia-jetpack` (CUDA) and [the car's image](#update-the-car). Run `make setup` before you install `nvidia-jetpack`, so that the block is in place.

### Why `docker.io`, and NVIDIA's installer blocked

We use Ubuntu's `docker.io`, not Docker's own `docker-ce`: it needs no extra package source or key, and the NVIDIA runtime works with it. Switch only if something needs a newer Docker than Ubuntu's.

`nvidia-jetpack` includes `nvidia-container`, which starts `nv-install-docker.service` each time it is installed or updated. That service removes `docker.io`, `docker-compose-v2`, `containerd` and `runc`, then downloads `docker-ce`. It does not use the laptop's internet. On our Jetson, on 23 December 2026, it removed Docker and never installed the other one. Images and containers stayed in `/var/lib/docker`.

- `make setup` installs [`nv-install-docker.conf`](../../scripts/jetson/home/jetson/nv-install-docker.conf), which makes systemd skip the service. It works before `nvidia-jetpack` is there, and stays through its updates.
- **Do not `mask` the service** instead: `nvidia-container` starts it while it installs, so its installation then fails.
- To check: `cat /etc/systemd/system/nv-install-docker.service.d/f1tenth.conf` shows `ConditionPathExists=!/`.
- Tested with NVIDIA's real package (7.2.2-b56) in a container with systemd, not yet on a new Jetson.

## Changing the scripts

`make test` runs all of these, with the rest of the repo's tests. One by one:

`scripts/jetson/test.sh` runs `setup.sh`, `usb.sh`, `lidar.sh`, `sync.sh`, `deploy.sh`, `start.sh`, `apt.sh` and `check.sh` against a fake Jetson, and `flash.sh` against a fake PC. On a Mac, from the repo root:

```bash
docker run --rm -v "$PWD/scripts/jetson:/t:ro" ubuntu:22.04 bash /t/test.sh
```

`lidar_ip.py`, against a fake LiDAR:

```bash
uv run --no-project --with pytest python -m pytest scripts/jetson/test_lidar_ip.py -q
```

`build.sh`, `push.sh`, `view.sh` and what `make jet-sync` sends, with real git repos and a fake Docker and SSH:

```bash
bash scripts/jetson/test_laptop.sh
```

They do not cover the udev rules and `gamepad_wake.py` themselves, the service, real packages, a real flash, a real image build or its transfer. After changing a script, `make jet-sync`, then `make setup` and `make check` on the Jetson; after changing the USB rule or the service, also `sudo reboot` in between.
