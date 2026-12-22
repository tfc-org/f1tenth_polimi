#!/usr/bin/env bash
# apt through the Mac when 'make jet-ssh' is open, else directly: apt.sh update | install PKG...
set -euo pipefail

port=${PROXY_PORT:-1080}
proxy=()
if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "Internet: through the Mac (port $port)"
    proxy=(-o "Acquire::http::Proxy=socks5h://127.0.0.1:$port" -o "Acquire::https::Proxy=socks5h://127.0.0.1:$port")
else
    echo "Internet: the Jetson's own (no 'make jet-ssh' session open)"
fi

case "${1:-}" in
update)
    # Ubuntu's own list refresh holds the lock while it retries offline. Only that one: apt-daily-upgrade installs.
    sudo systemctl stop apt-daily.service
    sudo apt "${proxy[@]}" update
    ;;
install)
    shift
    [ $# -gt 0 ] || { echo 'No package given: make install PKG="name ..."' >&2; exit 1; }
    # No -y: apt shows the download size first, which matters on a hotspot.
    sudo apt "${proxy[@]}" install "$@"
    ;;
*) echo "usage: apt.sh update | install PKG..." >&2; exit 1 ;;
esac
