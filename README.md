# Project 3 — CAN Bus Intrusion Detection (IDS)
Author: Frank Otieno  
Contact: frankotieno254@gmail.com

Overview
--------
This project builds a lightweight CAN IDS:
- Data collector: logs CAN traffic to CSV
- Baseline trainer: computes per-ID statistics (timing/payload ranges)
- IDS monitor: compares live CAN traffic to baseline and raises alerts

Safe testing
-----------
Work on `vcan0` (virtual CAN) unless you have explicit permission to test hardware.

Quick run (example)
-------------------
# bring up vcan
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0

# record baseline (30s)
python3 data_collector.py --duration 30 --outfile baseline.csv

# train baseline
python3 baseline_trainer.py --in baseline.csv --out baseline.json

# monitor (live)
python3 ids_monitor.py --baseline baseline.json --interface vcan0
