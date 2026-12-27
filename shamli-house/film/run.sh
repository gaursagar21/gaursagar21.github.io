#!/bin/bash
# ./run.sh preview | hd | best
set -e
cd "$(dirname "$0")"
for c in python3 ffmpeg cc; do
  command -v $c >/dev/null || { echo "Missing: $c  (see README.md, 'Once, on a new Mac')"; exit 1; }
done
if [ ! -f .venv/ready ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install -q -r requirements.txt
  touch .venv/ready
fi
AWAKE=""; command -v caffeinate >/dev/null && AWAKE="caffeinate -i"      # don't let the Mac sleep half way
exec $AWAKE .venv/bin/python build_film.py "${1:-hd}"
