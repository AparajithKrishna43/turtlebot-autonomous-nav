"""
Motor Controller — L298N Driver
GPIO Pin Layout (BCM numbering):
    ENA → GPIO 12 (PWM)  | Motor A speed
    IN1 → GPIO 20        | Motor A direction
    IN2 → GPIO 21        | Motor A direction
    ENB → GPIO 13 (PWM)  | Motor B speed
    IN3 → GPIO 24        | Motor B direction
    IN4 → GPIO 25        | Motor B direction
"""

import RPi.GPIO as GPIO
import time
import logging

logger = logging.getLogger(__name__)

# ── GPIO Pin Assignments (BCM) ──────────────────────
ENA = 12   # Left motor PWM
IN1 = 20   # Left motor direction
IN2 = 21
ENB = 13   # Right motor PWM
IN3 = 24   # Right motor direction
IN4 = 25

PWM_FREQ = 1000   # Hz
DEFAULT_SPEED = 60  # Duty cycle 0-100


class MotorController:
    def __init__(self, speed: int = DEFAULT_SPEED):
        self.speed = speed
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)

        # Setup direction pins
        for pin in [IN1, IN2, IN3, IN4]:
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.LOW)

        # Setup PWM enable pins
        GPIO.setup(ENA, GPIO.OUT)
        GPIO.setup(ENB, GPIO.OUT)
        self._pwm_a = GPIO.PWM(ENA, PWM_FREQ)
        self._pwm_b = GPIO.PWM(ENB, PWM_FREQ)
        self._pwm_a.start(0)
        self._pwm_b.start(0)

        logger.info("MotorController initialized.")

    # ── Low-level helpers ───────────────────────────
    def _set_left(self, forward: bool, speed: int):
        GPIO.output(IN1, GPIO.HIGH if forward else GPIO.LOW)
        GPIO.output(IN2, GPIO.LOW  if forward else GPIO.HIGH)
        self._pwm_a.ChangeDutyCycle(speed)

    def _set_right(self, forward: bool, speed: int):
        GPIO.output(IN3, GPIO.HIGH if forward else GPIO.LOW)
        GPIO.output(IN4, GPIO.LOW  if forward else GPIO.HIGH)
        self._pwm_b.ChangeDutyCycle(speed)

    # ── Motion commands ─────────────────────────────
    def forward(self, speed: int = None):
        s = speed or self.speed
        self._set_left(True, s)
        self._set_right(True, s)
        logger.debug(f"Forward @ {s}%")

    def backward(self, speed: int = None):
        s = speed or self.speed
        self._set_left(False, s)
        self._set_right(False, s)
        logger.debug(f"Backward @ {s}%")

    def turn_left(self, speed: int = None):
        """Pivot left: left motor backward, right motor forward."""
        s = speed or self.speed
        self._set_left(False, s)
        self._set_right(True, s)
        logger.debug(f"Turn left @ {s}%")

    def turn_right(self, speed: int = None):
        """Pivot right: left motor forward, right motor backward."""
        s = speed or self.speed
        self._set_left(True, s)
        self._set_right(False, s)
        logger.debug(f"Turn right @ {s}%")

    def stop(self):
        self._pwm_a.ChangeDutyCycle(0)
        self._pwm_b.ChangeDutyCycle(0)
        for pin in [IN1, IN2, IN3, IN4]:
            GPIO.output(pin, GPIO.LOW)
        logger.debug("Motors stopped.")

    def move_for(self, direction: str, duration_sec: float, speed: int = None):
        """Move in a direction for a fixed time."""
        actions = {
            'forward':  self.forward,
            'backward': self.backward,
            'left':     self.turn_left,
            'right':    self.turn_right,
        }
        if direction not in actions:
            raise ValueError(f"Unknown direction: {direction}")
        actions[direction](speed)
        time.sleep(duration_sec)
        self.stop()

    def cleanup(self):
        self._pwm_a.stop()
        self._pwm_b.stop()
        GPIO.cleanup()
        logger.info("GPIO cleaned up.")
