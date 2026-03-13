#!/usr/bin/env python3
"""
Auto-Drive Script for TurtleBot Simulation
-------------------------------------------
Makes the robot explore autonomously using LIDAR data for obstacle avoidance.
Prints real-time pose, velocity, and SLAM status to the terminal.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry, OccupancyGrid
import math
import time


class AutoDriver(Node):
    def __init__(self):
        super().__init__('auto_driver')

        # Publishers
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Subscribers
        self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)
        self.create_subscription(Odometry, '/odom', self.odom_callback, 10)
        self.create_subscription(OccupancyGrid, '/map', self.map_callback, 10)

        # State
        self.scan_data = None
        self.position = {'x': 0.0, 'y': 0.0, 'yaw': 0.0}
        self.map_cells = 0
        self.linear_vel = 0.0
        self.angular_vel = 0.0
        self.state = 'FORWARD'
        self.total_distance = 0.0
        self.last_pos = None
        self.start_time = time.time()

        # Stuck detection
        self.stuck_counter = 0          # increments when robot barely moves
        self.backup_ticks = 0           # countdown for backup maneuver
        self.turn_ticks = 0             # countdown for post-backup turn
        self.last_odom_x = 0.0
        self.last_odom_y = 0.0

        # Drive timer — 10 Hz control loop
        self.create_timer(0.1, self.drive_loop)

        # Print timer — 1 Hz status output
        self.create_timer(1.0, self.print_status)

        self.get_logger().info('🤖 AutoDriver started — exploring with obstacle avoidance')
        print()
        print('=' * 70)
        print('  🤖  TurtleBot Auto-Drive — Real-Time Output')
        print('=' * 70)
        print('  The robot will drive forward and turn to avoid obstacles.')
        print('  Press Ctrl+C to stop.')
        print('=' * 70)
        print()

    def scan_callback(self, msg):
        self.scan_data = msg

    def odom_callback(self, msg):
        pos = msg.pose.pose.position
        orient = msg.pose.pose.orientation

        # Compute yaw from quaternion
        siny_cosp = 2.0 * (orient.w * orient.z + orient.x * orient.y)
        cosy_cosp = 1.0 - 2.0 * (orient.y * orient.y + orient.z * orient.z)
        yaw = math.atan2(siny_cosp, cosy_cosp)

        # Track distance traveled
        if self.last_pos is not None:
            dx = pos.x - self.last_pos[0]
            dy = pos.y - self.last_pos[1]
            self.total_distance += math.sqrt(dx * dx + dy * dy)
        self.last_pos = (pos.x, pos.y)

        self.position = {'x': pos.x, 'y': pos.y, 'yaw': math.degrees(yaw)}

    def map_callback(self, msg):
        # Count explored cells (not unknown = -1)
        self.map_cells = sum(1 for c in msg.data if c != -1)

    def get_scan_regions(self):
        """Split LIDAR scan into regions for obstacle avoidance."""
        if self.scan_data is None:
            return {'front': 10.0, 'front_left': 10.0, 'front_right': 10.0,
                    'left': 10.0, 'right': 10.0}

        ranges = self.scan_data.ranges
        n = len(ranges)

        def safe_min(region):
            valid = [r for r in region if not math.isinf(r) and not math.isnan(r) and r > 0.05]
            return min(valid) if valid else 10.0

        # front: ±20° centered ahead (narrower for precision)
        front_slice = list(ranges[0:n // 18]) + list(ranges[-n // 18:])
        # front_left: 20°–60°
        front_left_slice = list(ranges[n // 18: n // 6])
        # front_right: 300°–340°
        front_right_slice = list(ranges[5 * n // 6: 17 * n // 18])
        # left: 60°–120°
        left_slice = list(ranges[n // 6: n // 3])
        # right: 240°–300°
        right_slice = list(ranges[2 * n // 3: 5 * n // 6])

        return {
            'front': safe_min(front_slice),
            'front_left': safe_min(front_left_slice),
            'front_right': safe_min(front_right_slice),
            'left': safe_min(left_slice),
            'right': safe_min(right_slice),
        }

    def drive_loop(self):
        """Reactive obstacle-avoidance control loop with backup recovery."""
        twist = Twist()
        regions = self.get_scan_regions()

        # ── Thresholds ────────────────────────────────────────────
        emergency_dist = 0.25   # too close — must back up
        turn_dist = 0.50        # obstacle ahead — turn
        side_warn_dist = 0.35   # side wall — gentle steer away

        # ── Stuck detection (checked every tick at 10 Hz) ─────────
        dx = abs(self.position['x'] - self.last_odom_x)
        dy = abs(self.position['y'] - self.last_odom_y)
        moved = math.sqrt(dx * dx + dy * dy)
        self.last_odom_x = self.position['x']
        self.last_odom_y = self.position['y']

        if moved < 0.001 and self.state != 'BACKUP':
            self.stuck_counter += 1
        else:
            self.stuck_counter = 0

        # If stuck for ~2 seconds (20 ticks at 10 Hz), force backup
        if self.stuck_counter > 20:
            self.backup_ticks = 15      # back up for 1.5s
            self.turn_ticks = 20        # then spin for 2s
            self.stuck_counter = 0

        # ── State machine ─────────────────────────────────────────

        # Priority 1: Backup maneuver (emergency or stuck recovery)
        if self.backup_ticks > 0:
            self.state = 'BACKUP'
            twist.linear.x = -0.15
            twist.angular.z = 0.0
            self.backup_ticks -= 1
        elif self.turn_ticks > 0:
            self.state = 'SPIN'
            twist.linear.x = 0.0
            # Spin toward the side with more room
            if regions['right'] > regions['left']:
                twist.angular.z = -1.0
            else:
                twist.angular.z = 1.0
            self.turn_ticks -= 1

        # Priority 2: Emergency — too close to obstacle ahead
        elif regions['front'] < emergency_dist:
            self.backup_ticks = 12      # back up 1.2s
            self.turn_ticks = 15        # then spin 1.5s
            self.state = 'BACKUP'
            twist.linear.x = -0.15
            twist.angular.z = 0.0

        # Priority 3: Obstacle ahead — turn in place
        elif regions['front'] < turn_dist or \
             regions['front_left'] < turn_dist * 0.7 or \
             regions['front_right'] < turn_dist * 0.7:
            twist.linear.x = 0.02      # creep forward slightly

            if regions['right'] > regions['left']:
                self.state = 'TURN RIGHT'
                twist.angular.z = -0.8
            else:
                self.state = 'TURN LEFT'
                twist.angular.z = 0.8

        # Priority 4: Clear ahead — cruise forward
        else:
            self.state = 'FORWARD'
            twist.linear.x = 0.22
            twist.angular.z = 0.0

            # Gentle wall-following corrections
            if regions['left'] < side_warn_dist:
                twist.angular.z = -0.4
            elif regions['right'] < side_warn_dist:
                twist.angular.z = 0.4
            elif regions['front_left'] < side_warn_dist:
                twist.angular.z = -0.2
            elif regions['front_right'] < side_warn_dist:
                twist.angular.z = 0.2

        self.linear_vel = twist.linear.x
        self.angular_vel = twist.angular.z
        self.cmd_pub.publish(twist)

    def print_status(self):
        """Print real-time status to terminal."""
        elapsed = time.time() - self.start_time
        mins, secs = divmod(int(elapsed), 60)

        regions = self.get_scan_regions()

        print(
            f'[{mins:02d}:{secs:02d}] '
            f'State: {self.state:<12s} | '
            f'Pos: ({self.position["x"]:+6.2f}, {self.position["y"]:+6.2f}) '
            f'Yaw: {self.position["yaw"]:+7.1f}° | '
            f'Vel: {self.linear_vel:.2f} m/s | '
            f'LIDAR [F:{regions["front"]:4.2f} L:{regions["left"]:4.2f} R:{regions["right"]:4.2f}] | '
            f'Map: {self.map_cells} cells | '
            f'Dist: {self.total_distance:.1f}m'
        )


def main():
    rclpy.init()
    node = AutoDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        print('\n\n🛑 Stopping robot...')
        # Send zero velocity
        stop = Twist()
        node.cmd_pub.publish(stop)
        time.sleep(0.2)
        node.cmd_pub.publish(stop)
    finally:
        node.destroy_node()
        rclpy.shutdown()
        print('✅ AutoDriver stopped.\n')


if __name__ == '__main__':
    main()
