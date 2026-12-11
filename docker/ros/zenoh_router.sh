#!/bin/bash
# The container's Zenoh router. ZENOH_ROUTER_LOCAL=1 (jet): listen on loopback only, plus
# ZENOH_LAPTOP_LINK (an IPv4 address of this machine) when it is set.
set -eu
if [ "${ZENOH_ROUTER_LOCAL:-0}" = 1 ]; then
    endpoints='"tcp/127.0.0.1:7447"'
    if [ -n "${ZENOH_LAPTOP_LINK:-}" ]; then
        if [[ ! "$ZENOH_LAPTOP_LINK" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]]; then
            echo "zenoh_router: ZENOH_LAPTOP_LINK must be an IPv4 address of this machine, not '$ZENOH_LAPTOP_LINK'" >&2
            exit 1
        fi
        endpoints+=",\"tcp/$ZENOH_LAPTOP_LINK:7447\""
    fi
    export ZENOH_CONFIG_OVERRIDE="listen/endpoints=[$endpoints]"
    echo "zenoh_router: $ZENOH_CONFIG_OVERRIDE"
fi
exec ros2 run rmw_zenoh_cpp rmw_zenohd
