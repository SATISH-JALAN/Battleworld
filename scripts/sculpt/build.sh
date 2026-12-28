#!/usr/bin/env bash
# Builds figures one at a time, each in its own Blender so memory is given back: scripts/sculpt/build.sh hulk worm ...
# Set SCULPT=1 to sculpt them again first.
cd "$(dirname "$0")/../.." || exit 1
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
for n in "$@"; do
  if [ -n "$SCULPT" ] || [ ! -f "scripts/bake/raw/cast/$n.npz" ]; then (cd scripts/sculpt && python make.py "$n") || echo "FAILED sculpt $n"; fi
  "$BLENDER" -b --factory-startup -P scripts/blender/characters.py -- "$n" 2>&1 | grep --line-buffered -E "\[bw\]|Error|line [0-9]" || echo "FAILED blender $n"
done
echo "all done"
