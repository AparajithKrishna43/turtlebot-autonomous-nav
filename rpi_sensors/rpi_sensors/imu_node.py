#!/usr/bin/env python3
"""
MPU6050 IMU ROS 2 Node for Raspberry Pi 5
------------------------------------------
Reads accelerometer + gyroscope data over I2C and publishes:
  - sensor_msgs/Imu on /imu/data

Wiring (MPU6050 → RPi 5):
  VCC → 3.3V (Pin 1)
  GND → GND  (Pin 6)
  SDA → GPIO2 / SDA1 (Pin 3)
  SCL → GPIO3 / SCL1 (Pin 5)

Parameters:
  - i2c_bus      (int, default 1)       — I2C bus number
  - i2c_address  (int, default 0x68)    — MPU6050 I2C address
  - publish_rate (int, default 100)     — publish frequency in Hz
  - accel_range  (int, default 2)       — ±2, 4, 8, or 16 g
  - gyro_range   (int, default 250)     — ±250, 500, 1000, or 2000 °/s

Enable I2C on RPi:
  sudo raspi-config  →  Interface Options  →  I2C  →  Enable
  sudo apt install -y python3-smbus i2c-tools
  i2cdetect -y 1   # should show 0x68
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
import math
import struct
import time


# ── MPU6050 Register Map ──────────────────────────────────────────────
MPU6050_PWR_MGMT_1   = 0x6B
MPU6050_SMPLRT_DIV   = 0x19
MPU6050_CONFIG        = 0x1A
MPU6050_GYRO_CONFIG   = 0x1B
MPU6050_ACCEL_CONFIG  = 0x1C
MPU6050_ACCEL_XOUT_H  = 0x3B
MPU6050_GYRO_XOUT_H   = 0x43
MPU6050_WHO_AM_I      = 0x75

# Accelerometer sensitivity (LSB/g)
ACCEL_SENSITIVITY = {2: 16384.0, 4: 8192.0, 8: 4096.0, 16: 2048.0}

# Gyroscope sensitivity (LSB/(°/s))
GYRO_SENSITIVITY = {250: 131.0, 500: 65.5, 1000: 32.8, 2000: 16.4}

# Accel config register values
ACCEL_RANGE_CONFIG = {2: 0x00, 4: 0x08, 8: 0x10, 16: 0x18}

# Gyro config register values
GYRO_RANGE_CONFIG = {250: 0x00, 500: 0x08, 1000: 0x10, 2000: 0x18}


class MPU6050Driver:
    """Low-level I2C driver for the MPU6050."""

    def __init__(self, bus=1, address=0x68, accel_range=2, gyro_range=250):
        import smbus2
        self.bus = smbus2.SMBus(bus)
        self.address = address
        self.accel_scale = ACCEL_SENSITIVITY[accel_range]
        self.gyro_scale = GYRO_SENSITIVITY[gyro_range]

        # Wake up the MPU6050 (it starts in sleep mode)
        self.bus.write_byte_data(self.address, MPU6050_PWR_MGMT_1, 0x00)
        time.sleep(0.1)

        # Set sample rate divider: rate = 1kHz / (1 + div)
        # div=9 → 100 Hz
        self.bus.write_byte_data(self.address, MPU6050_SMPLRT_DIV, 9)

        # Set DLPF (digital low-pass filter) to ~44 Hz bandwidth
        self.bus.write_byte_data(self.address, MPU6050_CONFIG, 0x03)

        # Set accelerometer range
        self.bus.write_byte_data(
            self.address, MPU6050_ACCEL_CONFIG, ACCEL_RANGE_CONFIG[accel_range]
        )

        # Set gyroscope range
        self.bus.write_byte_data(
            self.address, MPU6050_GYRO_CONFIG, GYRO_RANGE_CONFIG[gyro_range]
        )

        time.sleep(0.1)

    def _read_raw_data(self, register):
        """Read two bytes from the sensor and return a signed 16-bit value."""
        high = self.bus.read_byte_data(self.address, register)
        low = self.bus.read_byte_data(self.address, register + 1)
        value = (high << 8) | low
        # Convert to signed
        if value > 32767:
            value -= 65536
        return value

    def read_accel(self):
        """Read accelerometer data and return (ax, ay, az) in m/s²."""
        ax_raw = self._read_raw_data(MPU6050_ACCEL_XOUT_H)
        ay_raw = self._read_raw_data(MPU6050_ACCEL_XOUT_H + 2)
        az_raw = self._read_raw_data(MPU6050_ACCEL_XOUT_H + 4)

        # Convert from LSB to m/s² (1 g = 9.80665 m/s²)
        g = 9.80665
        ax = (ax_raw / self.accel_scale) * g
        ay = (ay_raw / self.accel_scale) * g
        az = (az_raw / self.accel_scale) * g

        return ax, ay, az

    def read_gyro(self):
        """Read gyroscope data and return (gx, gy, gz) in rad/s."""
        gx_raw = self._read_raw_data(MPU6050_GYRO_XOUT_H)
        gy_raw = self._read_raw_data(MPU6050_GYRO_XOUT_H + 2)
        gz_raw = self._read_raw_data(MPU6050_GYRO_XOUT_H + 4)

        # Convert from LSB to rad/s (°/s → rad/s)
        deg_to_rad = math.pi / 180.0
        gx = (gx_raw / self.gyro_scale) * deg_to_rad
        gy = (gy_raw / self.gyro_scale) * deg_to_rad
        gz = (gz_raw / self.gyro_scale) * deg_to_rad

        return gx, gy, gz

    def verify_identity(self):
        """Check WHO_AM_I register — should return 0x68 for MPU6050."""
        who = self.bus.read_byte_data(self.address, MPU6050_WHO_AM_I)
        return who == 0x68


class ImuNode(Node):
    def __init__(self):
        super().__init__('imu_node')

        # ── Declare parameters ─────────────────────────────────────
        self.declare_parameter('i2c_bus', 1)
        self.declare_parameter('i2c_address', 0x68)
        self.declare_parameter('publish_rate', 100)
        self.declare_parameter('accel_range', 2)
        self.declare_parameter('gyro_range', 250)

        bus = self.get_parameter('i2c_bus').value
        address = self.get_parameter('i2c_address').value
        self.rate = self.get_parameter('publish_rate').value
        accel_range = self.get_parameter('accel_range').value
        gyro_range = self.get_parameter('gyro_range').value

        # ── Publisher ──────────────────────────────────────────────
        self.imu_pub = self.create_publisher(Imu, '/imu/data', 10)

        # ── Initialize MPU6050 ─────────────────────────────────────
        try:
            self.mpu = MPU6050Driver(
                bus=bus,
                address=address,
                accel_range=accel_range,
                gyro_range=gyro_range,
            )

            if self.mpu.verify_identity():
                self.get_logger().info(
                    f'✅ MPU6050 connected on I2C bus {bus}, address 0x{address:02X}'
                )
            else:
                self.get_logger().warn(
                    '⚠️  WHO_AM_I check failed — device may not be an MPU6050'
                )

            self.get_logger().info(
                f'📐 IMU config: accel ±{accel_range}g, gyro ±{gyro_range}°/s, '
                f'{self.rate} Hz'
            )
            self.imu_ok = True

        except Exception as e:
            self.get_logger().error(f'❌ Failed to initialize MPU6050: {e}')
            self.get_logger().error(
                'Check wiring: SDA→Pin3, SCL→Pin5, VCC→3.3V, GND→Pin6. '
                'Enable I2C via: sudo raspi-config → Interface Options → I2C'
            )
            self.imu_ok = False

        # ── Publish timer ──────────────────────────────────────────
        period = 1.0 / self.rate
        self.create_timer(period, self.publish_imu)
        self.msg_count = 0

        # ── Covariance matrices ────────────────────────────────────
        # Diagonal covariance (orientation unknown, accel/gyro estimated)
        # Orientation: set first element to -1 (unknown, no magnetometer)
        self.orientation_cov = [-1.0] + [0.0] * 8

        # Gyro covariance (datasheet noise: 0.05 °/s/√Hz typical)
        gyro_var = (0.05 * math.pi / 180.0) ** 2
        self.gyro_cov = [
            gyro_var, 0.0, 0.0,
            0.0, gyro_var, 0.0,
            0.0, 0.0, gyro_var,
        ]

        # Accel covariance (datasheet noise: 400 µg/√Hz typical for ±2g)
        accel_var = (400e-6 * 9.80665) ** 2
        self.accel_cov = [
            accel_var, 0.0, 0.0,
            0.0, accel_var, 0.0,
            0.0, 0.0, accel_var,
        ]

    def publish_imu(self):
        """Read sensor data and publish Imu message."""
        if not self.imu_ok:
            return

        try:
            ax, ay, az = self.mpu.read_accel()
            gx, gy, gz = self.mpu.read_gyro()

            msg = Imu()
            msg.header.stamp = self.get_clock().now().to_msg()
            msg.header.frame_id = 'imu_link'

            # Orientation — not provided (no magnetometer)
            msg.orientation.x = 0.0
            msg.orientation.y = 0.0
            msg.orientation.z = 0.0
            msg.orientation.w = 0.0
            msg.orientation_covariance = self.orientation_cov

            # Angular velocity (rad/s)
            msg.angular_velocity.x = gx
            msg.angular_velocity.y = gy
            msg.angular_velocity.z = gz
            msg.angular_velocity_covariance = self.gyro_cov

            # Linear acceleration (m/s²)
            msg.linear_acceleration.x = ax
            msg.linear_acceleration.y = ay
            msg.linear_acceleration.z = az
            msg.linear_acceleration_covariance = self.accel_cov

            self.imu_pub.publish(msg)
            self.msg_count += 1

            # Log every 5 seconds
            if self.msg_count % (self.rate * 5) == 0:
                self.get_logger().info(
                    f'📐 IMU [{self.msg_count} msgs] '
                    f'accel=({ax:+6.2f}, {ay:+6.2f}, {az:+6.2f}) m/s²  '
                    f'gyro=({gx:+5.3f}, {gy:+5.3f}, {gz:+5.3f}) rad/s'
                )

        except Exception as e:
            self.get_logger().error(f'IMU read error: {e}')


def main(args=None):
    rclpy.init(args=args)
    node = ImuNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
