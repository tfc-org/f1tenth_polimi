SHELL := /bin/bash
.DEFAULT_GOAL := help

# Per-checkout defaults (git-ignored); local.mk.example lists them. Included first, so its values beat the ?= below.
-include local.mk

SERVICE ?= $(shell bash scripts/sim/.utils/service.sh)
MODE ?= standard
MAP ?=
ARGS ?=
POSE ?=
WINDOW ?= 10
FOXGLOVE_PORT ?= 8765
FOXGLOVE ?= 1
JOY_PORT ?= 8770
JOY_ARGS ?=
JET_HOST ?= jetson@192.168.55.1
JET_KEY ?=
JET_PROXY_PORT ?= 1080
SENSORS ?= both
PROFILE ?= 720p30
JET_SERIAL ?= $(firstword $(wildcard /dev/cu.usbmodem* /dev/ttyACM*))
export SERVICE FOXGLOVE_PORT FOXGLOVE JOY_PORT

SIM := scripts/sim
JET_SSH = ssh $(if $(JET_KEY),-i "$(JET_KEY)" -o IdentitiesOnly=yes)
# This computer's internet on the Jetson, web ports only, and the variables that make git and curl use it.
JET_SHARE = -o PermitRemoteOpen='*:80 *:443' -R $(JET_PROXY_PORT)
JET_PROXY = ALL_PROXY=socks5h://127.0.0.1:$(JET_PROXY_PORT) NO_PROXY=localhost,127.0.0.1
PY_IN_CONTAINER = docker compose exec -T $(SERVICE) bash -c 'source /etc/bashrc_polimi && python3 - $(1)'

# ARGS go last: ros2 launch keeps the last value of a repeated argument, so they override the mode's.
SIM_standard = start.real.sh $(MAP) $(ARGS)
SIM_truth = start.real.sh $(MAP) debug_map_to_odom:=truth $(ARGS)
SIM_ideal = start.ideal.sh $(MAP) $(ARGS)

.PHONY: help env setup sim shell teleop joy reset stop stop-volumes pose-rate scan-compare \
	jet-ssh jet-key jet-forget jet-sync jet-clock jet-serial jet-view

help: ## Show this help
	@printf "\n\033[1mF1tenth PoliMI\033[0m\n\n"
	@printf "Usage: \033[36mmake <target>\033[0m [VAR=value]\n"
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@/ {printf "\n\033[1m%s\033[0m\n", substr($$0, 5)} \
		/^[a-z-]+:.*## / {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf "\n\033[1mVariables\033[0m (value in use, then what it does)\n"
	@printf "  \033[33m%-14s\033[0m %-10s %s\n" \
		SERVICE "$(SERVICE)" "all: container to use, arm | x86 | jet; detected from the machine when unset" \
		MODE "$(MODE)" "sim: standard = the car, all imperfections; truth = same, scan on the map; ideal = no imperfections" \
		MAP "$(MAP)" "sim, reset: a map in maps/ (demo_room, levine); empty = spielberg for sim, the running map for reset" \
		ARGS "$(ARGS)" "sim: more launch args, e.g. 'lidar:=sl450'; they go last, so they beat the mode's" \
		POSE "$(POSE)" "reset: 'x y yaw' of the rear axle in sim_world, in m, m, rad; beats MAP" \
		WINDOW "$(WINDOW)" "pose-rate: how long to measure, in s" \
		FOXGLOVE_PORT "$(FOXGLOVE_PORT)" "sim, jet-view: Foxglove port on this computer (sim: the same in the container)" \
		FOXGLOVE "$(FOXGLOVE)" "sim, jet-view: 1 = open Foxglove in the browser at start, 0 = don't" \
		JOY_PORT "$(JOY_PORT)" "sim, joy: UDP port for the gamepad, the same on the host and in the container" \
		JOY_ARGS "$(JOY_ARGS)" "joy: e.g. '--show' to see the pad's numbers, '--axes 0,1,3,2 --buttons ...' to match the car" \
		JET_HOST "$(JET_HOST)" "jet-*: the Jetson, user@address; this default is the USB-C cable" \
		JET_KEY "$(JET_KEY)" "jet-ssh, jet-key, jet-sync, jet-clock, jet-view: SSH private key; empty = ssh's own keys, or the password" \
		JET_PROXY_PORT "$(JET_PROXY_PORT)" "jet-ssh, jet-sync: port on the Jetson that leads to this computer's internet" \
		SENSORS "$(SENSORS)" "jet-view: both, lidar or camera" \
		PROFILE "$(PROFILE)" "jet-view: camera size and rate, 720p30 | 720p60 | 480p60 | 360p90 (compared in docs/software/docker.md)" \
		JET_SERIAL "$(JET_SERIAL)" "jet-serial: the Jetson's serial port; found when unset"
	@printf "\nDefaults for this checkout: local.mk (see local.mk.example). Details: \033[4mscripts/sim/README.md\033[0m, docs/software/simulator.md, docs/software/jetson.md\n\n"

