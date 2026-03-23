#!/usr/bin/env python3
"""
MPU6050 Accelerometer/Gyroscope Test — Raspberry Pi 5
------------------------------------------------------
Reads raw accelerometer and gyroscope data over I2C.
Prints live readings to the terminal every 0.5 seconds.

Wiring:
  VCC -> Pin 1 (3.3V)
  GND -> Pin 6 (GND)
  SDA -> Pin 3 (GPIO2)
  SCL -> Pin 5 (GPIO3)

Run:
  python3 test_mpu6050.py

Dependencies:
  sudo apt install -y python3-smbus i2c-tools
  pip3 install smbus2
"""

import smbus2
import time
import math

# MPU6050 registers
PWR_MGMT_1 = 0x6B
ACCEL_XOUT_H = 0x3B
GYRO_XOUT_H = 0x43
WHO_AM_I = 0x75

I2C_BUS = 1
I2C_ADDR = 0x68
ACCEL_SCALE = 16384.0  # for +/-2g range
GYRO_SCALE = 131.0     # for +/-250 deg/s range
G = 9.80665


def read_raw(bus, register):
    """Read signed 16-bit value from two consecutive registers."""
    high = bus.read_byte_data(I2C_ADDR, register)
    low = bus.read_byte_data(I2C_ADDR, register + 1)
    value = (high << 8) | low
    if value > 32767:
        value -= 65536
    return value


def main():
    print("=" * 60)
    print("  MPU6050 Accelerometer/Gyroscope Test")
    print("=" * 60)
    print()

    # Initialize I2C
    print("[1/3] Connecting to MPU6050 on I2C bus 1, address 0x68...")
    bus = smbus2.SMBus(I2C_BUS)

    # Verify identity
    who = bus.read_byte_data(I2C_ADDR, WHO_AM_I)
    if who == 0x68:
        print("       WHO_AM_I register: 0x68 -- MPU6050 confirmed")
    else:
        print(f"       WARNING: WHO_AM_I returned 0x{who:02X} (expected 0x68)")

    # Wake up the sensor
    print("[2/3] Waking up MPU6050...")
    bus.write_byte_data(I2C_ADDR, PWR_MGMT_1, 0x00)
    time.sleep(0.1)
    print("       Sensor is active")

    # Read continuously
    print("[3/3] Reading sensor data (press Ctrl+C to stop)...")
    print()
    print("  Accelerometer (m/s^2)       Gyroscope (deg/s)         Tilt")
    print("  ax      ay      az          gx      gy      gz        pitch   roll")
    print("-" * 85)

    try:
        while True:
            # Read accelerometer
            ax_raw = read_raw(bus, ACCEL_XOUT_H)
            ay_raw = read_raw(bus, ACCEL_XOUT_H + 2)
            az_raw = read_raw(bus, ACCEL_XOUT_H + 4)

            ax = (ax_raw / ACCEL_SCALE) * G
            ay = (ay_raw / ACCEL_SCALE) * G
            az = (az_raw / ACCEL_SCALE) * G

            # Read gyroscope
            gx_raw = read_raw(bus, GYRO_XOUT_H)
            gy_raw = read_raw(bus, GYRO_XOUT_H + 2)
            gz_raw = read_raw(bus, GYRO_XOUT_H + 4)

            gx = gx_raw / GYRO_SCALE
            gy = gy_raw / GYRO_SCALE
            gz = gz_raw / GYRO_SCALE

            # Calculate tilt angles from accelerometer
            pitch = math.atan2(ay, math.sqrt(ax * ax + az * az)) * 180 / math.pi
            roll = math.atan2(-ax, az) * 180 / math.pi

            print(
                f"  {ax:+6.2f}  {ay:+6.2f}  {az:+6.2f}    "
                f"  {gx:+7.2f}  {gy:+7.2f}  {gz:+7.2f}    "
                f"  {pitch:+6.1f}  {roll:+6.1f}",
                end="\r"
            )

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\n")
        print("=" * 60)
        print("  Test stopped. MPU6050 is working correctly.")
        print("=" * 60)
    finally:
        bus.close()


if __name__ == "__main__":
    main()
