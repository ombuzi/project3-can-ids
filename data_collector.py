#!/usr/bin/env python3
"""
Data Collector: listens to CAN interface and writes CSV rows.
Author: Frank Otieno <frankotieno254@gmail.com>
"""
import argparse, time, csv, os
from datetime import datetime
import can

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--interface', default='vcan0', help='SocketCAN interface')
    p.add_argument('--duration', type=int, default=30, help='Seconds to capture')
    p.add_argument('--outfile', default='baseline.csv', help='CSV output file')
    args = p.parse_args()

    bus = can.interface.Bus(channel=args.interface, bustype='socketcan')
    end_time = time.time() + args.duration
    last_ts_by_id = {}

    header = ['timestamp_iso','timestamp_epoch','id_hex','id_dec','dlc','data_hex','interval_ms']
    first = not os.path.exists(args.outfile)
    with open(args.outfile, 'a', newline='') as csvf:
        writer = csv.writer(csvf)
        if first:
            writer.writerow(header)
        print(f"[+] Listening on {args.interface} for {args.duration}s -> {args.outfile}")
        while time.time() < end_time:
            msg = bus.recv(timeout=1.0)
            if msg is None:
                continue
            t = time.time()
            iid = msg.arbitration_id
            id_hex = hex(iid)
            id_dec = iid
            dlc = getattr(msg, 'dlc', len(msg.data))
            data_hex = msg.data.hex()
            interval_ms = None
            if iid in last_ts_by_id:
                interval_ms = round((t - last_ts_by_id[iid]) * 1000.0, 3)
            else:
                interval_ms = -1.0
            last_ts_by_id[iid] = t
            writer.writerow([datetime.utcfromtimestamp(t).isoformat() + 'Z', f"{t:.6f}", id_hex, id_dec, dlc, data_hex, interval_ms])
        print("[+] Done capturing.")

if __name__ == "__main__":
    main()
