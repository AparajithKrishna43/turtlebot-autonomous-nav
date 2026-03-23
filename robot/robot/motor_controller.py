"""
Motor Controller — L298N Driver
Reads GPIO pin assignments from config.py.
Edit config.py to match your wiring — no changes needed here.
"""

import RPi.GPIO as GPIO
import time
import logging
from config import MOTOR

logger = logging.getLogger(__name__)

ENA = MOTOR["ENA"]
IN1 = MOTOR["IN1"]
IN2 = MOTOR["IN2"]
ENB = MOTOR["ENB"]
IN3 = MOTOR["IN3"]
IN4 = MOTOR["IN4"]
PWM_FREQ     = MOTOR["PWM_FREQ"]
DEFAULT_SPEED = MOTOR["DEFAULT_SPEED"]


class MotorController:
    def __init__(self, speed: int = DEFAULT_SPEED):
        self.speed = speed
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)

        for pin in [IN1, IN2, IN3, IN4]:
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, GPIO.LOW)

        GPIO.setup(ENA, GPIO.OUT)
        GPIO.setup(ENB, GPIO.OUT)
        self._pwm_a = GPIO.PWM(ENA, PWM_FREQ)
        self._pwm_b = GPIO.PWM(ENB, PWM_FREQ)
        self._pwm_a.start(0)
        self._pwm_b.start(0)

        logger.info(
            f"MotorController initialized. Pins: "
            f"ENA={ENA}, IN1={IN1}, IN2={IN2}, "
            f"ENB={ENB}, IN3={IN3}, IN4={IN4}"
        )

    def _set_left(self, forward: bool, speed: int):
        GPIO.output(IN1, GPIO.HIGH if forward else GPIO.LOW)
        GPIO.output(IN2, GPIO.LOW  if forward else GPIO.HIGH)
        self._pwm_a.ChangeDutyCycle(speed)

    def _set_right(self, forward: bool, speed: int):
        GPIO.output(IN3, GPIO.HIGH if forward else GPIO.LOW)
        GPIO.output(IN4, GPIO.LOW  if forward else GPIO.HIGH)
        self._pwm_b.ChangeDutyCycle(speed)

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
        s = speed or self.speed
        self._set_left(False, s)
        self._set_right(True, s)
        logger.debug(f"Turn left @ {s}%")

    def turn_right(self, speed: int = None):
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
