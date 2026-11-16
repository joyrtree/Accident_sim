"""Longitudinal stopping model and robot <-> car scale conversion (no ROS).

Static obstacle, constant approach speed v, AEB triggers when gap / v < ttc_th:
    d_trigger = v * ttc_th                 (plus up to one sensor period of lateness)
    d_stop    = v * delay + v^2 / (2 a)
    stop_gap  = d_trigger - v * T_sensor - d_stop      (negative = collision)
"""
import math


def stop_distance(v, delay, decel):
    return v * delay + v * v / (2.0 * decel)


def stop_gap(v, ttc_th, delay, decel, sensor_period=0.0, range_err=0.0):
    """Worst-case remaining gap [m] after the stop: the trigger is seen one sensor period late
    and the sensor reads `range_err` metres too far (half the range resolution for a radar)."""
    return v * ttc_th - v * sensor_period - range_err - stop_distance(v, delay, decel)


def min_ttc_th(v, delay, decel, margin, sensor_period=0.0, range_err=0.0):
    """Smallest TTC threshold [s] that still leaves `margin` metres at speed v."""
    return (margin + range_err + stop_distance(v, delay, decel)) / v + sensor_period


def scale_factors(car_length, car_speed, robot_length, robot_speed):
    """Scale ratios car/robot. Time and acceleration follow from length and speed."""
    lam_l = car_length / robot_length
    lam_v = car_speed / robot_speed
    return {'length': lam_l, 'speed': lam_v, 'time': lam_l / lam_v, 'accel': lam_v * lam_v / lam_l}


def to_car(s, time=None, length=None, accel=None):
    """Convert robot-scale quantities to car scale."""
    out = {}
    if time is not None:
        out['time'] = time * s['time']
    if length is not None:
        out['length'] = length * s['length']
    if accel is not None:
        out['accel'] = accel * s['accel']
    return out


if __name__ == '__main__':
    s = scale_factors(4.5, 50 / 3.6, 0.14, 0.10)
    print('scale (car / TurtleBot3 Burger @0.10 m/s, car 4.5 m @50 km/h):')
    for k, v in s.items():
        print('  %-6s x %.3f' % (k, v))
    print('car TTC 2.0 s  <->  robot TTC %.1f s' % (2.0 / s['time']))
    print('car 6 m/s^2    <->  robot %.4f m/s^2' % (6.0 / s['accel']))
