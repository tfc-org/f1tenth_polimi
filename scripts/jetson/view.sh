#!/usr/bin/env bash
# The running car in Foxglove on this computer. Starts and stops nothing there. Run it with: make jet-view   (its arguments are the ssh command)
set -euo pipefail

# shellcheck source=../sim/.utils/common.sh
source "$(dirname "$0")/../sim/.utils/common.sh"
port=$FOXGLOVE_PORT   # JET_VIEW_PORT, from the Makefile

if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "Port $port is taken on this computer, by another make jet-view? Stop it, or: make jet-view JET_VIEW_PORT=8763" >&2
    exit 1
fi

# The tunnel accepts connections whatever is behind it, so ask for the bridge's own answer.
bridge_up() {
    [ "$(curl -s -m 2 -o /dev/null -w '%{http_code}' -H 'Connection: Upgrade' -H 'Upgrade: websocket' \
        -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: ZjF0ZW50aC1qZXQtdmlldw==' \
        -H 'Sec-WebSocket-Protocol: foxglove.sdk.v1' "http://localhost:$port/")" = 101 ]
}
(until bridge_up; do sleep 1; done; open_foxglove) &
waiter=$!
trap 'kill "$waiter" 2>/dev/null || true' EXIT

# -t: the remote sleep ends with the connection.
"$@" -t -o ExitOnForwardFailure=yes -L "localhost:$port:127.0.0.1:8765" "$JET_HOST" \
    "bash -c '(exec 3<>/dev/tcp/127.0.0.1/8765) 2>/dev/null || { echo \"The bringup does not run on the car. First: make jet-start\"; exit 1; }
     echo \"Connected to the car. Ctrl+C closes the view, the car goes on\"; exec sleep infinity'"
