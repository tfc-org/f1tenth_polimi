#!/usr/bin/env bash
# apt through the Mac when 'make jet-ssh' is open, else directly: apt.sh update | upgrade | install PKG...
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
    # Error-Mode: without it apt only warns when offline, and what follows works on old lists.
    sudo apt "${proxy[@]}" -o APT::Update::Error-Mode=any update
    ;;
upgrade)
    if removed=$(apt-get -s dist-upgrade | grep '^Remv nvidia-l4t'); then
        printf 'The upgrade would remove NVIDIA system packages, so nothing was changed:\n%s\n' "$removed" >&2
        exit 1
    fi
    # Download first: the install can cut the USB link, and the internet with it.
    sudo apt-get "${proxy[@]}" -d dist-upgrade || { echo "Not upgraded: declined, or the download failed." >&2; exit 1; }
    # No second question: this is the list just accepted. Config files changed by hand are kept.
    sudo DEBIAN_FRONTEND=noninteractive apt-get -y --no-download \
        -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold dist-upgrade
    ;;
install)
    shift
    [ $# -gt 0 ] || { echo 'No package given: make install PKG="name ..."' >&2; exit 1; }
    # No -y: apt shows the download size first, which matters on a hotspot.
    sudo apt "${proxy[@]}" install "$@"
    ;;
*) echo "usage: apt.sh update | upgrade | install PKG..." >&2; exit 1 ;;
esac
