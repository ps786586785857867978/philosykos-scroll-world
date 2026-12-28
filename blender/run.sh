#!/bin/bash
# Runs one of the scripts with the right folders, e.g.  ./run.sh scan/world.py --frames 218 --w 1600 --h 900 --spp 38
D="$(cd "$(dirname "$0")" && pwd)"; export GROVE="$D"; f="$D/$1"; shift; cd "$D/scan"
exec "${GROVE_PYTHON:-$D/venv/bin/python}" "$f" "$@"
