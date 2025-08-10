#!/usr/bin/env python3
"""
Live IDS monitor: compare live CAN frames to baseline and raise alerts.
Author: Frank Otieno <frankotieno254@gmail.com>
"""
import argparse, json, time
from datetime import datetime
import can
import math

SCORE_WEIGHTS = {
    "unknown_id": 5,
    "interval_deviation": 2,
    "dlc_unexpected": 1,
    "byte_out_of_range": 1
}

def load_baseline(path):
    with open(path,'r') as f:
        return json.load(f)

def check_packet(msg, baseline, last_ts_by_id):
    score = 0
    notes = []

    id_hex = hex(msg.arbitration_id)
    entry = baseline['per_id'].get(id_hex)

    # Unknown ID
    if entry is None:
        score += SCORE_WEIGHTS['unknown_id']
        notes.append("unknown_id")
        return score, notes

    # interval check
    now = time.time()
    if msg.arbitration_id in last_ts_by_id:
        interval_ms = (now - last_ts_by_id[msg.arbitration_id]) * 1000.0
        mean = entry.get('mean_interval_ms')
        std = entry.get('std_interval_ms') or 0.0
        if mean is not None and not math.isnan(mean):
            # consider deviation if interval differs by > 3*std or below 10% of mean
            threshold = (std * 3.0) if std and std>0 else (mean * 0.25)
            if abs(interval_ms - mean) > threshold:
                score += SCORE_WEIGHTS['interval_deviation']
                notes.append(f"interval_deviation({interval_ms:.1f}ms vs mean {mean}ms)")
    last_ts_by_id[msg.arbitration_id] = now

    # dlc check
    dlc_modes = entry.get('dlc_modes', [])
    if dlc_modes and msg.dlc not in dlc_modes:
        score += SCORE_WEIGHTS['dlc_unexpected']
        notes.append(f"dlc_unexpected(dlc={msg.dlc})")

    # byte ranges
    br = entry.get('byte_ranges', {})
    data_bytes = list(msg.data)
    for pos, val in enumerate(data_bytes):
        pos_s = str(pos)
        if pos_s in br:
            mn = br[pos_s]['min']
            mx = br[pos_s]['max']
            if val < mn or val > mx:
                score += SCORE_WEIGHTS['byte_out_of_range']
                notes.append(f"byte_pos{pos}_out_of_range({val} not in [{mn},{mx}])")

    return score, notes

def severity_from_score(score):
    if score >= 5:
        return "HIGH"
    if score >= 2:
        return "MEDIUM"
    if score > 0:
        return "LOW"
    return "NORMAL"

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', required=True)
    p.add_argument('--interface', default='vcan0')
    p.add_argument('--log', default='ids_alerts.log')
    args = p.parse_args()

    baseline = load_baseline(args.baseline)
    bus = can.interface.Bus(channel=args.interface, bustype='socketcan')
    last_ts_by_id = {}
    print("[+] IDS monitor running. Ctrl+C to stop.")

    with open(args.log, 'a') as logf:
        while True:
            msg = bus.recv()
            if msg is None:
                continue
            score, notes = check_packet(msg, baseline, last_ts_by_id)
            sev = severity_from_score(score)
            ts = datetime.utcnow().isoformat() + 'Z'
            if sev != "NORMAL":
                msg_txt = f"{ts} {sev} ID={hex(msg.arbitration_id)} DLC={msg.dlc} DATA={msg.data.hex()} SCORE={score} NOTES={'|'.join(notes)}"
                print(msg_txt)
                logf.write(msg_txt + "\n")
                logf.flush()

if __name__ == "__main__":
    main()
