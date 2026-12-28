#!/usr/bin/env bash
# Clay preview of one person: scripts/human/look.sh hulk out.jpg [front turn side body back low]
cd "$(dirname "$0")" || exit 1
n="$1"; o="$2"; shift 2
python people.py "$n" "${o%.jpg}.npz" && "${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}" -b --factory-startup -P clay.py -- "${o%.jpg}.npz" "$o" "$@" 2>&1 | grep -E "Error|line [0-9]|Traceback"
