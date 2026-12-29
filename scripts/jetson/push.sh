#!/usr/bin/env bash
# Copies one image from this computer's Docker to the Jetson's. Starts nothing. Run it with: make jet-push [SHA=<commit>]
# COMMIT is the full sha; the arguments are the ssh command.
set -euo pipefail

die() { echo "jet-push: $*" >&2; exit 1; }
short=${COMMIT:0:7}
image=f1tenth_car:$COMMIT

[ -n "$(docker info -f '{{.Architecture}}' 2>/dev/null)" ] || die "Docker does not run on this computer"
docker image inspect "$image" >/dev/null 2>&1 || die "$short is not built on this computer. First: make jet-build SHA=$short"

tmp=$(mktemp -d /tmp/jet-push.XXXXXX)   # short: a socket's path has a length limit
registry=
# One connection for every step, so a password is asked once.
ssh=("$@" -o "ControlPath=$tmp/ssh")
cleanup() {
    [ -z "$registry" ] || docker stop -t 1 "$registry" >/dev/null 2>&1 || true
    "${ssh[@]}" -O exit "$JET_HOST" 2>/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
"${ssh[@]}" -f -N -o ControlMaster=yes "$JET_HOST"

# The image is built for this user. Another one could not write to config/, runs/ and maps/.
# shellcheck disable=SC2016  # the Jetson expands it
who=$("${ssh[@]}" "$JET_HOST" 'command -v docker >/dev/null || echo "no Docker,"; echo "$(id -un) $(id -u) $(id -g)"')
case $who in
"jetson 1000 1000") ;;
"no Docker,"*) die "no Docker on the Jetson yet. First, there: make setup" ;;
*) die "the image is for the user jetson 1000 1000, but the Jetson's is $who. Change them in scripts/jetson/build.sh and push.sh, then make jet-build again" ;;
esac

# A registry sends only the layers the Jetson does not have. It listens on this computer only, and is gone at the end.
# A fixed port: Docker Desktop's daemon cannot reach one that Docker picked.
port=5055
registry=$(docker run -d --rm -p 127.0.0.1:$port:5000 registry:3) ||
    die "the local registry did not start, see above. If port $port is taken: is another jet-push running?"
for _ in {1..40}; do curl -sf -o /dev/null "http://127.0.0.1:$port/v2/" && break; sleep 0.25; done
here=127.0.0.1:$port/f1tenth_car
docker tag "$image" "$here:$COMMIT"
pushed=0
docker push -q "$here:$COMMIT" >/dev/null || pushed=$?
# By its digest, so the Jetson gets exactly what was built here, whatever answers on that port.
digest=$(docker image inspect -f '{{range .RepoDigests}}{{println .}}{{end}}' "$here:$COMMIT" | sed -n "s|^$here@||p" | head -n 1)
docker rmi "$here:$COMMIT" >/dev/null
[ "$pushed" = 0 ] && [ -n "$digest" ] || die "the image did not get ready to send, see above"

# Port 0: the Jetson picks a free one and ssh prints it.
car_port=$("${ssh[@]}" -O forward -R "127.0.0.1:0:127.0.0.1:$port" "$JET_HOST")
there=127.0.0.1:$car_port/f1tenth_car@$digest
echo "jet-push: sending what the Jetson does not have"
tty=()
[ ! -t 1 ] || tty=(-t)   # for docker pull's progress bars
"${ssh[@]}" ${tty[@]+"${tty[@]}"} "$JET_HOST" "docker pull $there && docker tag $there $image && docker rmi $there >/dev/null" ||
    die "$short did not arrive, see above. What the car runs did not change"
echo "jet-push: $short is on the car, not running yet. Next: make jet-deploy SHA=$short"
