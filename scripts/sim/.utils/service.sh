#!/bin/bash
# The compose service for this machine: arm on Apple Silicon, x86 elsewhere.
case "$(uname -m)" in
    arm64 | aarch64) echo arm ;;
    *) echo x86 ;;
esac