env:
	@test -f .env || { echo ".env missing: cp .env.example .env and set HOST_UID / HOST_GID (git-ignored, so each checkout or worktree needs its own)" >&2; exit 1; }

##@ Setup

setup: ## One-time git setup of a fresh clone (submodules, upstreams, branches)
	bash scripts/setup_git.sh

##@ Simulator

sim: env ## Start the simulator [MODE=standard|truth|ideal, MAP, ARGS]
	@case "$(MODE)" in standard|truth|ideal) ;; \
		*) echo "MODE must be standard (the car, all imperfections), truth (same, scan on the map) or ideal (no imperfections), not '$(MODE)'" >&2; exit 1;; esac
	bash $(SIM)/$(SIM_$(MODE))

shell: env ## Bash in the container, with ROS, the workspace and simcar / cb loaded
	@bash -c 'source $(SIM)/.utils/common.sh && ensure_up && docker compose exec "$$SERVICE" bash'

teleop: env ## Keyboard control of the running simulator (second terminal)
	bash $(SIM)/start.teleop.sh

joy: ## Gamepad on this computer to /joy in the simulator, above the keyboard [JOY_ARGS]
	uv run --no-project --script $(SIM)/joy_bridge.py --port $(JOY_PORT) $(JOY_ARGS)

reset: env ## Put the car back at the start pose and zero /odom [MAP or POSE]
	bash $(SIM)/reset.sh $(or $(POSE),$(MAP))

stop: env ## Stop the simulator and the container
	bash $(SIM)/stop.sh

stop-volumes: env ## Stop and delete the build/install/log volumes (next start rebuilds all)
	bash $(SIM)/stop.sh --volumes

##@ Checks

pose-rate: env ## Measure /ego_racecar/odom rate and distinct poses per second [WINDOW s]
	$(call PY_IN_CONTAINER,$(WINDOW)) < $(SIM)/.utils/pose_rate.py

scan-compare: env ## Compare /scan with the gym's /sim/scan_unused (fails above 1 cm median)
	$(call PY_IN_CONTAINER) < $(SIM)/.utils/scan_compare.py

##@ Jetson (from the laptop, see docs/software/jetson.md)

jet-ssh: ## SSH into the Jetson and share this computer's internet with it while open [JET_HOST]
	$(JET_SSH) -t $(JET_SHARE) $(JET_HOST) '$(JET_PROXY) exec bash -l'

jet-key: ## Log in with an SSH key from now on, made if missing [JET_KEY]
	@test -n "$(JET_KEY)" || { echo "set JET_KEY in local.mk first (see local.mk.example)" >&2; exit 1; }
	@test -f "$(JET_KEY)" || ssh-keygen -t ed25519 -f "$(JET_KEY)"
	ssh-copy-id -i "$(JET_KEY).pub" $(JET_HOST)

jet-forget: ## Forget the Jetson's saved SSH identity: only after a flash, or for a new Jetson [JET_HOST]
	ssh-keygen -R $(lastword $(subst @, ,$(JET_HOST)))

jet-sync: ## Update the Jetson: copy its scripts, bring its clone to GitHub's main, build it (overwrites ~/Makefile there)
	@COPYFILE_DISABLE=1 tar --no-xattrs -C scripts/jetson/home -cf - Makefile jetson | $(JET_SSH) $(JET_SHARE) $(JET_HOST) 'tar -xf - \
		&& echo "Copied. On the Jetson, run: make" \
		&& { command -v make >/dev/null || echo "make is missing there, first run: bash jetson/apt.sh update && bash jetson/apt.sh install make"; } \
		&& $(JET_PROXY) bash jetson/update.sh'

jet-clock: ## Set the Jetson's clock from this computer (it can restart in 1970 without internet)
	$(JET_SSH) -t $(JET_HOST) "sudo date -s @$$(date +%s)"

jet-view: ## Show the car's LiDAR and camera in Foxglove, Ctrl+C stops them [SENSORS=both|lidar|camera, PROFILE]
	@SENSORS="$(SENSORS)" PROFILE="$(PROFILE)" JET_HOST="$(JET_HOST)" bash scripts/jetson/view.sh $(JET_SSH)

jet-serial: ## Log in over the USB serial port, when SSH is down [JET_SERIAL]
	@test -n "$(JET_SERIAL)" || { echo "no serial port found: is the Jetson on, and its USB-C port connected?" >&2; exit 1; }
	@echo "Press Enter for the login prompt. Quit with Ctrl+A, K, Y."
	screen $(JET_SERIAL) 115200
