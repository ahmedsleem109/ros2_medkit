#!/bin/bash
# Spike for #921 step 5: does a private network/IPC/PID namespace per test isolate DDS
# and ports on a GitHub runner? Runs one fault_manager launch test RUNS times, PAR at a
# time, all with the SAME ROS_DOMAIN_ID and the same fixed port, in two modes:
#   shared:   no namespaces (the control: the copies see each other)
#   isolated: unshare --net --ipc --mount --pid, lo up with MULTICAST, a private /dev/shm
# Output: results/<mode>.csv (run, rc, seconds, port_ok) and a summary line per mode.
set -u
RUNS=${RUNS:-50}
PAR=${PAR:-4}
TEST=${TEST:-src/ros2_medkit_fault_manager/test/integration/test_integration.test.py}
OUT=${OUT:-results}
mkdir -p "$OUT"

one() {  # $1 mode, $2 run number
  local mode=$1 n=$2 start rc
  start=$(date +%s.%N)
  local body="
    source install/setup.bash
    export ROS_DOMAIN_ID=7 PYTHONUNBUFFERED=1
    # The same fixed port in every copy: only one can bind it unless each has its own netns.
    python3 -c 'import socket,time; s=socket.socket(); s.bind((\"127.0.0.1\", 18080)); s.listen(); time.sleep(5)' &
    port_pid=\$!
    sleep 0.5
    if kill -0 \$port_pid 2>/dev/null; then echo PORT_OK; else echo PORT_TAKEN; fi
    timeout 180 launch_test $TEST > $OUT/$mode-$n.log 2>&1
    rc=\$?
    kill \$port_pid 2>/dev/null
    exit \$rc"
  if [ "$mode" = isolated ]; then
    port=$(unshare --net --ipc --mount --pid --fork --mount-proc -- bash -c "
      ip link set lo up && ip link set lo multicast on || exit 90
      mount -t tmpfs -o size=512m tmpfs /dev/shm || exit 91
      $body")
    rc=$?
  else
    port=$(bash -c "$body")
    rc=$?
  fi
  echo "$n,$rc,$(echo "$(date +%s.%N) - $start" | bc),$port" >> "$OUT/$mode.csv"
}
export -f one
export TEST OUT

for mode in shared isolated; do
  echo "run,rc,seconds,port" > "$OUT/$mode.csv"
  seq 1 "$RUNS" | xargs -P "$PAR" -I{} bash -c "one $mode {}"
  python3 - "$OUT/$mode.csv" "$mode" <<'PY'
import csv, statistics, sys
rows = list(csv.DictReader(open(sys.argv[1])))
if not rows:
    print(f"{sys.argv[2]}: no runs recorded"); sys.exit(0)
secs = sorted(float(r['seconds']) for r in rows)
ok = sum(r['rc'] == '0' for r in rows)
port = sum(r['port'] == 'PORT_OK' for r in rows)
p90 = secs[int(0.9 * (len(secs) - 1))]
print(f"{sys.argv[2]}: {ok}/{len(rows)} passed, port bound {port}/{len(rows)}, "
      f"median {statistics.median(secs):.1f} s, p90 {p90:.1f} s, rc {sorted(set(r['rc'] for r in rows))}")
PY
done | tee "$OUT/summary.txt"
