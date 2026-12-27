#!/usr/bin/env bash
# Brings the Jetson's clone of the repo to GitHub's main and builds it in the jet container. Run it from the laptop, with: make jet-sync
set -euo pipefail

repo=$HOME/f1tenth_polimi
# Anyone can read our repos: a login question means something is wrong, and no login may be saved on a shared Jetson.
export GIT_TERMINAL_PROMPT=0

die() { echo "jet-sync: $*" >&2; exit 1; }

if [ ! -e "$repo/.git" ]; then
    echo "jet-sync: no clone in $repo, so only the scripts were copied."
    exit 0
fi
cd "$repo"

branch=$(git symbolic-ref --short -q HEAD || echo "no branch")
[ "$branch" = main ] || die "$repo is on '$branch', not main: code not updated"

before=$(git rev-parse HEAD)
# Not recursive: that would also fetch docs/Latex_Templates, which is private.
git pull --ff-only --no-recurse-submodules origin main ||
    die "code not updated, see above. If it names changed files, put them aside on the Jetson: cd $repo && git stash -u"
git submodule update --recursive -- ros2_ws/src/f1tenth_system ros2_ws/src/f1tenth_gym_ros ||
    die "the submodules were not updated, see above"

if ! git diff --quiet "$before" HEAD -- docker docker-compose.yaml .env.example; then
    echo "jet-sync: Docker files changed. What to do: docs/software/docker.md, Rebuild"
fi

container=$(docker ps -q --filter label=com.docker.compose.service=jet | head -n 1) || die "code updated, not built: see above"
[ -n "$container" ] || die "code updated, not built: the jet container is not running. On the Jetson, in $repo: docker compose up -d jet. Then make jet-sync again"
docker exec "$container" bash -c 'source /etc/bashrc_polimi && cb' || die "code updated, but the build failed: see above"
echo "jet-sync: the Jetson is at $(git log -1 --format='%h %s')"
