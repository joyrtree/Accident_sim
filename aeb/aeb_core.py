"""AEB (automatic emergency braking) logic with no ROS dependency.

Kept separate from the ROS node so the same code is unit-tested offline and
reused by the offline model sweep. Python 3.8 compatible (ROS 2 Galactic).
"""
import math

CRUISE, BRAKE, STOPPED = 'CRUISE', 'BRAKE', 'STOPPED'


def front_distance(ranges, angle_min, angle_increment, half_width, front_offset=0.0,
                   range_min=0.0, range_max=float('inf')):
    """Distance [m] from the front bumper to the nearest point in the driving corridor.

    The corridor is the strip |y| <= half_width ahead of the sensor (x > 0), so walls and
    parked cars beside the lane are ignored. Works for scans that start at 0 (TurtleBot LDS)
    and at -pi (gz gpu_lidar). Returns inf when the corridor is empty.
    """
    best = float('inf')
    for i, r in enumerate(ranges):
        if r is None or math.isnan(r) or math.isinf(r) or r < range_min or r > range_max:
            continue
        a = angle_min + i * angle_increment
        x = r * math.cos(a)
        y = r * math.sin(a)
        if x > 0.0 and abs(y) <= half_width and x < best:
            best = x
    return best - front_offset


def cone_distance(ranges, angle_min, angle_increment, half_fov, range_min=0.0,
                  range_max=float('inf')):
    """Nearest range [m] inside a cone of +-half_fov [rad] around straight ahead.

    This is what a wide-beam radar sees: unlike the corridor in front_distance(), objects
    beside the lane (parked cars) are inside the beam too. Returns inf when nothing is seen.
    """
    best = float('inf')
    for i, r in enumerate(ranges):
        if r is None or math.isnan(r) or math.isinf(r) or r < range_min or r > range_max:
            continue
        a = math.atan2(math.sin(angle_min + i * angle_increment), math.cos(angle_min + i * angle_increment))
        if abs(a) <= half_fov and r < best:
            best = r
    return best


class RadarModel(object):
    """Turns a true distance into what a low-cost presence radar (HLK-LD2410 class) reports:
    a new value only every 1/rate_hz seconds, rounded to `resolution`, nothing beyond max_range.

    resolution / rate_hz / max_range are placeholders until measured on the real sensor
    with radar/log_radar.py.
    """

    def __init__(self, resolution=0.75, rate_hz=10.0, max_range=6.0):
        self.resolution = resolution
        self.period = 1.0 / rate_hz
        self.max_range = max_range
        self.t_last = None
        self.value = float('inf')

    def update(self, t, true_distance):
        if self.t_last is None or t - self.t_last >= self.period - 1e-9:
            self.t_last = t
            if math.isinf(true_distance) or true_distance > self.max_range:
                self.value = float('inf')
            elif self.resolution > 0.0:
                self.value = round(true_distance / self.resolution) * self.resolution
            else:
                self.value = true_distance
        return self.value


def ttc(distance, closing_speed, eps=1e-3):
    """Time to collision [s]; inf when not closing."""
    if closing_speed <= eps or math.isinf(distance):
        return float('inf')
    return max(distance, 0.0) / closing_speed


class AebController(object):
    """CRUISE -> BRAKE -> STOPPED state machine.

    ttc_th      brake when TTC < ttc_th [s]            (design variable)
    a_brake     commanded deceleration [m/s^2]; <=0 means command zero speed at once
    brake_delay extra delay between decision and brake command [s] (to mimic a real actuator)
    d_min       brake regardless of TTC when the gap is below this [m]
    """

    def __init__(self, v_set, ttc_th, a_brake=0.0, brake_delay=0.0, d_min=0.0, a_accel=0.5):
        self.v_set = v_set
        self.ttc_th = ttc_th
        self.a_brake = a_brake
        self.brake_delay = brake_delay
        self.d_min = d_min
        self.a_accel = a_accel
        self.state = CRUISE
        self.v_cmd = 0.0
        self.t_trigger = None
        self.d_trigger = None
        self.v_trigger = None
        self.min_ttc = float('inf')
        self.min_gap = float('inf')

    def step(self, t, dt, gap, speed):
        """Advance one control tick; returns the speed command [m/s]."""
        cur_ttc = ttc(gap, speed)
        if self.state != STOPPED:
            self.min_ttc = min(self.min_ttc, cur_ttc)
            self.min_gap = min(self.min_gap, gap)

        if self.state == CRUISE:
            if cur_ttc < self.ttc_th or gap < self.d_min:
                self.state = BRAKE
                self.t_trigger, self.d_trigger, self.v_trigger = t, gap, speed
            else:
                self.v_cmd = min(self.v_set, self.v_cmd + self.a_accel * dt)

        if self.state == BRAKE:
            if t - self.t_trigger >= self.brake_delay:
                if self.a_brake > 0.0:
                    self.v_cmd = max(0.0, self.v_cmd - self.a_brake * dt)
                else:
                    self.v_cmd = 0.0
            if self.v_cmd == 0.0 and abs(speed) < 0.005:
                self.state = STOPPED
        return self.v_cmd
