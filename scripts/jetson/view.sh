#!/usr/bin/env bash
# The car's LiDAR and camera in Foxglove on this computer. Run it with: make jet-view   (its arguments are the ssh command)
set -euo pipefail

# shellcheck source=../sim/.utils/common.sh
source "$(dirname "$0")/../sim/.utils/common.sh"
port=${FOXGLOVE_PORT:-8765}

if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "Port $port is taken on this computer, by the simulator? Stop it (make stop), or: FOXGLOVE_PORT=8766 make jet-view" >&2
    exit 1
fi

# The tunnel accepts connections before the bridge runs, so ask for the bridge's own answer.
bridge_up() {
    [ "$(curl -s -m 2 -o /dev/null -w '%{http_code}' -H 'Connection: Upgrade' -H 'Upgrade: websocket' \
        -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: ZjF0ZW50aC1qZXQtdmlldw==' \
        -H 'Sec-WebSocket-Protocol: foxglove.sdk.v1' "http://localhost:$port/")" = 101 ]
}
(until bridge_up; do sleep 1; done; open_foxglove) &
waiter=$!
trap 'kill "$waiter" 2>/dev/null || true' EXIT

"$@" -t -o ExitOnForwardFailure=yes -L "localhost:$port:127.0.0.1:8765" "$JET_HOST" \
    "test -f jetson/sensors_view.sh || { echo 'jetson/sensors_view.sh is missing on the Jetson: make jet-sync' >&2; exit 1; }
     exec bash jetson/sensors_view.sh $(printf '%q ' "${SENSORS:-both}" "${PROFILE:-}")"
