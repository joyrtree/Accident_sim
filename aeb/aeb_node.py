#!/usr/bin/env python3
"""ROS 2 AEB test node: drive straight at v_set, brake when TTC < ttc_th, log everything.

Run as a plain script after sourcing ROS (no colcon build needed):

  python3 aeb/aeb_node.py --ros-args -p v_set:=0.10 -p ttc_th:=2.0 -p odom_topic:=/odom

Works with the AutoRace Gazebo Classic sim (/odom) and the Paldal parking sim
(odom_topic:=/ground_truth/odom, launched with use_lidar:=true navigation:=false).
Each run appends one row to results/aeb_runs.csv and writes a per-tick log.
"""
import csv
import math
import os
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Point
from sensor_msgs.msg import LaserScan
from visualization_msgs.msg import Marker

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aeb_core import (STOPPED, AebController, RadarModel, cone_distance,  # noqa: E402
                      front_distance)

SUMMARY_FIELDS = ['run_id', 'sim', 'sensor', 'v_set', 'ttc_th', 'a_brake', 'brake_delay', 'v_trigger',
                  'd_trigger', 'stop_gap', 'min_gap', 'min_ttc', 'collided', 'result']


class AebNode(Node):
    def __init__(self):
        super().__init__('aeb_node')
        p = self.declare_parameter
        self.v_set = p('v_set', 0.10).value
        self.ttc_th = p('ttc_th', 2.0).value
        self.a_brake = p('a_brake', 0.0).value
        self.brake_delay = p('brake_delay', 0.0).value
        self.d_min = p('d_min', 0.0).value
        self.half_width = p('half_width', 0.12).value          # corridor half width [m]
        self.front_offset = p('front_offset', 0.10).value      # lidar -> front bumper [m]
        self.collision_gap = p('collision_gap', 0.01).value    # gap below this counts as a hit [m]
        self.max_run_s = p('max_run_s', 120.0).value
        self.rate_hz = p('rate_hz', 20.0).value
        self.sim_name = p('sim', 'paldal').value
        # sensor:=radar  -> AEB sees the virtual LiDAR through a radar model (wide beam, coarse, slow)
        # sensor:=lidar  -> AEB sees the corridor distance directly (ideal-sensor baseline)
        self.sensor = p('sensor', 'radar').value
        self.radar_half_fov = math.radians(p('radar_half_fov_deg', 60.0).value)
        self.radar = RadarModel(p('radar_res', 0.75).value, p('radar_hz', 10.0).value,
                                p('radar_max', 5.0).value)
        self.out_dir = p('out_dir', os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                 '..', 'results')).value
        odom_topic = p('odom_topic', '/odom').value
        scan_topic = p('scan_topic', '/scan').value
        cmd_topic = p('cmd_topic', '/cmd_vel').value

        self.ctrl = AebController(self.v_set, self.ttc_th, self.a_brake, self.brake_delay, self.d_min,
                                  a_accel=p('a_accel', 0.5).value)   # cruise ramp-up [m/s^2]
        self.gap = None            # true bumper-to-obstacle gap in the driving corridor
        self.beam = None           # nearest range inside the radar beam
        self.speed = None
        self.t0 = None
        self.done = False
        self.result = 'timeout'
        self.pub = self.create_publisher(Twist, cmd_topic, 10)
        self.create_subscription(LaserScan, scan_topic, self.on_scan, qos_profile_sensor_data)
        # for RViz (gazebo/radar_view.sh): the LiDAR points the radar beam covers, and the beam outline
        self.scan_pub = self.create_publisher(LaserScan, '/aeb/radar_scan', 10)
        self.fov_pub = self.create_publisher(Marker, '/aeb/radar_fov', 10)
        self.scan_frame = None
        self.create_subscription(Odometry, odom_topic, self.on_odom, qos_profile_sensor_data)

        os.makedirs(self.out_dir, exist_ok=True)
        self.run_id = time.strftime('%Y%m%d_%H%M%S')
        self.log_path = os.path.join(self.out_dir, 'aeb_log_%s.csv' % self.run_id)
        self.log_file = open(self.log_path, 'w', newline='')
        self.log = csv.writer(self.log_file)
        self.log.writerow(['t', 'true_gap', 'sensed', 'speed', 'ttc', 'v_cmd', 'state'])
        self.dt = 1.0 / self.rate_hz
        self.create_timer(self.dt, self.on_tick)
        self.get_logger().info('AEB v_set=%.3f ttc_th=%.2f, waiting for %s and %s'
                               % (self.v_set, self.ttc_th, scan_topic, odom_topic))

    def on_scan(self, msg):
        self.gap = front_distance(msg.ranges, msg.angle_min, msg.angle_increment, self.half_width,
                                  self.front_offset, msg.range_min, msg.range_max)
        self.beam = cone_distance(msg.ranges, msg.angle_min, msg.angle_increment, self.radar_half_fov,
                                  msg.range_min, msg.range_max)
        self.scan_frame = msg.header.frame_id
        cut = LaserScan(header=msg.header, angle_min=msg.angle_min, angle_max=msg.angle_max,
                        angle_increment=msg.angle_increment, time_increment=msg.time_increment,
                        scan_time=msg.scan_time, range_min=msg.range_min, range_max=msg.range_max)
        cut.ranges = [r if abs(math.atan2(math.sin(a), math.cos(a))) <= self.radar_half_fov and r <= self.radar.max_range
                      else float('inf')
                      for r, a in ((r, msg.angle_min + i * msg.angle_increment) for i, r in enumerate(msg.ranges))]
        self.scan_pub.publish(cut)

    def publish_fov(self, sensed):
        """Beam outline (+-half_fov out to radar_max) in green, and the range the radar reports in red."""
        if self.scan_frame is None:
            return
        for mid, r, rgb in ((0, self.radar.max_range, (0.2, 0.9, 0.2)), (1, sensed, (1.0, 0.15, 0.1))):
            m = Marker(type=Marker.LINE_STRIP, id=mid, ns='radar')
            m.header.frame_id = self.scan_frame
            m.header.stamp = self.get_clock().now().to_msg()
            m.scale.x = 0.03
            m.color.r, m.color.g, m.color.b, m.color.a = (*rgb, 1.0)
            m.pose.orientation.w = 1.0
            if math.isfinite(r):
                arc = [-self.radar_half_fov + k * 2 * self.radar_half_fov / 30 for k in range(31)]
                pts = [(r * math.cos(a), r * math.sin(a)) for a in arc]
                if mid == 0:
                    pts = [(0.0, 0.0)] + pts + [(0.0, 0.0)]
                m.points = [Point(x=x, y=y, z=0.0) for x, y in pts]
            else:
                m.action = Marker.DELETE
            self.fov_pub.publish(m)

    def on_odom(self, msg):
        self.speed = msg.twist.twist.linear.x

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def on_tick(self):
        if self.done or self.gap is None or self.beam is None or self.speed is None:
            return
        t = self.now()
        if self.t0 is None:
            self.t0 = t
        t -= self.t0
        sensed = self.radar.update(t, self.beam) if self.sensor == 'radar' else self.gap
        v_cmd = self.ctrl.step(t, self.dt, sensed, self.speed)
        self.publish_fov(sensed)
        self.min_true_gap = min(getattr(self, 'min_true_gap', float('inf')), self.gap)
        msg = Twist()
        msg.linear.x = float(v_cmd)
        self.pub.publish(msg)
        cur_ttc = sensed / self.speed if self.speed > 1e-3 and math.isfinite(sensed) else float('inf')
        self.log.writerow(['%.3f' % t, '%.4f' % self.gap, '%.4f' % sensed, '%.4f' % self.speed, '%.3f' % cur_ttc,
                           '%.4f' % v_cmd, self.ctrl.state])
        if self.ctrl.state == STOPPED:
            self.result = 'stopped'
            self.finish()
        elif t > self.max_run_s:
            self.finish()

    def finish(self):
        if self.done:
            return
        self.done = True
        self.pub.publish(Twist())
        c = self.ctrl
        min_true = getattr(self, 'min_true_gap', float('inf'))
        collided = min_true <= self.collision_gap
        row = {'run_id': self.run_id, 'sim': self.sim_name, 'sensor': self.sensor, 'v_set': self.v_set, 'ttc_th': self.ttc_th,
               'a_brake': self.a_brake, 'brake_delay': self.brake_delay, 'v_trigger': c.v_trigger,
               'd_trigger': c.d_trigger, 'stop_gap': self.gap, 'min_gap': min_true,
               'min_ttc': c.min_ttc, 'collided': int(collided), 'result': self.result}
        path = os.path.join(self.out_dir, 'aeb_runs.csv')
        new = not os.path.exists(path)
        with open(path, 'a', newline='') as f:
            w = csv.DictWriter(f, fieldnames=SUMMARY_FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)
        self.log_file.close()
        self.get_logger().info('%s: stop_gap=%.3f m, min_ttc=%.2f s, collided=%s -> %s'
                               % (self.result, self.gap, c.min_ttc, collided, path))


def main():
    rclpy.init()
    node = AebNode()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        node.result = 'aborted'
    finally:
        node.finish()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
