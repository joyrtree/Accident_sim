#!/usr/bin/env python3
"""Log the real HLK-LD2410 on the robot (Raspberry Pi) and report its frame rate and range step.

  python3 radar/log_radar.py --seconds 30 --out radar_walk.csv
  (walk slowly toward the sensor from ~5 m while it runs; needs python3-serial)

The printed rate_hz and smallest_step_cm are the measured values to use for
radar_hz / radar_res in aeb_node.py and --sensor-hz / --range-res in sweep_plot.py.
"""
import argparse
import csv
import json
import os
import sys
import time

import serial

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ld2410 import FrameParser, summarize  # noqa: E402

FIELDS = ['t', 'state', 'moving_cm', 'moving_energy', 'static_cm', 'static_energy', 'detect_cm']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', default='/dev/serial0')
    ap.add_argument('--baud', type=int, default=256000)
    ap.add_argument('--seconds', type=float, default=30.0)
    ap.add_argument('--out', default='radar_log.csv')
    a = ap.parse_args()

    ser = serial.Serial(a.port, a.baud, timeout=0.05)
    ser.reset_input_buffer()
    parser, rows, t0 = FrameParser(), [], time.time()
    try:
        while time.time() - t0 < a.seconds:
            for rep in parser.feed(ser.read(ser.in_waiting or 1)):
                rows.append((time.time() - t0, rep))
    except KeyboardInterrupt:
        pass
    finally:
        ser.close()
    with open(a.out, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for t, rep in rows:
            w.writerow(dict(rep, t='%.4f' % t))
    print(json.dumps(summarize(rows), indent=2))
    print('saved', a.out)


if __name__ == '__main__':
    main()
