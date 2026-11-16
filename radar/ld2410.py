"""HLK-LD2410 report-frame parser (no serial dependency, so it can be tested offline).

Frame format follows the team's reader in s1_patrol_robot/9.17_study/read_sensors.py:
  F4 F3 F2 F1 | len (uint16 LE) | type, 0xAA, state, moving_cm (u16), moving_energy,
  static_cm (u16), static_energy, detect_cm (u16), ... | F8 F7 F6 F5
"""
import struct

HEAD = b'\xF4\xF3\xF2\xF1'
TAIL = b'\xF8\xF7\xF6\xF5'
STATES = {0: 'none', 1: 'moving', 2: 'static', 3: 'moving+static'}


class FrameParser(object):
    def __init__(self):
        self.buf = bytearray()

    def feed(self, data):
        """Add raw UART bytes; return the list of target reports completed by them."""
        self.buf += data
        out = []
        while True:
            i = self.buf.find(HEAD)
            if i < 0:
                del self.buf[:-3]
                return out
            del self.buf[:i]
            if len(self.buf) < 6:
                return out
            length = struct.unpack_from('<H', self.buf, 4)[0]
            if length > 256:
                del self.buf[:4]
                continue
            end = 6 + length + 4
            if len(self.buf) < end:
                return out
            frame = bytes(self.buf[:end])
            del self.buf[:end]
            d = frame[6:6 + length]
            if frame[-4:] == TAIL and len(d) >= 11 and d[1] == 0xAA:
                state, mv, mv_e, st, st_e, det = struct.unpack_from('<BHBHBH', d, 2)
                out.append({'state': state, 'moving_cm': mv, 'moving_energy': mv_e,
                            'static_cm': st, 'static_energy': st_e, 'detect_cm': det})


def summarize(rows):
    """rows: [(t, report)]. Frame rate and the smallest step between distinct distances."""
    if len(rows) < 2:
        return {'frames': len(rows)}
    dts = sorted(b[0] - a[0] for a, b in zip(rows, rows[1:]))
    out = {'frames': len(rows), 'rate_hz': (len(rows) - 1) / (rows[-1][0] - rows[0][0]),
           'median_period_s': dts[len(dts) // 2]}
    for key in ('moving_cm', 'static_cm', 'detect_cm'):
        vals = sorted(set(r[key] for _, r in rows if r[key] > 0))
        steps = [b - a for a, b in zip(vals, vals[1:])]
        out[key] = {'min': vals[0] if vals else None, 'max': vals[-1] if vals else None,
                    'distinct': len(vals), 'smallest_step_cm': min(steps) if steps else None}
    return out
