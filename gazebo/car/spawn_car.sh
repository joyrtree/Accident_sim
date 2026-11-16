#!/usr/bin/env bash
# Put the car on the aisle 25 m west of the crossing point and connect its topics to ROS 2.
#   bash gazebo/car/spawn_car.sh          # first time: move the patrol robot aside, spawn the car, start the bridge
#   bash gazebo/car/spawn_car.sh reset    # between runs: put the car back on the start point
# NOT YET RUN ON A REAL GAZEBO SETUP.
source "$(dirname "$0")/../common.sh" || exit 1
START_X=-52.0; START_Y=50.2
Z=$(python3 -c "print($(terrain_z $START_X $START_Y) + 0.10)")
if [ "$1" = "reset" ]; then
  ros2 topic pub --once /model/aeb_car/cmd_vel geometry_msgs/msg/Twist '{}' >/dev/null
  gz_set_pose aeb_car "$START_X" "$START_Y" "$Z" 0.0
  exit 0
fi
# the senior's robot spawns in the same aisle; park it out of the way (north-west corner of the lot)
gz_set_pose patrol_bot -60.0 58.0 "$(python3 -c "print($(terrain_z -60.0 58.0) + 0.10)")" 0.0
ros2 run ros_gz_sim create -world "$WORLD" -name aeb_car -file "$REPO/gazebo/car/aeb_car.sdf" \
  -x "$START_X" -y "$START_Y" -z "$Z" -Y 0.0
echo "bridge running (Ctrl-C to stop): /model/aeb_car/cmd_vel, /model/aeb_car/odometry, /aeb_car/scan"
ros2 run ros_gz_bridge parameter_bridge \
  '/model/aeb_car/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist' \
  '/model/aeb_car/odometry@nav_msgs/msg/Odometry[gz.msgs.Odometry' \
  '/aeb_car/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan'
