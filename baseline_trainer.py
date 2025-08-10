#!/usr/bin/env python3
"""
Baseline trainer: read CSV from data_collector and build baseline JSON.
Author: Frank Otieno <frankotieno254@gmail.com>
"""
import argparse, json
import pandas as pd
import numpy as np

def compute_byte_ranges(df):
    # produce for each ID a dict: byte_pos -> (min,max) considering variable dlc
    byte_stats = {}
    for idx, group in df.groupby('id_hex'):
        bytes_lists = {}
        for _, row in group.iterrows():
            data = row['data_hex']
            # split into bytes
            bts = [int(data[i:i+2],16) for i in range(0,len(data),2)] if data else []
            for i, val in enumerate(bts):
                if i not in bytes_lists:
                    bytes_lists[i] = []
                bytes_lists[i].append(val)
        byte_ranges = {}
        for pos, vals in bytes_lists.items():
            byte_ranges[str(pos)] = {"min": int(np.min(vals)), "max": int(np.max(vals))}
        byte_stats[idx] = byte_ranges
    return byte_stats

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--in', dest='infile', default='baseline.csv')
    p.add_argument('--out', dest='outfile', default='baseline.json')
    args = p.parse_args()

    df = pd.read_csv(args.infile)
    # ensure types
    df['interval_ms'] = pd.to_numeric(df['interval_ms'], errors='coerce').fillna(-1.0)
    baseline = {"generated_at": pd.Timestamp.utcnow().isoformat() + 'Z', "per_id": {}}

    total_duration = 0.0
    if len(df) > 1:
        total_duration = df['timestamp_epoch'].max() - df['timestamp_epoch'].min()

    for id_hex, group in df.groupby('id_hex'):
        cnt = len(group)
        mean_interval = float(group[group['interval_ms']>=0]['interval_ms'].mean()) if cnt>0 else None
        std_interval = float(group[group['interval_ms']>=0]['interval_ms'].std()) if cnt>0 else None
        dlc_modes = group['dlc'].mode().tolist() if not group['dlc'].mode().empty else []
        baseline['per_id'][id_hex] = {
            "count": int(cnt),
            "mean_interval_ms": None if pd.isna(mean_interval) else round(mean_interval,3),
            "std_interval_ms": None if pd.isna(std_interval) else round(std_interval,3),
            "dlc_modes": [int(x) for x in dlc_modes],
        }

    # compute byte ranges
    byte_ranges = compute_byte_ranges(df)
    for id_hex, br in byte_ranges.items():
        if id_hex in baseline['per_id']:
            baseline['per_id'][id_hex]['byte_ranges'] = br

    baseline['total_duration_s'] = float(total_duration) if total_duration else 0.0

    with open(args.outfile, 'w') as f:
        json.dump(baseline, f, indent=2)
    print(f"[+] Wrote baseline to {args.outfile}")

if __name__ == "__main__":
    main()
