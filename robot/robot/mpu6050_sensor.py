"""
MPU6050 — Accelerometer & Gyroscope
I2C Address: 0x68 (AD0 low) or 0x69 (AD0 high)
Provides: heading estimation, tilt detection, angular velocity
"""

import smbus2
import math
import time
import logging

logger = logging.getLogger(__name__)

# ── MPU6050 Register Map ────────────────────────────
MPU6050_ADDR    = 0x68
PWR_MGMT_1      = 0x6B
ACCEL_XOUT_H    = 0x3B
GYRO_XOUT_H     = 0x43
GYRO_CONFIG     = 0x1B
ACCEL_CONFIG    = 0x1C

# Full-scale ranges
GYRO_FS_250     = 0x00   # ±250 °/s  → 131 LSB/(°/s)
ACCEL_FS_2G     = 0x00   # ±2g       → 16384 LSB/g

GYRO_SCALE      = 131.0
ACCEL_SCALE     = 16384.0


class MPU6050:
    def __init__(self, bus_num: int = 1, address: int = MPU6050_ADDR):
        self.bus = smbus2.SMBus(bus_num)
        self.addr = address

        # Wake up sensor
        self.bus.write_byte_data(self.addr, PWR_MGMT_1, 0x00)
        time.sleep(0.1)

        # Set ranges
        self.bus.write_byte_data(self.addr, GYRO_CONFIG,  GYRO_FS_250)
        self.bus.write_byte_data(self.addr, ACCEL_CONFIG, ACCEL_FS_2G)

        # Calibration offsets (run calibrate() on flat surface)
        self._gyro_offset = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self._accel_offset = {'x': 0.0, 'y': 0.0, 'z': 0.0}

        # Heading integration state
        self._heading = 0.0
        self._last_time = time.time()

        logger.info("MPU6050 initialized.")

    # ── Raw reads ───────────────────────────────────
    def _read_word(self, reg: int) -> int:
        high = self.bus.read_byte_data(self.addr, reg)
        low  = self.bus.read_byte_data(self.addr, reg + 1)
        val  = (high << 8) | low
        return val - 65536 if val > 32767 else val

    def read_accel(self) -> dict:
        """Return acceleration in g."""
        return {
            'x': (self._read_word(ACCEL_XOUT_H)     / ACCEL_SCALE) - self._accel_offset['x'],
            'y': (self._read_word(ACCEL_XOUT_H + 2) / ACCEL_SCALE) - self._accel_offset['y'],
            'z': (self._read_word(ACCEL_XOUT_H + 4) / ACCEL_SCALE) - self._accel_offset['z'],
        }

    def read_gyro(self) -> dict:
        """Return angular velocity in °/s."""
        return {
            'x': (self._read_word(GYRO_XOUT_H)     / GYRO_SCALE) - self._gyro_offset['x'],
            'y': (self._read_word(GYRO_XOUT_H + 2) / GYRO_SCALE) - self._gyro_offset['y'],
            'z': (self._read_word(GYRO_XOUT_H + 4) / GYRO_SCALE) - self._gyro_offset['z'],
        }

    # ── Derived data ────────────────────────────────
    def get_tilt(self) -> dict:
        """Return roll and pitch in degrees from accelerometer."""
        a = self.read_accel()
        roll  = math.degrees(math.atan2(a['y'], a['z']))
        pitch = math.degrees(math.atan2(-a['x'], math.sqrt(a['y']**2 + a['z']**2)))
        return {'roll': roll, 'pitch': pitch}

    def update_heading(self) -> float:
        """
        Integrate gyro Z to update yaw heading.
        Call frequently (e.g., in a loop) for accurate tracking.
        Returns current heading in degrees (0–360).
        """
        now = time.time()
        dt = now - self._last_time
        self._last_time = now

        gyro = self.read_gyro()
        self._heading += gyro['z'] * dt
        self._heading %= 360
        return self._heading

    def reset_heading(self):
        """Reset heading to 0 (call when robot is pointing forward)."""
        self._heading = 0.0
        self._last_time = time.time()
        logger.info("Heading reset to 0°.")

    def get_heading(self) -> float:
        return self._heading

    # ── Calibration ─────────────────────────────────
    def calibrate(self, samples: int = 500):
        """
        Calibrate gyro and accel offsets.
        Keep robot perfectly still on flat surface during calibration.
        """
        logger.info(f"Calibrating MPU6050 with {samples} samples — keep robot still...")
        gx = gy = gz = 0.0
        ax = ay = az = 0.0

        for _ in range(samples):
            g = self.read_gyro()
            a = self.read_accel()
            gx += g['x']; gy += g['y']; gz += g['z']
            ax += a['x']; ay += a['y']; az += a['z']
            time.sleep(0.002)

        self._gyro_offset  = {'x': gx/samples, 'y': gy/samples, 'z': gz/samples}
        # For accel, Z should read 1g, X and Y should read 0
        self._accel_offset = {'x': ax/samples, 'y': ay/samples, 'z': (az/samples) - 1.0}

        logger.info(f"Calibration done. Gyro offsets: {self._gyro_offset}")
        logger.info(f"Accel offsets: {self._accel_offset}")
