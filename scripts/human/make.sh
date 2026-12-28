#!/usr/bin/env bash
# Builds one person from recipe to game model, then photographs it: scripts/human/make.sh hulk [out.jpg views...]
cd "$(dirname "$0")" || exit 1
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
say() { grep --line-buffered -E "\[bw\]|Error:|line [0-9]|Traceback|Error$"; }
n="$1"; o="$2"; shift; shift
T="../bake/raw/people/$n"
if [ -z "$SKIP_WEAR" ]; then python finish.py "$n" 2048 cut || exit 1; "$B" -b --factory-startup -P wear.py -- "$T" 2>&1 | say; fi
python finish.py "$n" 2048 paint || exit 1
[ -n "$o" ] && "$B" -b --factory-startup -P portrait.py -- "$n" "$o" "$@" 2>&1 | grep -E "Error:|line [0-9]|Traceback"
exit 0
