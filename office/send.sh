#!/bin/sh
# Send jobs to the open Blender window and wait for the answer: office/send.sh flat_build flat_walk
root=$(cd "$(dirname "$0")/.." && pwd)
live=${OFFICE_LIVE:-$HOME/work/demo/office-3d-live}
for job in "$@"; do
    rm -f "$live/outbox/$job.py.txt"
    sed "s|ROOT_OF_THE_REPOSITORY|$root|" "$root/office/jobs/$job.py" > "$live/$job.tmp"
    mv "$live/$job.tmp" "$live/inbox/$job.py"
    while [ ! -s "$live/outbox/$job.py.txt" ]; do sleep 0.5; done
    sleep 0.2
    echo "$job: $(cat "$live/outbox/$job.py.txt")"
done
