#!/usr/bin/env bash
# Puts the files that make jet-sync, on the laptop, has just copied to ~/.jet-sync in their places. Restarts nothing.
set -euo pipefail

cd "$HOME"
new=$HOME/.jet-sync
trap 'rm -rf "$new"' EXIT

# New files in place of the old ones, not into them: a script that is running keeps its own.
cp -a --remove-destination "$new/Makefile" "$new/jetson" "$new/f1tenth" .
rm -f jetson/update.sh jetson/sensors_view.sh   # deploy.sh and start.sh took their place

cd f1tenth
mkdir -p config runs maps
if ! diff -r config "$new/config" >/dev/null; then
    if [ -n "$(ls -A config)" ]; then
        old=config.$(date +%F_%H%M%S)
        cp -a config "$old"
        echo "jet-sync: the car had another config. It is saved in ~/f1tenth/$old. What changed:"
        diff -ru "$old" "$new/config" | grep -v '^diff' || true
    fi
    # The files, not the folder: a running container stays tied to this folder, and would see a new one as empty.
    find config -mindepth 1 -delete
    cp -a "$new/config/." config/
fi

# The clone we used before may hold the laptop link's address.
[ -e .env ] || cp "$HOME/f1tenth_polimi/.env" .env 2>/dev/null ||
    printf '# The car'\''s address on a laptop link, for RViz there. Empty: off. Then: docker compose up -d\nZENOH_LAPTOP_LINK=\n' >.env

echo "jet-sync: files copied. What runs on the car did not change. To use the new config: make jet-start"
command -v make >/dev/null || echo "make is missing here, first run: bash jetson/apt.sh update && bash jetson/apt.sh install make"
