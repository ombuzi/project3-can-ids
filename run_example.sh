#!/usr/bin/env bash
# Simple runner to create vcan0 and generate some example traffic, then collect baseline automatically.
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan 2>/dev/null || true
sudo ip link set up vcan0

# spawn a background normal traffic generator
( while true; do cansend vcan0 0x100#0102030405; sleep 0.1; done ) & \
GEN_PID=$!

echo "Collecting baseline (20s). Press Ctrl+C to kill early."
python3 data_collector.py --duration 20 --outfile baseline.csv

kill $GEN_PID || true
python3 baseline_trainer.py --in baseline.csv --out baseline.json

echo "Now run: python3 ids_monitor.py --baseline baseline.json --interface vcan0"
