# The Jetson's ~/Makefile. Edit it in the repo (scripts/jetson/home) and copy it over with: make jet-sync
SHELL := /bin/bash
.DEFAULT_GOAL := help

PKG ?=
PROXY_PORT ?= 1080
export PROXY_PORT

.PHONY: help check setup usb undo lidar update install

help: ## Show this help
	@printf "\n\033[1mF1tenth PoliMI: Jetson\033[0m\n\n"
	@printf "Usage: \033[36mmake <target>\033[0m [VAR=value]\n"
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@/ {printf "\n\033[1m%s\033[0m\n", substr($$0, 5)} \
		/^[a-z]+:.*## / {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@printf "\n\033[1mVariables\033[0m\n"
	@printf "  \033[33m%-10s\033[0m %-6s %s\n" \
		PKG "$(PKG)" "install: packages, e.g. PKG=\"docker.io jq\"" \
		PROXY_PORT "$(PROXY_PORT)" "all but usb, undo, lidar: port of the Mac's internet, as in make jet-ssh"
	@printf "\n"

##@ Setup

check: ## Show the state of USB, clock, system, Docker, LiDAR and internet (changes nothing)
	@bash jetson/check.sh

setup: ## Everything: upgrade all packages, USB fixes, Docker, LiDAR address; run it again after the reboot it asks for
	sudo PROXY_PORT=$(PROXY_PORT) bash jetson/setup.sh

usb: ## Only the USB fixes, works offline; then reboot by hand (safe to repeat)
	sudo bash jetson/usb.sh setup

undo: ## Remove the USB fixes (SSH from a Mac over the cable stops at the next reboot)
	sudo bash jetson/usb.sh undo

lidar: ## Only the LiDAR's fixed address, with the LiDAR connected and its driver stopped (safe to repeat)
	sudo bash jetson/lidar.sh

##@ Packages (through the Mac when make jet-ssh is open)

update: ## Refresh apt's package lists; upgrades nothing
	@bash jetson/apt.sh update

install: ## Install packages, showing the download size first [PKG]
	@bash jetson/apt.sh install $(PKG)
