#!/usr/bin/env python3
"""
L298N Motor Driver Test — Raspberry Pi 5
------------------------------------------
Tests motor control through the L298N driver board.
Runs each motor forward, backward, and stops.

Wiring (L298N -> RPi 5):
  IN1 -> GPIO17 (Pin 11)   Motor A direction 1
  IN2 -> GPIO27 (Pin 13)   Motor A direction 2
  IN3 -> GPIO22 (Pin 15)   Motor B direction 1
  IN4 -> GPIO23 (Pin 16)   Motor B direction 2
  ENA -> GPIO12 (Pin 32)   Motor A speed (PWM)
  ENB -> GPIO13 (Pin 33)   Motor B speed (PWM)
  GND -> Pin 6 (GND)       Common ground

Motor power (separate from RPi):
  +12V -> External battery/supply (6-12V)
  GND  -> Common ground with RPi

Run:
  python3 test_motors.py

Dependencies:
  pip3 install gpiozero lgpio
"""

from gpiozero import Motor, PWMOutputDevice
import time

# GPIO pin assignments (BCM numbering)
# Adjust these to match your wiring
MOTOR_A_IN1 = 17
MOTOR_A_IN2 = 27
MOTOR_A_EN  = 12

MOTOR_B_IN1 = 22
MOTOR_B_IN2 = 23
MOTOR_B_EN  = 13


def main():
    print("=" * 50)
    print("  L298N Motor Driver Test")
    print("=" * 50)
    print()
    print("  Motor A: GPIO17/27 (IN1/IN2), GPIO12 (ENA)")
    print("  Motor B: GPIO22/23 (IN3/IN4), GPIO13 (ENB)")
    print()

    # Initialize motors using gpiozero
    motor_a = Motor(forward=MOTOR_A_IN1, backward=MOTOR_A_IN2, enable=MOTOR_A_EN)
    motor_b = Motor(forward=MOTOR_B_IN1, backward=MOTOR_B_IN2, enable=MOTOR_B_EN)

    try:
        # Test Motor A
        print("[1/6] Motor A forward (50% speed, 2 seconds)...")
        motor_a.forward(speed=0.5)
        time.sleep(2)
        motor_a.stop()
        time.sleep(1)

        print("[2/6] Motor A backward (50% speed, 2 seconds)...")
        motor_a.backward(speed=0.5)
        time.sleep(2)
        motor_a.stop()
        time.sleep(1)

        # Test Motor B
        print("[3/6] Motor B forward (50% speed, 2 seconds)...")
        motor_b.forward(speed=0.5)
        time.sleep(2)
        motor_b.stop()
        time.sleep(1)

        print("[4/6] Motor B backward (50% speed, 2 seconds)...")
        motor_b.backward(speed=0.5)
        time.sleep(2)
        motor_b.stop()
        time.sleep(1)

        # Test both motors together
        print("[5/6] Both motors forward (75% speed, 3 seconds)...")
        motor_a.forward(speed=0.75)
        motor_b.forward(speed=0.75)
        time.sleep(3)
        motor_a.stop()
        motor_b.stop()
        time.sleep(1)

        # Speed ramp test
        print("[6/6] Speed ramp test (Motor A: 0% -> 100% -> 0%)...")
        for speed in range(0, 101, 10):
            motor_a.forward(speed=speed / 100.0)
            print(f"       Speed: {speed}%", end="\r")
            time.sleep(0.3)
        for speed in range(100, -1, -10):
            motor_a.forward(speed=speed / 100.0)
            print(f"       Speed: {speed}%  ", end="\r")
            time.sleep(0.3)
        motor_a.stop()
        print()

        print()
        print("=" * 50)
        print("  RESULT: All motor tests passed.")
        print("=" * 50)

    except KeyboardInterrupt:
        print("\n  Interrupted. Stopping motors...")

    finally:
        motor_a.stop()
        motor_b.stop()
        motor_a.close()
        motor_b.close()
        print("  Motors stopped and GPIO cleaned up.")


if __name__ == "__main__":
    main()
