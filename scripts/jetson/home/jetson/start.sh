#!/usr/bin/env bash
# Starts the car's bringup again, on the image that jet-deploy chose, and waits until it runs. Run it from the laptop, with: make jet-start
set -euo pipefail

die() { echo "jet-start: $*" >&2; exit 1; }

cd "$HOME/f1tenth" 2>/dev/null && [ -e docker-compose.yaml ] || die "no ~/f1tenth/docker-compose.yaml on the car. First: make jet-sync"
# Always a new container: the nodes read config/ only when they start.
docker compose up -d --force-recreate bringup || die "the bringup did not start, see above"

# The bridge starts only if the whole launch file is good. [l]: without it pgrep finds this bash.
bridge_up() { docker compose exec -T bringup bash -c 'pgrep -f "[l]ib/foxglove_bridge/foxglove_bridge" && exec 3<>/dev/tcp/127.0.0.1/8765' >/dev/null 2>&1; }

# The container is new, so any restart means that a program ended or the config is wrong.
restarts() { docker inspect -f '{{.RestartCount}}' "$(docker compose ps -aq bringup)"; }

for _ in {1..40}; do
    [ "$(restarts)" = 0 ] || break
    # 5 s: a program that crashes at its start does it after the bridge is up.
    if bridge_up && sleep 5 && bridge_up && [ "$(restarts)" = 0 ]; then
        echo "jet-start: the bringup runs"
        exit 0
    fi
    sleep 0.5
done
# The first errors: the last ones are the other programs being stopped.
docker compose logs --no-log-prefix bringup 2>&1 | grep -v '\[INFO\]' | head -n 20 >&2 || true
die "the bringup does not run, its log is above. Docker keeps trying; to stop that: make jet-stop"
