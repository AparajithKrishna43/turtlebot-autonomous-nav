"""
Navigator — Point-to-Point Navigation
Uses:
  - MPU6050 gyro for heading control (yaw integration)
  - Encoder-less time-based distance estimation
  - Camera feedback for obstacle avoidance mid-route
"""

import time
import logging
import math

logger = logging.getLogger(__name__)

# ── Tuning Parameters ───────────────────────────────
ROBOT_SPEED_CM_PER_SEC = 20.0   # Calibrate: measure actual speed at DEFAULT_SPEED
TURN_DEG_PER_SEC       = 90.0   # Calibrate: measure actual turn rate at DEFAULT_SPEED
HEADING_TOLERANCE_DEG  =  5.0   # Acceptable heading error
HEADING_KP             =  0.4   # Proportional gain for heading correction

# Obstacle avoidance parameters
AVOID_BACKUP_SEC       =  0.4
AVOID_TURN_SEC         =  0.5


class Navigator:
    def __init__(self, motors, imu, camera):
        self.motors  = motors
        self.imu     = imu
        self.camera  = camera
        self._paused = False

    # ── Heading control ─────────────────────────────
    def _turn_to_heading(self, target_deg: float, timeout: float = 5.0):
        """
        Turn robot to face target_deg (absolute, 0=forward).
        Uses gyro feedback for accuracy.
        """
        self.imu.reset_heading()
        self.imu.update_heading()
        start = time.time()

        while True:
            current = self.imu.update_heading()
            error   = self._heading_error(current, target_deg)

            if abs(error) < HEADING_TOLERANCE_DEG:
                break
            if time.time() - start > timeout:
                logger.warning("Turn timeout reached.")
                break

            # Proportional speed control
            turn_speed = min(100, max(30, int(abs(error) * HEADING_KP + 30)))

            if error > 0:
                self.motors.turn_right(turn_speed)
            else:
                self.motors.turn_left(turn_speed)

            time.sleep(0.02)

        self.motors.stop()
        logger.info(f"Heading achieved: {self.imu.get_heading():.1f}° (target {target_deg:.1f}°)")

    @staticmethod
    def _heading_error(current: float, target: float) -> float:
        """Shortest angular difference, signed (-180 to +180)."""
        err = (target - current) % 360
        if err > 180:
            err -= 360
        return err

    # ── Distance travel ─────────────────────────────
    def _drive_distance(self, distance_cm: float):
        """
        Drive forward for a calculated time based on speed constant.
        Continuously corrects heading using gyro.
        """
        duration = distance_cm / ROBOT_SPEED_CM_PER_SEC
        self.imu.reset_heading()
        target_heading = 0.0  # maintain straight heading
        start = time.time()

        while time.time() - start < duration:
            if self._paused:
                self.motors.stop()
                time.sleep(0.1)
                continue

            # Heading correction
            current = self.imu.update_heading()
            error   = self._heading_error(current, target_heading)

            if abs(error) > HEADING_TOLERANCE_DEG:
                # Differential speed correction
                left_speed  = self.motors.speed - int(error * HEADING_KP * 10)
                right_speed = self.motors.speed + int(error * HEADING_KP * 10)
                left_speed  = max(20, min(100, left_speed))
                right_speed = max(20, min(100, right_speed))
                self.motors._set_left(True,  left_speed)
                self.motors._set_right(True, right_speed)
            else:
                self.motors.forward()

            time.sleep(0.02)

        self.motors.stop()
        logger.info(f"Drove {distance_cm:.1f} cm.")

    # ── Main navigation ─────────────────────────────
    def navigate_to(self, distance_cm: float, bearing_deg: float = 0.0):
        """
        Navigate to a point:
          1. Turn to required bearing
          2. Drive the distance
        """
        if abs(bearing_deg) > 1.0:
            logger.info(f"Turning to {bearing_deg}°...")
            self._turn_to_heading(bearing_deg)
            time.sleep(0.2)

        if distance_cm > 0:
            logger.info(f"Driving {distance_cm:.1f} cm...")
            self._drive_distance(distance_cm)

    # ── Obstacle handling ────────────────────────────
    def handle_obstacle(self, detection: dict):
        """
        React to a detected obstacle:
          - Pause forward motion
          - Back up briefly
          - Turn away from obstacle
          - Resume
        """
        self._paused = True
        self.motors.stop()
        time.sleep(0.1)

        logger.info(f"Handling obstacle on {detection.get('direction', 'unknown')} side.")

        # Back up
        self.motors.backward()
        time.sleep(AVOID_BACKUP_SEC)
        self.motors.stop()

        # Turn away from obstacle
        direction = detection.get('direction', 'center')
        if direction == 'left':
            self.motors.turn_right()
        else:
            self.motors.turn_left()

        time.sleep(AVOID_TURN_SEC)
        self.motors.stop()

        self._paused = False
        logger.info("Obstacle avoided, resuming navigation.")
