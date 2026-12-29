#!/usr/bin/env bash
# Builds several people one after another: scripts/human/queue.sh <folder for portraits> name name ...   (VIEWS="face turn body back")
cd "$(dirname "$0")" || exit 1
export OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=4  # small machines run out of memory otherwise
o="$1"; shift
for n in "$@"; do
  for try in 1 2 3; do
    t=$SECONDS
    bash make.sh "$n" "$o/$n.jpg" ${VIEWS:-face turn body back} > "$o/$n.log" 2>&1 < /dev/null
    if [ $? = 0 ] && ! grep -qE 'Error|Traceback' "$o/$n.log"; then echo "$n ready in $((SECONDS-t)) s"; break; fi
    why="$(grep -E 'Error' "$o/$n.log" | tail -1)"
    if echo "$why" | grep -qi 'memory' && [ $try -lt 3 ]; then sleep 30; continue; fi
    echo "$n FAILED: $why"; break
  done
done
