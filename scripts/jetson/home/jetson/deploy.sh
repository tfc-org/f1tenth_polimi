#!/usr/bin/env bash
# Runs one of the images that are on the car. Run it from the laptop, with: make jet-deploy [SHA=<commit>]
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
image=f1tenth_car
want=${1:-}

die() { echo "jet-deploy: $*" >&2; exit 1; }

# Running only: Docker cannot look into a container that keeps crashing, and that one must be replaceable.
container() { docker ps -q --filter label=com.docker.compose.service=jet --filter status=running | head -n 1; }

tags() { docker image ls --format '{{.Tag}}' $image; }

running() {
    local id
    id=$(container)
    [ -z "$id" ] || docker inspect -f '{{.Config.Image}}' "$id" | sed -n "s/^$image://p"
}

list() {
    local now built tag title
    now=$(running)
    printf '  %-7s  %-16s  %s\n' SHA BUILT COMMIT
    for tag in $(tags); do
        docker image inspect -f "{{index .Config.Labels \"f1tenth.built\"}}|$tag|{{index .Config.Labels \"f1tenth.title\"}}" "$image:$tag"
    done | sort -r | while IFS='|' read -r built tag title; do
        [ "$tag" != "$now" ] || title+='   <- running'
        printf '  %-7s  %-16s  %s\n' "${tag:0:7}" "$built" "$title"
    done
}

# A restart kills whatever runs in the container, a driver that moves the car included. So anything we do not know stops us.
nothing_runs() {
    local id all programs
    id=$(container)
    [ -n "$id" ] || return 0
    all=$(docker exec "$id" ps -eo args=) || die "cannot see what runs in the container, see above"
    programs=$(grep -vE '^(ps -eo args=|tail -f /dev/null|(/usr)?(/bin/)?-?bash( -[il]+)?|/sbin/docker-init .*|.*<defunct>)$|rmw_zenohd|zenoh_router\.sh|ros2cli\.daemon' <<<"$all" || true)
    [ -z "$programs" ] || die "these programs run in the car's container. Stop them first, nothing was changed:"$'\n'"$programs"
}

# [l]: without it pgrep finds this bash.
router_up() { docker exec "$1" bash -c 'pgrep -f "[l]ib/rmw_zenoh_cpp/rmw_zenohd" && exec 3<>/dev/tcp/127.0.0.1/7447' >/dev/null 2>&1; }

[[ $want =~ ^[0-9a-f]{4,40}$ ]] || die "SHA must be a commit, not '$want'"
cd "$HOME/f1tenth" 2>/dev/null && [ -e docker-compose.yaml ] || die "no ~/f1tenth/docker-compose.yaml on the car. First: make jet-sync"
all=$(tags) || die "Docker does not answer, see above. Right after make setup, log out and in once"
found=$(grep "^$want" <<<"$all" || true)
if [ -z "$found" ]; then
    echo "jet-deploy: ${want:0:7} is not on the car. To send it: make jet-push SHA=${want:0:7}. On the car:" >&2
    list >&2
    exit 1
fi
[ "$(wc -l <<<"$found")" = 1 ] || die "$want is the start of more than one image's sha: give more of it"

exec 9>.lock
flock -n 9 || die "another jet-deploy is at work"
nothing_runs

old=$(running)
if [ -n "$old" ] && [ "$old" != "$found" ]; then back="To go back: make jet-deploy SHA=${old:0:7}"
elif [ -e ../f1tenth_polimi/docker-compose.yaml ]; then back="To go back to the old clone, on the Jetson: cd ~/f1tenth_polimi && docker compose up -d jet"
else back="On the car:"$'\n'"$(list)"; fi

# In .env, so docker compose up -d by hand runs this same image.
# shellcheck disable=SC1003  # $a\ ends the last line, if an edit by hand left it open
sed -i -e '/^SHA=/d' -e '$a\' .env
echo "SHA=$found" >>.env
docker compose up -d --force-recreate jet || die "the container did not start, see above. $back"

for _ in {1..20}; do
    id=$(container)
    # Twice: with a wrong address in .env the router starts, then stops.
    if [ -n "$id" ] && router_up "$id" && sleep 2 && router_up "$id"; then
        bash "$here/start.sh" || die "${found:0:7} is in place, but its bringup does not run. 08a47d1 and older images have none. $back"
        echo "jet-deploy: the car runs ${found:0:7}"
        list
        exit 0
    fi
    sleep 0.5
done
[ -z "$id" ] || docker exec "$id" cat /tmp/zenohd.log >&2 || true
die "the container has no Zenoh router, so no node finds another. Its log is above. $back"
