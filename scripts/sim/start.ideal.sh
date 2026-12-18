#!/bin/bash
# The simulator without sensor and actuator imperfections, to compare: start.ideal.sh [map] [launch args...]
set -euo pipefail

# The launch args go after the mode's, so they win: start.ideal.sh levine debug_map_to_odom:=static
mode=(ideal:=true debug_map_to_odom:=truth)
if [ $# -gt 0 ] && [[ "$1" != *":="* ]]; then
    map="$1"
    shift
    exec bash "$(dirname "$0")/.utils/start_mask.sh" "$map" "${mode[@]}" "$@"
fi
exec bash "$(dirname "$0")/.utils/start_mask.sh" "${mode[@]}" "$@"
