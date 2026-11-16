#!/usr/bin/env python3
"""Measure the real robot's braking response from a rosbag2 (.db3) with /cmd_vel and /odom.

No ROS install needed: reads the sqlite file and decodes the two message types directly.

  python3 analysis/bag_brake.py path/to/normal_0.db3 [more.db3 ...]

A "stop event" is the commanded speed dropping from >= --v-min to ~0 and staying there.
For each event:
  delay  = time from the stop command until measured speed falls below 90 % of its value
  decel  = mean deceleration from that moment until speed < 10 %
  dist   = distance travelled after the command (integrated odom speed)
Writes results/brake_events.csv, results/brake_summary.json, results/brake_response.png.
"""
import argparse
import csv
import json
import os
import sqlite3
import statistics
import struct


def decode_twist_x(data):
    """geometry_msgs/Twist (CDR): 4-byte header, then linear xyz + angular xyz as float64."""
    return struct.unpack_from('<d', data, 4)[0]


def decode_twist_stamped_x(data):
    return struct.unpack_from('<d', data, len(data) - 48)[0]


def decode_odom_vx(data):
    """nav_msgs/Odometry (CDR): the message ends with twist (6 float64) + covariance (36 float64),
    so twist.linear.x sits 42*8 bytes before the end regardless of the frame-id string lengths."""
    return struct.unpack_from('<d', data, len(data) - 42 * 8)[0]


def read_topic(db, name):
    """Return [(t_sec, value)] for a topic, or [] when it is not in the bag."""
    row = db.execute('SELECT id, type FROM topics WHERE name = ?', (name,)).fetchone()
    if row is None:
        return []
    topic_id, typ = row
    if typ.endswith('Odometry'):
        dec = decode_odom_vx
    elif typ.endswith('TwistStamped'):
        dec = decode_twist_stamped_x
    elif typ.endswith('Twist'):
        dec = decode_twist_x
    else:
        raise ValueError('unsupported type %s on %s' % (typ, name))
    out = []
    for ts, data in db.execute('SELECT timestamp, data FROM messages WHERE topic_id = ? ORDER BY timestamp',
                               (topic_id,)):
        out.append((ts * 1e-9, dec(bytes(data))))
    return out


def find_stop_events(cmd, odom, v_min=0.03, zero=0.005, hold=0.5, settle=3.0):
    """Detect stop commands and measure the odometry response to each."""
    events = []
    for i in range(1, len(cmd)):
        t_cmd, v_now = cmd[i]
        v_prev = cmd[i - 1][1]
        if not (v_prev >= v_min and abs(v_now) <= zero):
            continue
        j = i
        while j < len(cmd) and cmd[j][0] - t_cmd < hold:
            if abs(cmd[j][1]) > zero:
                break
            j += 1
        else:
            j = None
        if j is not None and j < len(cmd) and cmd[j][0] - t_cmd < hold:
            continue                                    # command did not stay at zero
        before = [v for t, v in odom if t_cmd - 0.5 <= t <= t_cmd]
        after = [(t, v) for t, v in odom if t_cmd < t <= t_cmd + settle]
        if len(before) < 2 or len(after) < 3:
            continue
        v0 = statistics.mean(before)
        if v0 < v_min:
            continue
        t90 = next((t for t, v in after if v <= 0.9 * v0), None)
        t10 = next((t for t, v in after if v <= 0.1 * v0), None)
        if t90 is None or t10 is None or t10 <= t90:
            continue
        dist, last_t = 0.0, t_cmd
        for t, v in after:
            if t > t10:
                break
            dist += max(v, 0.0) * (t - last_t)
            last_t = t
        events.append({'t_cmd': t_cmd, 'v0': v0, 'delay': t90 - t_cmd,
                       'decel': 0.8 * v0 / (t10 - t90), 'stop_time': t10 - t_cmd, 'dist': dist})
    return events


def summarize(events):
    if not events:
        return {'n': 0}
    out = {'n': len(events)}
    for key in ('v0', 'delay', 'decel', 'stop_time', 'dist'):
        vals = sorted(e[key] for e in events)
        out[key] = {'median': statistics.median(vals), 'min': vals[0], 'max': vals[-1]}
    return out


def plot(traces, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4))
    for cmd_seg, odom_seg in traces:
        ax.plot([t for t, _ in odom_seg], [v for _, v in odom_seg], color='tab:blue', alpha=0.5, lw=1)
        ax.step([t for t, _ in cmd_seg], [v for _, v in cmd_seg], where='post', color='tab:red',
                alpha=0.3, lw=1)
    ax.plot([], [], color='tab:blue', label='measured speed (/odom)')
    ax.plot([], [], color='tab:red', label='commanded speed (/cmd_vel)')
    ax.axvline(0.0, color='k', lw=0.8, ls=':')
    ax.set_xlabel('time since stop command [s]')
    ax.set_ylabel('speed [m/s]')
    ax.set_title('Real TurtleBot braking response (%d stop events)' % len(traces))
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('bags', nargs='+')
    ap.add_argument('--cmd-topic', default='/cmd_vel')
    ap.add_argument('--odom-topic', default='/odom')
    ap.add_argument('--v-min', type=float, default=0.03)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results'))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    events, traces = [], []
    for bag in a.bags:
        db = sqlite3.connect('file:%s?mode=ro' % bag, uri=True)
        cmd, odom = read_topic(db, a.cmd_topic), read_topic(db, a.odom_topic)
        db.close()
        print('%s: %d cmd_vel, %d odom messages' % (bag, len(cmd), len(odom)))
        if not cmd or not odom:
            print('  topic missing, skipped')
            continue
        for e in find_stop_events(cmd, odom, a.v_min):
            e['bag'] = os.path.basename(bag)
            events.append(e)
            t0 = e['t_cmd']
            traces.append(([(t - t0, v) for t, v in cmd if -1.0 <= t - t0 <= 3.0],
                           [(t - t0, v) for t, v in odom if -1.0 <= t - t0 <= 3.0]))

    summary = summarize(events)
    with open(os.path.join(a.out, 'brake_events.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['bag', 't_cmd', 'v0', 'delay', 'decel', 'stop_time', 'dist'])
        w.writeheader()
        w.writerows(events)
    with open(os.path.join(a.out, 'brake_summary.json'), 'w') as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))
    if events:
        plot(traces, os.path.join(a.out, 'brake_response.png'))
        print('Use in the sim:  brake_delay:=%.2f  a_brake:=%.2f'
              % (summary['delay']['median'], summary['decel']['median']))
    else:
        print('No stop events found. Try a lower --v-min, or check the topic names.')


if __name__ == '__main__':
    main()
