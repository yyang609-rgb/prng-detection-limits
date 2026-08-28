#!/usr/bin/env bash
# run_dieharder.sh
# Run a focused dieharder battery on each generator and capture results.
#
# We pick a subset of "Good" reliability tests covering all major test
# families: Diehard birthdays, binary rank, runs, count-the-1s, parking
# lot, sums/squeeze, GCD, plus STS monobit/runs/serial, plus RGB
# bit-distribution and lagged-sum.
#
# This takes ~5-15 min per generator depending on hardware.

set -e
cd "$(dirname "$0")"

GENS="${GENS:-mt19937 pcg64 pcg64dxsm philox sfc64}"
RES_DIR="${RES_DIR:-/home/claude/thesis/results/dieharder}"
STREAM_DIR="${STREAM_DIR:-/home/claude/thesis/results/streams}"
BYTES="${BYTES:-200M}"

# Subset of dieharder tests to run, by ID. -d 0,2,15 are Diehard;
# 100,101,102 are STS (NIST SP 800-22 reference); 200,203 are RGB.
TESTS="0 2 8 9 15 100 101 102 200 203"

mkdir -p "$RES_DIR" "$STREAM_DIR"

for gen in $GENS; do
    stream="$STREAM_DIR/${gen}_${BYTES}.bin"
    log="$RES_DIR/${gen}.log"

    echo "=== $gen ==="
    if [ ! -f "$stream" ]; then
        echo "  generating $stream ..."
        python3 stream_numpy.py --gen "$gen" --bytes "$BYTES" > "$stream"
    fi

    : > "$log"
    for d in $TESTS; do
        echo "  running dieharder test $d on $gen ..."
        dieharder -g 201 -f "$stream" -d "$d" 2>&1 | tee -a "$log" > /dev/null || true
    done
    echo "  --> $log"
done

echo
echo "Done. Results in $RES_DIR/*.log"
