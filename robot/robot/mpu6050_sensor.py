"""
MPU6050 — Accelerometer & Gyroscope
Reads I2C config from config.py.
If AUTO_DETECT is True, scans the I2C bus to find the MPU6050 automatically.
Edit config.py to match your wiring — no changes needed here.
"""

import smbus2
import math
import time
import logging
from config import IMU

logger = logging.getLogger(__name__)

PWR_MGMT_1   = 0x6B
ACCEL_XOUT_H = 0x3B
GYRO_XOUT_H  = 0x43
GYRO_CONFIG  = 0x1B
ACCEL_CONFIG = 0x1C
WHO_AM_I     = 0x75

GYRO_FS_250  = 0x00
ACCEL_FS_2G  = 0x00
GYRO_SCALE   = 131.0
ACCEL_SCALE  = 16384.0


def scan_i2c(bus_num: int) -> list:
    """Scan I2C bus and return list of detected device addresses."""
    found = []
    bus = smbus2.SMBus(bus_num)
    for addr in range(0x03, 0x78):
        try:
            bus.read_byte(addr)
            found.append(addr)
        except OSError:
            pass
    bus.close()
    return found


def find_mpu6050(bus_num: int) -> int:
    """
    Scan the I2C bus and return the address of the MPU6050.
    MPU6050 always responds at 0x68 or 0x69.
    Returns the address if found, raises RuntimeError if not found.
    """
    logger.info(f"Scanning I2C bus {bus_num} for MPU6050...")
    devices = scan_i2c(bus_num)
    logger.info(f"Devices found on I2C bus: {[hex(d) for d in devices]}")

    for addr in [0x68, 0x69]:
        if addr in devices:
            # Verify it's actually an MPU6050 via WHO_AM_I register
            bus = smbus2.SMBus(bus_num)
            try:
                who = bus.read_byte_data(addr, WHO_AM_I)
                if who == 0x68:
                    logger.info(f"MPU6050 found at address {hex(addr)}")
                    bus.close()
                    return addr
            except OSError:
                pass
            finally:
                bus.close()

    raise RuntimeError(
        f"MPU6050 not found on I2C bus {bus_num}. "
        f"Devices detected: {[hex(d) for d in devices]}. "
        "Check wiring: SDA->Pin3 (GPIO2), SCL->Pin5 (GPIO3), VCC->3.3V, GND->GND. "
        "Also ensure I2C is enabled: sudo raspi-config -> Interface Options -> I2C -> Enable"
    )


class MPU6050:
    def __init__(self, bus_num: int = None, address: int = None):
        bus_num = bus_num or IMU["I2C_BUS"]

        if IMU.get("AUTO_DETECT", True):
            address = find_mpu6050(bus_num)
        else:
            address = address or IMU["ADDRESS"]

        self.bus  = smbus2.SMBus(bus_num)
        self.addr = address

        # Wake up sensor
        self.bus.write_byte_data(self.addr, PWR_MGMT_1, 0x00)
        time.sleep(0.1)

        # Set ranges
        self.bus.write_byte_data(self.addr, GYRO_CONFIG,  GYRO_FS_250)
        self.bus.write_byte_data(self.addr, ACCEL_CONFIG, ACCEL_FS_2G)

        self._gyro_offset  = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self._accel_offset = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self._heading      = 0.0
        self._last_time    = time.time()

        logger.info(f"MPU6050 initialized at I2C bus {bus_num}, address {hex(address)}.")

    def _read_word(self, reg: int) -> int:
        high = self.bus.read_byte_data(self.addr, reg)
        low  = self.bus.read_byte_data(self.addr, reg + 1)
        val  = (high << 8) | low
        return val - 65536 if val > 32767 else val

    def read_accel(self) -> dict:
        return {
            'x': (self._read_word(ACCEL_XOUT_H)     / ACCEL_SCALE) - self._accel_offset['x'],
            'y': (self._read_word(ACCEL_XOUT_H + 2) / ACCEL_SCALE) - self._accel_offset['y'],
            'z': (self._read_word(ACCEL_XOUT_H + 4) / ACCEL_SCALE) - self._accel_offset['z'],
        }

    def read_gyro(self) -> dict:
        return {
            'x': (self._read_word(GYRO_XOUT_H)     / GYRO_SCALE) - self._gyro_offset['x'],
            'y': (self._read_word(GYRO_XOUT_H + 2) / GYRO_SCALE) - self._gyro_offset['y'],
            'z': (self._read_word(GYRO_XOUT_H + 4) / GYRO_SCALE) - self._gyro_offset['z'],
        }

    def get_tilt(self) -> dict:
        a = self.read_accel()
        roll  = math.degrees(math.atan2(a['y'], a['z']))
        pitch = math.degrees(math.atan2(-a['x'], math.sqrt(a['y']**2 + a['z']**2)))
        return {'roll': roll, 'pitch': pitch}

    def update_heading(self) -> float:
        now = time.time()
        dt  = now - self._last_time
        self._last_time = now
        gyro = self.read_gyro()
        self._heading = (self._heading + gyro['z'] * dt) % 360
        return self._heading

    def reset_heading(self):
        self._heading   = 0.0
        self._last_time = time.time()
        logger.info("Heading reset to 0°.")

    def get_heading(self) -> float:
        return self._heading

    def calibrate(self, samples: int = 500):
        logger.info(f"Calibrating MPU6050 — keep robot still on flat surface...")
        gx = gy = gz = ax = ay = az = 0.0
        for _ in range(samples):
            g = self.read_gyro()
            a = self.read_accel()
            gx += g['x']; gy += g['y']; gz += g['z']
            ax += a['x']; ay += a['y']; az += a['z']
            time.sleep(0.002)
        self._gyro_offset  = {'x': gx/samples, 'y': gy/samples, 'z': gz/samples}
        self._accel_offset = {'x': ax/samples, 'y': ay/samples, 'z': (az/samples) - 1.0}
        logger.info(f"Calibration done. Gyro: {self._gyro_offset}, Accel: {self._accel_offset}")
